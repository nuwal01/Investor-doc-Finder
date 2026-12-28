"""Actual owned OS processes with a synthetic engine; not Tesseract execution evidence."""
import asyncio
import json
from pathlib import Path
import sys

import pytest

from src.runtime.limits import Capacity
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory
from tests.test_runtime_controls import process_alive


@pytest.mark.parametrize('mode', ['ocr_timeout', 'cancel', 'worker_termination'])
async def test_owned_ocr_descendant_stops_and_private_files_are_removed(mode):
    gate = Capacity(1)
    started = asyncio.Event()
    observed = {}

    async def run():
        async with gate.slot(), owned_directory('idf-ocr-lifecycle-', gate) as directory:
            observed['folder'] = Path(directory)
            child = await OwnedProcess.start(sys.executable, '-m', 'tests.ocr_process_fixture', directory,
                capacity=gate, directory=directory, memory_mb=768, cpu_seconds=60,
                stdout=asyncio.subprocess.DEVNULL, cwd=Path(__file__).resolve().parents[1])
            observed['child'] = child
            try:
                child.process.stdin.write(b'1')
                await child.process.stdin.drain()
                child.process.stdin.close()
                async with asyncio.timeout(10):
                    marker = Path(directory) / 'ocr-child.pid'
                    while not marker.exists():
                        if child.process.returncode is not None:
                            raise AssertionError('Fixture exited before launching OCR descendant')
                        await asyncio.sleep(0.01)
                    observed['ocr_pid'] = int(marker.read_text())
                    started.set()
                    await child.process.wait()
                if mode == 'ocr_timeout':
                    result = json.loads((Path(directory) / 'ocr-result.json').read_text())
                    assert result['recovered'] == {} and result['evidence']['method'] == 'unavailable'
            finally:
                await finish_cleanup(child.stop())

    running = asyncio.create_task(run())
    try:
        async with asyncio.timeout(12):
            await started.wait()
            if mode == 'cancel':
                running.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await running
            else:
                if mode == 'worker_termination':
                    observed['child'].process.kill()
                await running
    finally:
        if not running.done():
            running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert not process_alive(observed['ocr_pid'])
    assert not process_alive(observed['child'].process.pid)
    assert not observed['folder'].exists()
    assert gate.active == 0 and gate.healthy
