"""Reject elapsed-time or partial-accounting claims without actual evidence."""
import asyncio
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from scripts.check_batch4_load import job_accounting, sustained_coverage
from src.runtime.limits import Capacity
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory


def test_suspended_host_does_not_establish_sustained_load():
    result = sustained_coverage([{'seconds': i * 2} for i in range(168)], 1950)
    assert not result['continuous_load_confirmed']
    assert result['maximum_sample_gap_seconds'] > 1500


def test_continuous_ten_minute_samples_establish_coverage():
    assert sustained_coverage([{'seconds': i * 2} for i in range(300)], 600)['continuous_load_confirmed']


def test_unavailable_job_metrics_are_not_zero_usage():
    assert job_accounting(SimpleNamespace(job=None)) is None
    api = SimpleNamespace(QueryInformationJobObject=lambda *args: 0)
    with pytest.raises(OSError, match='metrics unavailable'):
        job_accounting(SimpleNamespace(job=SimpleNamespace(handle=1, api=api)))


@pytest.mark.skipif(os.name != 'nt', reason='Windows Job Object metrics are platform-specific')
async def test_real_job_metrics_include_exited_descendant_cpu_and_memory():
    code = ("import subprocess,sys\n"
            "sys.stdin.buffer.read(1)\n"
            "subprocess.run([sys.executable,'-c','data=bytearray(16*1024*1024); sum(range(1000000))'],check=True)\n"
            "print('ready',flush=True)\n"
            "sys.stdin.buffer.read(1)\n")
    gate = Capacity(1)
    async with gate.slot(), owned_directory('idf-metrics-test-', gate) as directory:
        child = await OwnedProcess.start(sys.executable, '-c', code, capacity=gate,
            directory=directory, memory_mb=128, cpu_seconds=10, stdout=asyncio.subprocess.PIPE)
        try:
            child.process.stdin.write(b'1')
            await child.process.stdin.drain()
            assert await asyncio.wait_for(child.process.stdout.readline(), 10) == b'ready\r\n'
            metrics = job_accounting(child)
            assert metrics['cpu_seconds'] > 0
            assert metrics['active_processes'] >= 1
            assert metrics['total_processes'] > metrics['active_processes']
            assert metrics['peak_committed_bytes'] >= 16 * 1024 * 1024
            assert metrics['limit_terminated_processes'] == 0
        finally:
            await finish_cleanup(child.stop())
        assert job_accounting(child) is None
    assert gate.healthy and gate.active == 0 and not Path(directory).exists()
