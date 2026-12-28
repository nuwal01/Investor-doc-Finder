"""Diagnostics sanitization and bounded stage faults in a private launcher copy."""
import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.check_browser_startup_cohort import Broker
from src.runtime.browser_diagnostics import BrowserDiagnostics
from src.runtime.limits import resources
from src.runtime.processes import OwnedProcess
from src.tools.errors import ProviderError
from src.tools.renderer import render_page
from tests.test_runtime_controls import process_alive


def test_diagnostics_whitelist_and_bound():
    trace = BrowserDiagnostics()
    trace.accept_node(dict(stage='https://private/token', status='failed', elapsed_ms=1, pid=2), 2)
    trace.accept_node(dict(stage='chromium_launch', status='failed', elapsed_ms=float('nan'), pid=2), 2)
    trace.accept_node(dict(stage='chromium_launch', status='ok', elapsed_ms=1, pid=3), 2)
    assert not trace.events
    for _ in range(100):
        trace.accept_node(dict(stage='chromium_launch', status='failed', elapsed_ms=1, pid=2,
                               error='secret', url='secret'), 2)
    assert len(trace.events) == 64 and 'secret' not in json.dumps(trace.events)


@pytest.mark.skipif(os.environ.get('IDF_BROWSER_RUNTIME_TESTS') != '1', reason='Requires local Chromium')
@pytest.mark.parametrize('stage,mode', [
    ('executable_discovery', 'timeout'), ('chromium_launch', 'timeout'),
    ('context_create', 'failure'), ('page_create', 'failure'), ('page_create', 'exit'),
    ('first_operation', 'failure'), ('chromium_launch', 'after_spawn_timeout'),
])
async def test_stage_failure_is_identified_and_owned_process_cleaned(monkeypatch, tmp_path, stage, mode):
    root = Path(__file__).resolve().parents[1]
    source = (root / 'scripts/render_official_page.mjs').read_text(encoding='utf-8')
    source = source.replace('../web/node_modules/@playwright/test/index.mjs',
                            (root / 'web/node_modules/@playwright/test/index.mjs').as_uri())
    fault = {'timeout': 'await new Promise(() => {});',
             'failure': 'throw new Error("fixture secret must not appear");',
             'exit': 'process.exit(7);', 'after_spawn_timeout': 'await new Promise(() => {});'}[mode]
    action = 'const result = await action();'
    inject = f'if (stage === {json.dumps(stage)}) {{ {fault} }}'
    source = source.replace(action, f'{action}\n{inject}' if mode == 'after_spawn_timeout' else f'{inject}\n{action}')
    script = tmp_path / 'launcher.mjs'
    script.write_text(source, encoding='utf-8')
    original = OwnedProcess.start
    owned = []

    async def start(*args, **kwargs):
        args = (*args[:2], str(script))
        child = await original(*args, **kwargs)
        owned.append((child, Path(kwargs['directory'])))
        return child

    monkeypatch.setattr(OwnedProcess, 'start', start)
    broker, trace = Broker(), BrowserDiagnostics()
    broker.settings.browser_timeout_seconds = 5
    with pytest.raises(ProviderError):
        await render_page('https://example.com/reports', broker, diagnostics=trace)
    assert any(event['stage'] == stage and event['status'] == 'started' for event in trace.events)
    assert owned and all(not process_alive(child.process.pid) and not folder.exists() for child, folder in owned)
    assert resources(broker).browser.active == 0 and resources(broker).browser.healthy
    if mode == 'after_spawn_timeout':
        spawned, = (event for event in trace.events if event['stage'] == 'chromium_spawn')
        assert not process_alive(spawned['browser_pid'])
    assert 'fixture secret' not in json.dumps(trace.events)


async def test_diagnostics_preserves_cancellation():
    trace = BrowserDiagnostics()
    with pytest.raises(asyncio.CancelledError), trace.measure('python_worker_launch'):
        raise asyncio.CancelledError
    assert trace.events[-1]['status'] == 'cancelled'


@pytest.mark.parametrize('stage', ['cleanup_communicate', 'cleanup_job_wait'])
async def test_cleanup_deadline_identifies_wait_and_fails_closed(stage):
    """Exercise the unchanged five-second budget without launching a process."""
    class Process:
        returncode = 0

        async def communicate(self):
            if stage == 'cleanup_communicate':
                await asyncio.Event().wait()

    class Job:
        closed = False
        terminated = False

        def terminate(self):
            self.terminated = True

        def empty(self):
            return False

        def close(self):
            self.closed = True

    capacity = SimpleNamespace(healthy=True)
    child = OwnedProcess(Process(), capacity)
    child.job = Job()
    trace = BrowserDiagnostics()
    with pytest.raises(ProviderError) as caught:
        await child.stop(diagnostics=trace)
    assert caught.value.code == 'runtime_busy'
    assert not capacity.healthy and child.job.closed and child.job.terminated
    assert any(e['stage'] == stage and e['status'] == 'cancelled' for e in trace.events)
    assert any(e['stage'] == 'cleanup_terminate' and e['status'] == 'ok' for e in trace.events)


@pytest.mark.skipif(os.environ.get('IDF_BROWSER_RUNTIME_TESTS') != '1', reason='Requires local Chromium')
@pytest.mark.parametrize('cancel', [False, True])
async def test_real_diagnostics_success_and_cancel_preserve_lifecycle(cancel):
    entered = asyncio.Event()

    class Fixture(Broker):
        async def fetch(self, url, max_bytes=None):
            entered.set()
            if cancel:
                await asyncio.Event().wait()
            return await super().fetch(url, max_bytes)

    broker, trace = Fixture(), BrowserDiagnostics()
    task = asyncio.create_task(render_page('https://example.com/private-fixture', broker, diagnostics=trace))
    try:
        await asyncio.wait_for(entered.wait(), 10)
        if cancel:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        else:
            await task
            assert any(e['stage'] == 'node_exit' and e['status'] == 'ok' for e in trace.events)
            spawned, = (e for e in trace.events if e['stage'] == 'chromium_spawn')
            exited, = (e for e in trace.events if e['stage'] == 'chromium_exit')
            attempt, = (e for e in trace.events if e['stage'] == 'chromium_spawn_attempt')
            request, = (e for e in trace.events if e['stage'] == 'first_broker_request')
            response, = (e for e in trace.events if e['stage'] == 'renderer_response')
            assert attempt['pid'] == spawned['pid'] == exited['pid']
            assert attempt['observed_ms'] <= spawned['observed_ms'] <= request['observed_ms']
            assert response['response_bytes'] > 0 and response['resource_errors'] == 0
            assert spawned['observed_unix_ms'] > 0
            assert spawned['browser_pid'] == exited['browser_pid'] and exited['exit_code'] == 0
            assert not process_alive(exited['browser_pid'])
        assert any(e['stage'] == 'browser_close' and e['status'] == 'ok' for e in trace.events)
        assert resources(broker).browser.healthy and resources(broker).browser.active == 0
        assert 'private-fixture' not in json.dumps(trace.events)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        print(json.dumps({'browser_stages': trace.events}))
