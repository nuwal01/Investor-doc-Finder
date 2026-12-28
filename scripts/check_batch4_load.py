"""Finite ten-minute real-ASGI fixture load; no external requests or raised limits."""
import asyncio
import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import statistics
import time

import httpx

from scripts.batch4_fixture_api import create_fixture_app, USER_A, USER_B


def sustained_coverage(samples, duration):
    """A suspended host must not turn a short workload into a ten-minute pass."""
    times = [0.0, *(sample['seconds'] for sample in samples), duration]
    maximum_gap = max((b - a for a, b in zip(times, times[1:])), default=duration)
    return {'maximum_sample_gap_seconds': maximum_gap,
            'continuous_load_confirmed': duration >= 600 and len(samples) >= 200 and maximum_gap <= 15}


def memory(pid=None):
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ('peak_rss', 'rss', 'peak_pool', 'pool',
                                                'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile')]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x410, False, pid) if pid is not None else kernel.GetCurrentProcess()
    query = ctypes.WinDLL('psapi').GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    query.restype = wintypes.BOOL
    try:
        if not query(handle, ctypes.byref(counters), counters.cb):
            raise ctypes.WinError()
        return {'rss': counters.rss, 'peak_rss': counters.peak_rss}
    finally:
        if pid is not None and handle:
            kernel.CloseHandle(handle)


def job_accounting(child):
    """Read only the owned Windows job; committed-memory peak is NOT RSS.

    Basic accounting includes active and exited descendants. Read failures are
    errors, never fabricated zero usage. No job limits or ownership are changed.
    """
    job = child.job
    if job is None or not job.handle:
        return None

    class Accounting(ctypes.Structure):
        _fields_ = [(name, ctypes.c_int64) for name in ('user', 'kernel', 'period_user', 'period_kernel')] + [
            (name, wintypes.DWORD) for name in ('faults', 'total', 'active', 'terminated')]

    class Basic(ctypes.Structure):
        _fields_ = [('process_time', ctypes.c_int64), ('job_time', ctypes.c_int64),
                    ('flags', wintypes.DWORD), ('minimum', ctypes.c_size_t), ('maximum', ctypes.c_size_t),
                    ('processes', wintypes.DWORD), ('affinity', ctypes.c_size_t),
                    ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]

    class IO(ctypes.Structure):
        _fields_ = [(name, ctypes.c_uint64) for name in ('read', 'write', 'other', 'rb', 'wb', 'ob')]

    class Extended(ctypes.Structure):
        _fields_ = [('basic', Basic), ('io', IO), ('process_memory', ctypes.c_size_t),
                    ('job_memory', ctypes.c_size_t), ('peak_process', ctypes.c_size_t),
                    ('peak_job', ctypes.c_size_t)]

    accounting, extended = Accounting(), Extended()
    for kind, value in ((1, accounting), (9, extended)):
        if not job.api.QueryInformationJobObject(job.handle, kind, ctypes.byref(value), ctypes.sizeof(value), None):
            raise OSError('Owned job metrics unavailable')
    return {'cpu_seconds': (accounting.user + accounting.kernel) / 10_000_000,
            'active_processes': accounting.active, 'total_processes': accounting.total,
            'limit_terminated_processes': accounting.terminated,
            'peak_committed_bytes': extended.peak_job}


async def main(output_dir=Path('.local')):
    output_dir.mkdir(parents=True, exist_ok=True)
    app = create_fixture_app()
    counts, samples, latency = {}, [], []
    started, cpu = time.monotonic(), time.process_time()
    async with app.router.lifespan_context(app):
        report = next(iter(app.state.services.catalogue.reports.values()))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://fixture') as client:
            async def request(index):
                begin = time.monotonic()
                headers = {'Authorization': 'Bearer ' + (USER_A if index % 2 else USER_B)}
                if index < 16:
                    result = await client.post('/api/search', headers=headers, json={'query': 'Acme 2022 annual report'})
                else:
                    result = await client.get(f'/api/reports/{report.id}/pdf', headers=headers)
                    if result.status_code == 200:
                        import hashlib
                        assert hashlib.sha256(result.content).hexdigest() == report.sha256
                key = f'{"search" if index < 16 else "pdf"}:{result.status_code}'
                counts[key] = counts.get(key, 0) + 1
                latency.append(time.monotonic() - begin)
                assert result.status_code in (200, 202, 429, 503)
            while time.monotonic() - started < 600:
                await asyncio.gather(*(request(i) for i in range(20)))
                assert (await client.get('/api/live')).status_code == 200
                assert (await client.get('/api/ready')).status_code == 200
                samples.append({'seconds': round(time.monotonic() - started, 3), **memory(),
                                'retained_tasks': len(app.state.tasks.entries)})
                (output_dir / 'batch4-load-progress.json').write_text(json.dumps({
                    'status': 'running', 'elapsed_seconds': time.monotonic() - started,
                    'counts': counts, 'samples': samples}, indent=2))
                await asyncio.sleep(2)
        cleanup = time.monotonic()
    result = {'duration_seconds': time.monotonic() - started, 'cpu_seconds': time.process_time() - cpu,
              'cleanup_seconds': time.monotonic() - cleanup, 'counts': counts, 'samples': samples,
              'latency_median_seconds': statistics.median(latency), 'latency_max_seconds': max(latency),
              'boundary': 'ASGI in process; fixture auth/source/discovery/stores; no real parser/browser load; no capacity claim'}
    result.update(sustained_coverage(samples, result['duration_seconds']))
    (output_dir / 'batch4-load.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({key: value for key, value in result.items() if key != 'samples'}))
    if not result['continuous_load_confirmed']:
        raise SystemExit('Inconclusive sustained load: insufficient continuous sampling.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=Path('.local'))
    asyncio.run(main(parser.parse_args().output_dir))
