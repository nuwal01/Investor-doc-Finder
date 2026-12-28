"""Bounded public-web fetching with DNS validation at connection time.

The resolver returns only validated numeric addresses directly to aiohttp's
connector: there is no second DNS lookup between validation and connection.
Each redirect gets a new connector and identical policy. Environment proxies,
cookies, credentials and nonstandard ports are off. Gzip/deflate decoding is bounded.
"""
import asyncio
import ipaddress
import socket
import time
import zlib
from contextvars import ContextVar
from dataclasses import dataclass
from urllib.parse import urldefrag, urljoin, urlsplit

import aiohttp
from aiohttp.abc import AbstractResolver
from yarl import URL

from src.tools.errors import ProviderError, TransientSourceError
from src.tools.diagnostics import record, safe_url, timed


_page_reads = ContextVar('idf_page_reads', default=None)
_denied_reads = ContextVar('idf_denied_reads', default=None)
_read_locks = ContextVar('idf_read_locks', default=None)
_attempt = ContextVar('idf_http_attempt', default=None)


def begin_page_reads():
    """Bounded bytes and single-flight locks scoped to one search, never shared users."""
    return _page_reads.set({}), _denied_reads.set({}), _read_locks.set({})


def end_page_reads(token):
    _page_reads.reset(token[0])
    _denied_reads.reset(token[1])
    _read_locks.reset(token[2])


class BoundedDecoder:
    def __init__(self, encoding, limit):
        if encoding not in {'', 'identity', 'gzip', 'deflate'}:
            raise ProviderError('source_unavailable', 'The source uses an unsupported content encoding.')
        self.decoder = zlib.decompressobj(31 if encoding == 'gzip' else 15) if encoding in {'gzip', 'deflate'} else None
        self.limit, self.received, self.decoded = limit, 0, 0

    def feed(self, chunk):
        self.received += len(chunk)
        if self.received > self.limit:
            raise ProviderError('source_unavailable', 'The source exceeds the download size limit.')
        try:
            output = self.decoder.decompress(chunk, self.limit - self.decoded + 1) if self.decoder else chunk
        except zlib.error as exc:
            raise ProviderError('source_unavailable', 'The source has invalid compressed content.') from exc
        self.decoded += len(output)
        if self.decoded > self.limit or (self.decoder and self.decoder.unconsumed_tail):
            raise ProviderError('source_unavailable', 'The decoded source exceeds the download size limit.')
        return output

    def finish(self):
        if self.decoder and (not self.decoder.eof or self.decoder.unused_data):
            raise ProviderError('source_unavailable', 'The source has incomplete or trailing compressed content.')


def public_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped:
            return public_ip(str(address.ipv4_mapped))
        # Transition mechanisms have embedded destinations that complicate policy.
        if address.sixtofour or address.teredo:
            return False
    return bool(address.is_global and not address.is_multicast and not address.is_reserved)


def validate_url(url: str) -> str:
    if not isinstance(url, str) or len(url) > 4096 or any(ord(c) < 33 for c in url) or "\\" in url:
        raise ProviderError("source_unavailable", "The source URL is not allowed.")
    try:
        url = urldefrag(url)[0]
        parts = urlsplit(url)
        # aiohttp uses yarl's IDNA-normalized host and skips its resolver for
        # numeric addresses. Apply the same policy to that actual destination.
        target = URL(url)
        host = (target.raw_host or "").rstrip(".").lower()
        port = parts.port
        if (parts.scheme not in {"https", "http"} or target.scheme != parts.scheme
                or not host or not parts.hostname or parts.username is not None
                or parts.password is not None or target.raw_user is not None or target.raw_password is not None):
            raise ValueError("scheme or credentials")
        if target.explicit_port != port or port not in {None, 443 if parts.scheme == "https" else 80}:
            raise ValueError("port")
        if "%" in host or host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".test", ".invalid")):
            raise ValueError("local hostname")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if ":" in host or host.replace(".", "").isdigit():
                raise ValueError("noncanonical IP") from None
            host.encode("idna")
        else:
            if not public_ip(host):
                raise ValueError("nonpublic IP")
    except (ValueError, UnicodeError) as exc:
        raise ProviderError("source_unavailable", "The source destination is not public or permitted.") from exc
    return url


class PublicResolver(AbstractResolver):
    async def resolve(self, host: str, port: int = 0, family: int = socket.AF_INET):
        try:
            answers = await asyncio.get_running_loop().getaddrinfo(
                host, port, family=family, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP
            )
        except OSError as exc:
            raise ProviderError("source_unavailable", "The source hostname could not be resolved.") from exc
        addresses = {(answer[0], answer[4][0]) for answer in answers}
        if not addresses or any(not public_ip(address) for _, address in addresses):
            raise ProviderError("source_unavailable", "The source resolved to a prohibited network.")
        return [{"hostname": host, "host": address, "port": port, "family": af,
                 "proto": socket.IPPROTO_TCP, "flags": socket.AI_NUMERICHOST}
                for af, address in sorted(addresses)]

    async def close(self):
        pass


@dataclass(frozen=True)
class FetchedDocument:
    url: str
    content: bytes
    content_type: str
    redirect_chain: tuple[str, ...] = ()
    encoded_bytes: int = 0


class SafeFetcher:
    def __init__(self, settings):
        self.settings = settings

    async def close(self):
        # Every request owns and closes its session, including on cancellation.
        pass

    @timed('http_fetch')
    async def fetch(self, url: str, max_bytes: int | None = None) -> FetchedDocument:
        limit = min(self.settings.max_download_bytes if max_bytes is None else max_bytes,
                    self.settings.max_download_bytes)
        if limit < 1:
            raise ValueError("Download limit must be positive")
        current = validate_url(url)
        locks = _read_locks.get()
        key = (id(self), current, limit)
        try:
            # Queue wait and redirects share one deadline; waiting cannot extend it.
            async with asyncio.timeout(self.settings.http_timeout_seconds) as deadline:
                if locks is None:
                    return await self._fetch(current, limit, deadline)
                # No detached workers: owner cancellation releases the lock; cancelling
                # a waiter cannot cancel the owner's transport.
                if key not in locks and len(locks) >= 32:
                    return await self._fetch(current, limit, deadline)
                lock = locks.setdefault(key, asyncio.Lock())
                queued = time.perf_counter()
                waiting = lock.locked()
                try:
                    async with lock:
                        if waiting:
                            record('http_reuse_wait', queued, outcome='acquired')
                        waiting = False
                        return await self._fetch(current, limit, deadline)
                finally:
                    if waiting:
                        record('http_reuse_wait', queued,
                               outcome='overall_timeout' if deadline.expired() else 'cancelled')
        except TimeoutError as exc:
            record('http_transport_failure', time.perf_counter(), url=safe_url(current), error_type='TimeoutError')
            error = TransientSourceError()
            error.reason_code = 'http_timeout'
            raise error from exc

    async def _fetch(self, current: str, limit: int, deadline) -> FetchedDocument:
        chain: list[str] = []
        cache = _page_reads.get()
        denied = _denied_reads.get()
        key = (id(self), current)
        try:
            for _ in range(self.settings.max_redirects + 1):
                if current in chain:
                    raise ProviderError("source_unavailable", "The source redirected in a loop.")
                chain.append(current)
                reuse_key = (id(self), current)
                if cache is not None and reuse_key in cache:
                    cached = cache[reuse_key]
                    if max(len(cached.content), cached.encoded_bytes) <= limit:
                        # A cached destination may itself include redirects. Preserve
                        # that suffix and enforce the whole path, not just new hops.
                        suffix = tuple(validate_url(url) for url in cached.redirect_chain)
                        if not suffix or suffix[0] != current or suffix[-1] != validate_url(cached.url):
                            raise ProviderError("source_unavailable", "The cached source has an invalid redirect path.")
                        combined = (*chain[:-1], *suffix)
                        if len(set(combined)) != len(combined):
                            raise ProviderError("source_unavailable", "The source redirected in a loop.")
                        if len(combined) - 1 > self.settings.max_redirects:
                            raise ProviderError("source_unavailable", "The source exceeded the redirect limit.")
                        document = FetchedDocument(cached.url, cached.content, cached.content_type,
                                                   combined, cached.encoded_bytes)
                        if key != reuse_key:
                            self._remember_document(cache, key, document)
                        record('pdf_read_reuse' if document.content.startswith(b'%PDF-') else 'html_read_reuse',
                               time.perf_counter(), url=safe_url(current), bytes=len(document.content))
                        return document
                if denied is not None and (id(self), current) in denied:
                    status = denied[(id(self), current)]
                    record('denied_read_avoided', time.perf_counter(), hostname=urlsplit(current).hostname, status=status)
                    error = ProviderError('source_unavailable', f'The source returned HTTP {status}, not a downloadable document.')
                    error.reason_code = 'http_access_denied' if status in {401, 403} else f'http_{status}'
                    raise error
                started = time.perf_counter()
                fields = {'status': None, 'bytes': 0, 'encoded_bytes': 0, 'phase': 'connect'}
                attempt_token = _attempt.set(fields)
                try:
                    status, headers, body = await self._request(current, limit)
                except BaseException as exc:
                    timeout_kind = ('overall' if deadline.expired() else
                                    'connect' if isinstance(exc, aiohttp.ConnectionTimeoutError) else
                                    'read' if isinstance(exc, aiohttp.SocketTimeoutError) else
                                    'transport' if isinstance(exc, TimeoutError) else None)
                    fields.update(error_category='timeout' if timeout_kind else
                                  'cancelled' if isinstance(exc, asyncio.CancelledError) else type(exc).__name__)
                    if timeout_kind:
                        fields['timeout_kind'] = timeout_kind
                    record('http_attempt', started, hostname=urlsplit(current).hostname,
                           redirect_count=len(chain) - 1, **fields)
                    raise
                finally:
                    _attempt.reset(attempt_token)
                fields.update(status=status, bytes=len(body),
                              content_type=headers.get('Content-Type', headers.get('content-type', '')).split(';')[0])
                record('http_attempt', started, hostname=urlsplit(current).hostname,
                       redirect_count=len(chain) - 1, **fields)
                record('http_response', started, url=safe_url(current), status=status,
                       content_type=headers.get('Content-Type', headers.get('content-type', '')).split(';')[0],
                       bytes=len(body), pdf_signature=body.startswith(b'%PDF-'))
                if status in {301, 302, 303, 307, 308}:
                    location = headers.get("Location") or headers.get("location")
                    if not location:
                        raise ProviderError("source_unavailable", "The source returned an invalid redirect.")
                    current = validate_url(urljoin(current, location))
                    continue
                if status != 200:
                    if status in {401, 403, 404, 410} and denied is not None and len(denied) < 32:
                        denied[(id(self), current)] = status
                    error = ProviderError("source_unavailable", f"The source returned HTTP {status}, not a downloadable document.")
                    error.reason_code = 'http_access_denied' if status in {401, 403} else f'http_{status}'
                    # The controller owns the sole bounded retry; no nested retry loop.
                    error.retryable = status in {408, 429, 500, 502, 503, 504}
                    raise error
                content_type = headers.get("Content-Type", headers.get("content-type", "")).split(";", 1)[0].strip().lower()
                document = FetchedDocument(current, body, content_type, tuple(chain), fields['encoded_bytes'])
                self._remember_document(cache, key, document)
                return document
        except ProviderError:
            raise
        except (aiohttp.ClientSSLError, aiohttp.InvalidURL) as exc:
            raise ProviderError('source_unavailable', 'The source connection failed security validation.') from exc
        except (TimeoutError, aiohttp.ClientConnectionError, aiohttp.ClientPayloadError, OSError) as exc:
            record('http_transport_failure', time.perf_counter(), url=safe_url(current), error_type=type(exc).__name__)
            error = TransientSourceError()
            error.reason_code = 'http_timeout' if isinstance(exc, TimeoutError) else 'http_connection_failed'
            raise error from exc
        except (aiohttp.ClientError, ValueError) as exc:
            raise ProviderError('source_unavailable', 'The source returned an invalid HTTP response.') from exc
        raise ProviderError("source_unavailable", "The source exceeded the redirect limit.")

    def _remember_document(self, cache, key, document):
        cacheable = (document.content.startswith(b'%PDF-') or
                     (document.content_type in {'text/html', 'application/xhtml+xml'}
                      and len(document.content) <= self.settings.max_page_bytes))
        if (cache is not None and cacheable and len(cache) < 8
                and sum(len(item.content) for item in cache.values()) + len(document.content)
                <= self.settings.max_download_bytes + 8 * 1024 * 1024):
            # Aliases retain the full path and count against the same bounded cache.
            cache[key] = document

    async def _request(self, url: str, limit: int) -> tuple[int, dict, bytes]:
        started = time.perf_counter()
        fields = _attempt.get()
        if fields is None:
            fields = {}
        trace = aiohttp.TraceConfig()
        marks = {}

        def watch(name):
            async def begin(session, context, params):
                marks[name] = time.perf_counter()
                fields['phase'] = name

            async def end(session, context, params):
                fields[name + '_ms'] = round((time.perf_counter() - marks[name]) * 1000, 2)
                fields['phase'] = 'connect' if name == 'dns' else 'headers'
            return begin, end

        for name, start_signal, end_signal in [
            ('dns', trace.on_dns_resolvehost_start, trace.on_dns_resolvehost_end),
            ('connect', trace.on_connection_create_start, trace.on_connection_create_end),
        ]:
            begin, end = watch(name)
            start_signal.append(begin)
            end_signal.append(end)
        connector = aiohttp.TCPConnector(resolver=PublicResolver(), use_dns_cache=False, force_close=True)
        # One exact overall deadline wraps every redirect. Connect includes DNS/TLS;
        # sock_read bounds an idle read, not the complete download duration.
        timeout = aiohttp.ClientTimeout(total=None, connect=self.settings.http_connect_timeout_seconds,
                                       sock_read=self.settings.http_read_timeout_seconds, ceil_threshold=float('inf'))
        async with aiohttp.ClientSession(
            connector=connector, timeout=timeout, trust_env=False, auto_decompress=False,
            trace_configs=[trace],
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={"User-Agent": "InvestorDocFinder/0.1 (+official-report-verification)", "Accept-Encoding": "identity"},
        ) as session:
            async with session.get(url, allow_redirects=False) as response:
                headers = dict(response.headers)
                headers_at = time.perf_counter()
                fields.update(status=response.status, phase='body', headers_ms=round((headers_at - started) * 1000, 2),
                              content_length=response.content_length,
                              content_encoding=response.headers.get('Content-Encoding', 'identity')[:40],
                              content_type=response.headers.get('Content-Type', '').split(';')[0][:100])
                record('http_headers', time.perf_counter(), url=safe_url(url), status=response.status,
                       content_encoding=response.headers.get('Content-Encoding', 'identity'),
                       content_type=response.headers.get('Content-Type', '').split(';')[0])
                if response.status in {301, 302, 303, 307, 308}:
                    return response.status, headers, b""
                if response.status != 200:
                    return response.status, headers, b''
                decoder = BoundedDecoder(response.headers.get('Content-Encoding', 'identity').lower(), limit)
                if response.content_length is not None and response.content_length > limit:
                    raise ProviderError("source_unavailable", "The source exceeds the download size limit.")
                chunks: list[bytes] = []
                decode_seconds = 0
                last_byte = None
                try:
                    async for chunk in response.content.iter_chunked(64 * 1024):
                        last_byte = time.perf_counter()
                        fields.setdefault('first_body_byte_ms', round((last_byte - started) * 1000, 2))
                        decode_started = time.perf_counter()
                        chunks.append(decoder.feed(chunk))
                        decode_seconds += time.perf_counter() - decode_started
                    decoder.finish()
                finally:
                    fields.update(encoded_bytes=decoder.received, bytes=decoder.decoded,
                                  body_ms=round((time.perf_counter() - headers_at) * 1000, 2),
                                  decode_ms=round(decode_seconds * 1000, 2),
                                  idle_ms=round((time.perf_counter() - (last_byte or headers_at)) * 1000, 2))
                record('response_decode', time.perf_counter() - decode_seconds,
                       encoded_bytes=decoder.received, decoded_bytes=decoder.decoded)
                return response.status, headers, b"".join(chunks)
