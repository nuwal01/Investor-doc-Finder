"""Owned browser lifecycle: real Chromium with fixture HTTP, never live providers."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile

import pytest

from src.config.settings import Settings
from src.runtime.browser_diagnostics import BrowserDiagnostics
from src.runtime.limits import Capacity, resources
from src.runtime.processes import OwnedProcess, owned_directory
from src.tools.errors import ProviderError
from src.tools.fetcher import FetchedDocument
from src.tools.renderer import render_page
from tests.test_runtime_controls import process_alive


browser_runtime = pytest.mark.skipif(os.environ.get('IDF_BROWSER_RUNTIME_TESTS') != '1',
                                    reason='Requires installed Node/Playwright Chromium')


@browser_runtime
@pytest.mark.parametrize('iteration', range(3))
async def test_simultaneous_browsers_own_profiles_and_close_before_result(monkeypatch, tmp_path, iteration):
    # A stale directory belonging to another task must never be reused or swept.
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    stale = tmp_path / 'idf-browser-stale' / 'playwright_chromiumdev_profile-stale'
    stale.mkdir(parents=True)
    sentinel = stale / 'LOCK'
    sentinel.write_text('not owned by either task')
    children, profiles, exits = [], set(), []
    both_entered = asyncio.Event()
    original_start, original_stop = OwnedProcess.start, OwnedProcess.stop

    async def start(*args, **kwargs):
        child = await original_start(*args, **kwargs)
        children.append((child, Path(kwargs['directory'])))
        return child

    async def stop(child, **kwargs):
        directory = next(folder for owned, folder in children if owned is child)
        # A successful render must finish Playwright cleanup and exit normally,
        # not depend on the parent's unconditional hard-kill finalizer.
        exits.append((child.process.returncode, list(directory.glob('playwright*'))))
        await original_stop(child, **kwargs)

    monkeypatch.setattr(OwnedProcess, 'start', start)
    monkeypatch.setattr(OwnedProcess, 'stop', stop)

    class Broker:
        settings = Settings(_env_file=None, max_concurrent_browsers=2)
        entered = 0

        async def fetch(self, url, max_bytes=None):
            self.entered += 1
            for _, folder in children:
                profiles.update(folder.glob('playwright_chromiumdev_profile-*'))
            if self.entered == 2:
                both_entered.set()
            await asyncio.wait_for(both_entered.wait(), 10)
            return FetchedDocument(url, b'<a href="/annual.pdf">Annual report 2022</a>', 'text/html')

    broker = Broker()
    traces = [BrowserDiagnostics(), BrowserDiagnostics()]
    tasks = [asyncio.create_task(render_page(f'https://example.com/{iteration}/{i}', broker,
                                             diagnostics=trace)) for i, trace in enumerate(traces)]
    try:
        results = await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        print(json.dumps({'browser_stages': [trace.events for trace in traces]}))
    assert all(b'annual.pdf' in html for html, _ in results)
    assert len(children) == len(profiles) == 2
    assert len({folder for _, folder in children}) == 2
    assert exits == [(0, []), (0, [])]
    assert all(not process_alive(child.process.pid) and not folder.exists() for child, folder in children)
    assert sentinel.read_text() == 'not owned by either task'
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy


@browser_runtime
async def test_cancel_browser_before_first_broker_request(monkeypatch, tmp_path):
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    launched = asyncio.Event()
    children = []
    original = OwnedProcess.start

    async def start(*args, **kwargs):
        child = await original(*args, **kwargs)
        children.append(child)
        launched.set()
        return child

    monkeypatch.setattr(OwnedProcess, 'start', start)

    class Broker:
        settings = Settings(_env_file=None)
        async def fetch(self, *args, **kwargs):
            pytest.fail('Cancellation before browser startup must precede any HTTP request')

    broker = Broker()
    task = asyncio.create_task(render_page('https://example.com/start', broker))
    try:
        await asyncio.wait_for(launched.wait(), 10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert children and all(not process_alive(child.process.pid) for child in children)
    assert not list(tmp_path.glob('idf-browser-*'))
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy


@browser_runtime
async def test_cancel_browser_during_process_creation_joins_owned_launch(monkeypatch, tmp_path):
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    created, release = asyncio.Event(), asyncio.Event()
    processes = []
    original = asyncio.create_subprocess_exec

    async def delayed_creation(*args, **kwargs):
        process = await original(*args, **kwargs)
        processes.append(process)
        created.set()
        await release.wait()
        return process

    monkeypatch.setattr(asyncio, 'create_subprocess_exec', delayed_creation)

    class Broker:
        settings = Settings(_env_file=None)
        async def fetch(self, *args, **kwargs):
            pytest.fail('Cancelled launch must never begin a broker request')

    broker = Broker()
    task = asyncio.create_task(render_page('https://example.com/start', broker))
    try:
        await asyncio.wait_for(created.wait(), 10)
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        release.set()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert processes and all(not process_alive(p.pid) for p in processes)
    assert not list(tmp_path.glob('idf-browser-*'))
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy


@pytest.mark.parametrize('mode', ['timeout', 'failure'])
async def test_browser_startup_failure_or_timeout_cleans_owned_process(monkeypatch, tmp_path, mode):
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    original = OwnedProcess.start
    children = []

    async def stalled(*args, **kwargs):
        code = ('import sys,time; sys.stdin.readline(); time.sleep(60)' if mode == 'timeout'
                else 'import sys; sys.stdin.readline(); sys.exit(7)')
        child = await original(sys.executable, '-c', code, **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(OwnedProcess, 'start', stalled)

    class Broker:
        settings = Settings(_env_file=None, browser_timeout_seconds=1)
        async def fetch(self, *args, **kwargs):
            pytest.fail('Startup failure must not reach broker')

    broker = Broker()
    with pytest.raises(ProviderError) as error:
        await render_page('https://example.com/start', broker)
    assert error.value.code == 'source_unavailable'
    assert all(not process_alive(child.process.pid) for child in children)
    assert not list(tmp_path.glob('idf-browser-*'))
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy


async def test_unresponsive_graceful_close_still_kills_owned_tree():
    gate = Capacity(1)
    async with owned_directory('idf-close-test-', gate) as directory:
        child = await OwnedProcess.start(sys.executable, '-c', 'import time; time.sleep(60)',
            capacity=gate, directory=directory, memory_mb=256, cpu_seconds=10,
            stdout=asyncio.subprocess.DEVNULL)
        async def unresponsive():
            await asyncio.Event().wait()
        await asyncio.wait_for(child.stop(graceful_close=unresponsive), 5)
        assert not process_alive(child.process.pid)
    assert gate.healthy and not Path(directory).exists()


def test_windows_job_accounting_zero_does_not_prove_process_exit():
    from src.runtime.processes import WindowsJob

    class API:
        wait_status = 258
        closed = []
        def QueryInformationJobObject(self, handle, kind, info, size, returned):
            info._obj.active = 0
            return True
        def WaitForSingleObject(self, handle, timeout):
            assert timeout == 0
            return self.wait_status
        def CloseHandle(self, handle):
            self.closed.append(handle)

    job = WindowsJob.__new__(WindowsJob)
    job.api, job.handle, job.process_handles = API(), 10, [11, 12]
    assert not job.empty(), 'Zero job accounting must not hide an unsignaled owned process'
    job.api.wait_status = 0
    assert job.empty()
    job.api.wait_status = 0xFFFFFFFF
    with pytest.raises(OSError):
        job.empty()
    job.close()
    assert job.api.closed == [10, 11, 12]
    assert not job.process_handles


@browser_runtime
@pytest.mark.skipif(os.name != 'nt', reason='Windows Job Object process-exit regression')
@pytest.mark.parametrize('iteration', range(6))
async def test_forced_browser_cancel_waits_for_exit_before_profile_cleanup(monkeypatch, iteration):
    entered = asyncio.Event()
    children, locks = [], []
    original_start, original_stop = OwnedProcess.start, OwnedProcess.stop
    original_cleanup = tempfile.TemporaryDirectory.cleanup

    async def start(*args, **kwargs):
        child = await original_start(*args, **kwargs)
        children.append((child, Path(kwargs['directory'])))
        return child

    async def stop(child, **kwargs):
        # Exercise fallback even when protocol shutdown cannot complete. Waiting
        # for process exit must replace profile-delete retries as the primary join.
        async def unresponsive():
            await asyncio.Event().wait()
        await original_stop(child, graceful_close=unresponsive)

    def cleanup(directory):
        try:
            return original_cleanup(directory)
        except PermissionError:
            locks.append(directory.name)
            raise

    monkeypatch.setattr(OwnedProcess, 'start', start)
    monkeypatch.setattr(OwnedProcess, 'stop', stop)
    monkeypatch.setattr(tempfile.TemporaryDirectory, 'cleanup', cleanup)

    class Broker:
        settings = Settings(_env_file=None, browser_timeout_seconds=10)
        async def fetch(self, url, max_bytes=None):
            entered.set()
            return FetchedDocument(url, b'<script>while(true){}</script>', 'text/html')

    broker = Broker()
    task = asyncio.create_task(render_page(f'https://example.com/spin/{iteration}', broker))
    try:
        await asyncio.wait_for(entered.wait(), 10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert not locks, 'Owned Chromium processes must finish before profile deletion'
    assert children and all(not process_alive(c.process.pid) and not folder.exists() for c, folder in children)
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy
