"""Controlled socket failures; fixture DNS mapping is confined to these tests."""
import asyncio
import socket
from contextlib import asynccontextmanager

import aiohttp
import pytest

from src.config.settings import Settings
from src.tools import diagnostics
from src.tools.errors import ProviderError, TransientSourceError
from src.tools.fetcher import SafeFetcher, PublicResolver, begin_page_reads, end_page_reads


URL = 'http://example.com/report.pdf'
PDF = b'%PDF-complete-transport-fixture'


@pytest.fixture
def trace():
    events = []
    token = diagnostics.bind(events)
    scope = begin_page_reads()
    yield events
    end_page_reads(scope)
    diagnostics.reset(token)


@asynccontextmanager
async def source(monkeypatch, handlers):
    calls, workers = [], set()

    async def serve(reader, writer):
        workers.add(asyncio.current_task())
        try:
            request = await reader.readuntil(b'\r\n\r\n')
            calls.append(request.split(b'\r\n')[0])
            await handlers[min(len(calls) - 1, len(handlers) - 1)](writer)
        finally:
            writer.close()
            await writer.wait_closed()
            workers.discard(asyncio.current_task())

    server = await asyncio.start_server(serve, '127.0.0.1', 0)
    port = server.sockets[0].getsockname()[1]

    async def resolve(self, host, port=0, family=0):
        return [{'hostname': host, 'host': '127.0.0.1', 'port': server.sockets[0].getsockname()[1],
                 'family': socket.AF_INET, 'proto': socket.IPPROTO_TCP, 'flags': socket.AI_NUMERICHOST}]

    # Real aiohttp TCP/stream/timeout handling, synthetic server destination only.
    monkeypatch.setattr(PublicResolver, 'resolve', resolve)
    try:
        yield calls, port
    finally:
        server.close()
        await server.wait_closed()
        pending = list(workers)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)


async def ok(writer):
    writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: application/pdf\r\nContent-Length: '
                 + str(len(PDF)).encode() + b'\r\nConnection: close\r\n\r\n' + PDF)
    await writer.drain()


@pytest.mark.parametrize('blocked', [
    'https://１２７。０。０。１/report.pdf',
    'https://ｌｏｃａｌｈｏｓｔ/report.pdf',
    'https://files。internal/report.pdf',
    'https://@example.com/report.pdf',
    'https://127.1/report.pdf',
])
async def test_transport_host_policy_precedes_first_and_redirected_requests(monkeypatch, blocked):
    client = fetcher()
    calls = []

    async def redirect(url, limit):
        calls.append(url)
        return 302, {'Location': blocked}, b''

    monkeypatch.setattr(client, '_request', redirect)
    with pytest.raises(ProviderError):
        await client.fetch(blocked)
    assert calls == []
    with pytest.raises(ProviderError):
        await client.fetch(URL)
    assert calls == [URL]


async def test_international_public_hostname_and_mixed_case_headers(monkeypatch):
    async def redirect(writer):
        writer.write(b'HTTP/1.1 302 Found\r\nlOcAtIoN: /final.pdf\r\nContent-Length: 0\r\n\r\n')
        await writer.drain()

    async def mixed_case_pdf(writer):
        writer.write(b'HTTP/1.1 200 OK\r\ncOnTeNt-TyPe: application/pdf\r\nContent-Length: '
                     + str(len(PDF)).encode() + b'\r\nConnection: close\r\n\r\n' + PDF)
        await writer.drain()

    async with source(monkeypatch, [redirect, mixed_case_pdf]) as (calls, _):
        document = await fetcher().fetch('http://例え.example.com/report.pdf')
    assert document.url == 'http://例え.example.com/final.pdf'
    assert document.content_type == 'application/pdf'
    assert document.content == PDF and len(calls) == 2


def fetcher(**kwargs):
    return SafeFetcher(Settings(_env_file=None, http_timeout_seconds=1,
                                http_read_timeout_seconds=0.1, **kwargs))


async def test_completed_pdf_concurrent_reuse_and_task_isolation(monkeypatch, trace):
    async with source(monkeypatch, [ok]) as (calls, _):
        client = fetcher()
        a, b = await asyncio.gather(client.fetch(URL), client.fetch(URL + '#page=2'))
        assert a.content == b.content == PDF and len(calls) == 1
        scope = begin_page_reads()
        try:
            assert (await client.fetch(URL)).content == PDF
            assert len(calls) == 2
        finally:
            end_page_reads(scope)
    attempt = next(e for e in trace if e['stage'] == 'http_attempt')
    assert attempt['bytes'] == attempt['encoded_bytes'] == len(PDF)
    assert attempt['content_length'] == len(PDF)
    assert all(key in attempt for key in ['dns_ms', 'connect_ms', 'headers_ms', 'body_ms'])


@pytest.mark.parametrize('headers_first', [False, True])
async def test_slow_headers_or_partial_read_timeout(monkeypatch, trace, headers_first):
    async def slow(writer):
        if headers_first:
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n%PDF-')
            await writer.drain()
        await asyncio.sleep(5)

    async with source(monkeypatch, [slow, ok]) as (calls, _):
        client = fetcher()
        with pytest.raises(TransientSourceError):
            await client.fetch(URL)
        failed = [e for e in trace if e['stage'] == 'http_attempt'][-1]
        assert failed['timeout_kind'] == 'read'
        assert failed['phase'] == ('body' if headers_first else 'headers')
        assert failed['bytes'] == (5 if headers_first else 0)
        assert (await client.fetch(URL)).content == PDF
        assert len(calls) == 2  # Partial data never enters the reuse cache.


async def test_partial_response_interruption_is_retryable_not_cached(monkeypatch, trace):
    async def partial(writer):
        writer.write(b'HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n%PDF-')
        await writer.drain()
    async with source(monkeypatch, [partial, ok]) as (calls, _):
        client = fetcher()
        with pytest.raises(TransientSourceError):
            await client.fetch(URL)
        failure = [e for e in trace if e['stage'] == 'http_attempt'][-1]
        assert failure['status'] == 200 and failure['bytes'] == 5
        assert failure['error_category'] == 'ClientPayloadError'
        assert (await client.fetch(URL)).content == PDF and len(calls) == 2


async def test_connection_refused_is_classified(monkeypatch, trace):
    async with source(monkeypatch, [ok]):
        # Close a reserved local listener before connecting to its mapped address.
        closed = await asyncio.start_server(lambda r, w: None, '127.0.0.1', 0)
        closed_port = closed.sockets[0].getsockname()[1]
        closed.close()
        await closed.wait_closed()
        async def resolve(self, host, port=0, **kwargs):
            return [{'hostname': host, 'host': '127.0.0.1', 'port': closed_port, 'family': socket.AF_INET,
                     'proto': socket.IPPROTO_TCP, 'flags': socket.AI_NUMERICHOST}]
        monkeypatch.setattr(PublicResolver, 'resolve', resolve)
        with pytest.raises(TransientSourceError) as error:
            await SafeFetcher(Settings(_env_file=None, http_timeout_seconds=5)).fetch(URL)
        assert error.value.reason_code == 'http_connection_failed'
        attempt = [e for e in trace if e['stage'] == 'http_attempt'][-1]
        assert attempt['bytes'] == 0 and attempt['phase'] == 'connect'


@pytest.mark.parametrize('status,retryable', [(403, False), (404, False), (410, False), (503, True), (429, True)])
async def test_http_error_retry_policy(monkeypatch, trace, status, retryable):
    async def denied(writer):
        writer.write(f'HTTP/1.1 {status} Error\r\nContent-Length: 99999\r\n\r\n'.encode())
        await writer.drain()
        await asyncio.sleep(5)  # Error bodies are not downloaded.
    async with source(monkeypatch, [denied, ok]) as (calls, _):
        client = fetcher()
        with pytest.raises(ProviderError) as error:
            await client.fetch(URL)
        assert bool(getattr(error.value, 'retryable', False)) is retryable
        if retryable:
            assert (await client.fetch(URL)).content == PDF and len(calls) == 2
        else:
            with pytest.raises(ProviderError):
                await client.fetch(URL)
            assert len(calls) == 1


async def test_cancellation_closes_stream_and_does_not_poison_waiter(monkeypatch, trace):
    sent = asyncio.Event()
    async def slow(writer):
        writer.write(b'HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n%PDF-')
        await writer.drain()
        sent.set()
        await asyncio.sleep(5)
    async with source(monkeypatch, [slow, ok]) as (calls, _):
        client = fetcher()
        owner = asyncio.create_task(client.fetch(URL))
        await sent.wait()
        waiter = asyncio.create_task(client.fetch(URL))
        await asyncio.sleep(0.02)
        owner.cancel()
        with pytest.raises(asyncio.CancelledError):
            await owner
        assert (await waiter).content == PDF and len(calls) == 2
        failure = next(e for e in trace if e.get('error_category') == 'cancelled')
        assert failure['bytes'] == 5 and 'timeout_kind' not in failure


async def test_cancelling_waiter_preserves_owner(monkeypatch, trace):
    async def slow_ok(writer):
        await asyncio.sleep(0.05)
        await ok(writer)
    async with source(monkeypatch, [slow_ok]) as (calls, _):
        client = fetcher()
        owner = asyncio.create_task(client.fetch(URL))
        await asyncio.sleep(0.01)
        waiter = asyncio.create_task(client.fetch(URL))
        await asyncio.sleep(0.01)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert (await owner).content == PDF and len(calls) == 1


async def test_overall_deadline_bounds_continuous_progress(monkeypatch, trace):
    async def trickle(writer):
        writer.write(b'HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n')
        for _ in range(30):
            writer.write(b'x')
            await writer.drain()
            await asyncio.sleep(0.04)
    async with source(monkeypatch, [trickle]):
        client = SafeFetcher(Settings(_env_file=None, http_timeout_seconds=0.2, http_read_timeout_seconds=0.1))
        with pytest.raises(TransientSourceError):
            await client.fetch(URL)
    attempt = next(e for e in trace if e['stage'] == 'http_attempt')
    assert attempt['timeout_kind'] == 'overall' and 0 < attempt['bytes'] < 1000


async def test_connect_timeout_distinct_from_overall(monkeypatch, trace):
    async def slow_resolve(*args, **kwargs):
        await asyncio.sleep(5)
    monkeypatch.setattr(PublicResolver, 'resolve', slow_resolve)
    with pytest.raises(TransientSourceError):
        await fetcher(http_connect_timeout_seconds=0.1).fetch(URL)
    attempt = next(e for e in trace if e['stage'] == 'http_attempt')
    assert attempt['timeout_kind'] == 'connect' and attempt['phase'] == 'dns'


async def test_size_budget_and_redirect_chain_preserved_on_reuse(monkeypatch, trace):
    async def redirect(writer):
        writer.write(b'HTTP/1.1 302 Found\r\nLocation: /final.pdf\r\nContent-Length: 0\r\n\r\n')
        await writer.drain()
    async with source(monkeypatch, [redirect, ok]) as (calls, _):
        client = fetcher()
        first = await client.fetch(URL)
        second = await client.fetch(URL)
        assert first == second and first.redirect_chain == (URL, 'http://example.com/final.pdf')
        assert len(calls) == 2
        with pytest.raises(ProviderError, match='size limit'):
            await client.fetch(URL, max_bytes=5)
        assert len(calls) == 3


async def test_certificate_failure_is_not_retryable(monkeypatch, trace):
    async def fail(*args):
        raise aiohttp.ClientSSLError(None, OSError('private detail'))
    client = fetcher()
    monkeypatch.setattr(client, '_request', fail)
    with pytest.raises(ProviderError) as error:
        await client.fetch(URL + '?token=secret')
    assert not getattr(error.value, 'retryable', False)
    assert 'secret' not in str(trace) and 'private detail' not in str(error.value)


async def test_lock_wait_is_inside_overall_deadline(monkeypatch, trace):
    from src.tools.fetcher import _read_locks
    client = fetcher()
    lock = asyncio.Lock()
    await lock.acquire()
    _read_locks.get()[(id(client), URL, client.settings.max_download_bytes)] = lock
    client.settings.http_timeout_seconds = 0.1
    with pytest.raises(TransientSourceError) as error:
        await client.fetch(URL)
    assert error.value.reason_code == 'http_timeout'
    assert next(e for e in trace if e['stage'] == 'http_reuse_wait')['outcome'] == 'overall_timeout'
    assert not any(e['stage'] == 'http_attempt' for e in trace)
    lock.release()


@pytest.mark.parametrize('status', [403, 503])
async def test_controller_owns_one_retry_and_warm_lookup(monkeypatch, trace, status):
    from tests.test_agent import Catalogue, Search, Verifier, make_agent
    from src.agent.state import TaskStatus
    async def failure(writer):
        writer.write(f'HTTP/1.1 {status} Error\r\nContent-Length: 0\r\n\r\n'.encode())
        await writer.drain()
    async with source(monkeypatch, [failure, ok]) as (calls, _):
        client = fetcher()
        class DownloadingVerifier(Verifier):
            async def verify(self, url, *args, **kwargs):
                await client.fetch(url)
                result = await super().verify(url, *args, **kwargs)
                # Synthetic current evidence for the controller/cache contract only.
                result.evidence.update(verification_version='idf-pdf-v9', detected_document_type='annual_report',
                                       full_report=True, complete_financial_statements=True,
                                       financial_statement_scope='consolidated')
                return result
        catalogue = Catalogue()
        catalogue.company.official_domains = ['example.com']
        agent = make_agent(catalog=catalogue, search=Search([URL]), verifier=DownloadingVerifier())
        result = await agent.run('Acme 2022 annual report')
        if status == 503:
            assert result.status == TaskStatus.COMPLETED and len(calls) == 2
            assert sum(bool(a.get('retry_scheduled')) for a in result.completed_actions) == 1
            warm = await agent.run('Acme 2022 annual report')
            assert warm.cache_hit and warm.provider_usage['exa'] == 0 and len(calls) == 2
        else:
            assert result.report is None and len(calls) == 1
            assert not any(a.get('retry_scheduled') for a in result.completed_actions)


async def test_task_deadline_remains_upstream_cancellation(monkeypatch, trace):
    from tests.test_agent import Search, Verifier, make_agent, settings
    class WaitingVerifier(Verifier):
        async def verify(self, *args, **kwargs):
            await fetcher().fetch(URL)
    async def slow(writer):
        await asyncio.sleep(5)
    async with source(monkeypatch, [slow]):
        agent = make_agent(search=Search(['https://acme.test/right.pdf']), verifier=WaitingVerifier(),
                           settings=settings(max_elapsed_seconds=0.05))
        result = await agent.run('Acme 2022 annual report')
    attempt = next(e for e in result.diagnostics if e['stage'] == 'http_attempt')
    assert attempt['error_category'] == 'cancelled' and 'timeout_kind' not in attempt
    assert any(e['stage'] == 'task_deadline' for e in result.diagnostics)
    assert not any(a.get('retry_scheduled') for a in result.completed_actions)


async def test_reused_pdf_still_verifies_requested_period(monkeypatch, trace):
    from tests.test_tools import pdf_bytes
    from src.agent.state import Company, ReportRequest
    from src.tools.verifier import PdfVerifier
    from src.tools.errors import VerificationError
    raw = pdf_bytes()
    calls = []
    client = fetcher()
    async def request(url, limit):
        calls.append(url)
        return 200, {'Content-Type': 'application/pdf'}, raw
    monkeypatch.setattr(client, '_request', request)
    verifier = PdfVerifier(client)
    company = Company(name='Acme Industries', official_domains=['example.com'])
    good = await verifier.verify(URL, company, ReportRequest(company_query=company.name, period_end_year=2022))
    assert good.evidence['complete_financial_statements']
    with pytest.raises(VerificationError, match='period'):
        await verifier.verify(URL, company, ReportRequest(company_query=company.name, period_end_year=2023))
    assert len(calls) == 1


async def test_reuse_cache_count_and_memory_are_bounded(monkeypatch, trace):
    from src.tools.fetcher import _page_reads
    client = SafeFetcher(Settings(_env_file=None, max_download_bytes=2 * 1024 * 1024))
    raw = b'%PDF-' + b'x' * (2 * 1024 * 1024 - 5)
    async def request(url, limit):
        return 200, {'Content-Type': 'application/pdf'}, raw
    monkeypatch.setattr(client, '_request', request)
    for i in range(12):
        await client.fetch(URL + f'?version={i}')
    cache = _page_reads.get()
    assert len(cache) == 5
    assert sum(len(d.content) for d in cache.values()) == 10 * 1024 * 1024
    with pytest.raises(ValueError):
        await client.fetch(URL, max_bytes=0)
