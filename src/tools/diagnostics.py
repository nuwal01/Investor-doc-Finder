"""Bounded, task-local timings. Never record headers, bodies, tokens or exceptions."""
import asyncio
import logging
import copy
import time
from contextvars import ContextVar
from functools import wraps
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import httpx


_events = ContextVar('idf_diagnostics', default=None)
logger = logging.getLogger('uvicorn.error')


def safe_url(value):
    try:
        parts = urlsplit(value)
        # Even a parameter named id/file can contain a signed token or private value.
        query = urlencode([(k, '[redacted]') for k, _ in parse_qsl(parts.query)])
        return urlunsplit((parts.scheme, parts.hostname or '', parts.path, query, ''))
    except ValueError:
        return '[invalid URL]'


def bind(events, origin=None, totals=None):
    return _events.set((events, time.perf_counter() if origin is None else origin,
                        summary(events) if totals is None else totals))


def reset(token):
    _events.reset(token)


def record(stage, started, **fields):
    context = _events.get()
    if context is not None:
        events, origin, totals = context
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        _accumulate(totals, stage, elapsed_ms, fields)
        if len(events) < 500:
            events.append({'stage': stage, 'offset_ms': round((started - origin) * 1000, 2),
                           'elapsed_ms': elapsed_ms, **fields})


def summary(events):
    """Nested stages are independently aggregated, never added as a total."""
    context = _events.get()
    if context is not None and context[0] is events:
        return copy.deepcopy(context[2])
    result = {}
    for event in events:
        _accumulate(result, event['stage'], event['elapsed_ms'], event)
    return result


def record_duration(stage, elapsed_ms):
    """Import bounded worker timings without copying document data across traces."""
    context = _events.get()
    if context is not None:
        events, origin, totals = context
        _accumulate(totals, stage, elapsed_ms, {})
        if len(events) < 500:
            events.append({'stage': stage, 'offset_ms': round((time.perf_counter() - origin) * 1000, 2),
                           'elapsed_ms': elapsed_ms, 'worker': True})


def _accumulate(totals, stage, elapsed_ms, fields):
    row = totals.setdefault(stage, {'count': 0, 'elapsed_ms': 0})
    row['count'] += 1
    row['elapsed_ms'] = round(row['elapsed_ms'] + elapsed_ms, 2)
    if stage in {'http_attempt', 'service_http_attempt'}:
        if isinstance(fields.get('status'), int):
            statuses = row.setdefault('http_status_counts', {})
            key = str(fields['status'])
            statuses[key] = statuses.get(key, 0) + 1
        if fields.get('error_category'):
            errors = row.setdefault('error_counts', {})
            key = fields['error_category']
            errors[key] = errors.get(key, 0) + 1
        row['bytes'] = row.get('bytes', 0) + fields.get('bytes', 0)


async def http_request(call, url, **kwargs):
    """Observe one provider/database/auth request without recording its payload."""
    started = time.perf_counter()
    fields = {'hostname': urlsplit(url).hostname, 'redirect_count': 0}
    try:
        response = await call(url, **kwargs)
        fields.update(status=response.status_code, bytes=len(response.content),
                      content_type=response.headers.get('content-type', '').split(';')[0],
                      redirect_count=len(response.history))
        return response
    except asyncio.CancelledError:
        fields['error_category'] = 'cancelled'
        raise
    except Exception as exc:
        fields['error_category'] = 'timeout' if isinstance(exc, httpx.TimeoutException) else type(exc).__name__
        raise
    finally:
        record('service_http_attempt', started, **fields)


def timed(stage):
    def decorate(fn):
        @wraps(fn)
        async def measured(*args, **kwargs):
            started = time.perf_counter()
            fields = {}
            if len(args) > 1 and isinstance(args[1], str) and args[1].startswith(('http:', 'https:')):
                fields['url'] = safe_url(args[1])
            try:
                result = await fn(*args, **kwargs)
                fields['status'] = 'completed'
                if stage == 'official_page':
                    fields.update(official=result.official, pdf_links=len(result.pdf_links),
                                  page_links=len(result.page_links))
                if stage == 'catalogue':
                    fields['result'] = 'hit' if result else 'miss'
                return result
            except asyncio.CancelledError:
                fields['status'] = 'cancelled'
                raise
            except Exception as exc:
                fields['status'] = getattr(exc, 'code', 'failed')
                fields['reason_code'] = getattr(exc, 'reason_code', type(exc).__name__)
                raise
            finally:
                record(stage, started, **fields)
        return measured
    return decorate
