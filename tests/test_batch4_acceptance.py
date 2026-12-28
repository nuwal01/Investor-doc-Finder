"""Additional local acceptance boundaries; never hosted Supabase evidence."""
import asyncio
import hashlib
import json
import time
import socket
import sys
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from scripts.batch4_fixture_api import create_fixture_app, USER_A, USER_B
from src.api.tasks import TaskManager
from src.tools.errors import TransientSourceError


def test_real_routes_cors_auth_and_delivery_headers():
    app = create_fixture_app()
    with TestClient(app) as client:
        headers = {'Origin': 'http://127.0.0.1:4175', 'Access-Control-Request-Method': 'POST',
                   'Access-Control-Request-Headers': 'Authorization,Content-Type'}
        assert client.options('/api/search', headers=headers).status_code == 200
        headers['Origin'] = 'https://unauthorized.example'
        denied = client.options('/api/search', headers=headers)
        assert denied.status_code == 400 and 'access-control-allow-origin' not in denied.headers
        assert client.get('/api/history', headers={'Origin': 'http://127.0.0.1:4175'}).status_code == 401
        assert client.get('/api/history', headers={'Authorization': 'Bearer invalid'}).status_code == 401
        report = next(iter(app.state.services.catalogue.reports.values()))
        hashes = []
        for suffix in ('', '?download=false', '?download=true'):
            response = client.get(f'/api/reports/{report.id}/pdf{suffix}', headers={'Authorization': f'Bearer {USER_A}'})
            assert response.status_code == 200
            assert response.headers['content-type'] == 'application/pdf'
            assert response.headers['cache-control'] == 'private, no-store'
            hashes.append(hashlib.sha256(response.content).hexdigest())
        assert hashes == [report.sha256] * 3


@pytest.mark.parametrize('failure', ['tampered', 'incomplete', 'unavailable'])
def test_delivery_never_serves_changed_or_unavailable_fixture(failure):
    app = create_fixture_app()
    with TestClient(app) as client:
        report = next(iter(app.state.services.catalogue.reports.values()))
        verified_at = report.verified_at
        async def fetch(url):
            from types import SimpleNamespace
            if failure == 'unavailable':
                raise TransientSourceError()
            return SimpleNamespace(content=b'%PDF-1.7\nchanged' if failure == 'tampered' else b'%PDF')
        app.state.services.fetcher.fetch = fetch
        response = client.get(f'/api/reports/{report.id}/pdf', headers={'Authorization': f'Bearer {USER_A}'})
        assert response.status_code == 502
        assert response.headers['content-type'].startswith('application/json')
        if failure == 'unavailable':
            assert report.verified_at == verified_at


async def test_shutdown_interrupts_search_restart_forgets_tasks_and_retains_store():
    app = create_fixture_app()
    async with app.router.lifespan_context(app):
        entered = asyncio.Event()
        async def blocked(query, task):
            entered.set()
            await asyncio.Event().wait()
        app.state.services.agent.run = blocked
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://fixture') as client:
            headers = {'Authorization': f'Bearer {USER_A}'}
            response = await client.post('/api/search', headers=headers, json={'query': 'Acme 2022'})
            task_id = response.json()['id']
            await entered.wait()
            report = next(iter(app.state.services.catalogue.reports.values()))
            assert (await client.put(f'/api/saved/{report.id}', headers=headers)).status_code == 204
            started = time.monotonic()
            await app.state.tasks.close()
            assert time.monotonic() - started < 5
            app.state.tasks = TaskManager(app.state.services)
            assert (await client.get(f'/api/tasks/{task_id}', headers=headers)).status_code == 404
            history = (await client.get('/api/history', headers=headers)).json()
            assert history[0]['status'] == 'failed'
            assert len((await client.get('/api/saved', headers=headers)).json()) == 1
            assert (await client.get('/api/history', headers={'Authorization': f'Bearer {USER_B}'})).json() == []
            assert (await client.get(f'/api/tasks/{uuid4()}', headers=headers)).status_code == 404
            assert (await client.get('/api/tasks/invalid', headers=headers)).status_code == 422
            assert len(app.state.tasks.entries) == 0


@pytest.mark.parametrize('work', ['idle', 'search', 'delivery', 'parser', 'browser'])
async def test_loopback_uvicorn_graceful_shutdown_with_active_work(monkeypatch, work):
    import uvicorn
    from src.runtime.processes import OwnedProcess
    from src.runtime.limits import resources
    from src.runtime.browser_diagnostics import BrowserDiagnostics
    from tests.test_runtime_controls import process_alive

    app = create_fixture_app()
    entered = asyncio.Event()
    observed = []
    browser_trace = BrowserDiagnostics()
    original = OwnedProcess.start

    async def start(*args, **kwargs):
        if work == 'parser':
            args = (sys.executable, '-c', 'import sys,time; sys.stdin.buffer.read(1); time.sleep(120)')
        child = await original(*args, **kwargs)
        observed.append((child.process.pid, kwargs['directory']))
        if work == 'parser':
            entered.set()
        return child
    monkeypatch.setattr(OwnedProcess, 'start', start)
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', log_level='critical',
                                         timeout_graceful_shutdown=1))
    running = asyncio.create_task(server.serve(sockets=[listener]))
    pending = None
    try:
        async with asyncio.timeout(10):
            while not server.started:
                await asyncio.sleep(0.01)
        services = app.state.services
        services.fetcher.settings = services.settings
        async def hang_fetch(url, **kwargs):
            entered.set()
            await asyncio.Event().wait()
        async def run(query, task):
            if work == 'browser':
                from src.tools.renderer import render_page
                services.fetcher.fetch = hang_fetch
                await render_page('https://fixture.example/annual', services.fetcher,
                                  diagnostics=browser_trace)
            elif work == 'parser':
                from src.runtime.parser import verify_content
                from src.agent.state import Company, ReportRequest
                await verify_content(services.fetcher, b'%PDF-1.7', Company(name='Acme'),
                                     ReportRequest(company_query='Acme'), None)
            else:
                entered.set()
                await asyncio.Event().wait()
        services.agent.run = run
        async with httpx.AsyncClient(base_url=f'http://127.0.0.1:{listener.getsockname()[1]}', trust_env=False) as client:
            headers = {'Authorization': f'Bearer {USER_A}'}
            if work == 'delivery':
                services.fetcher.fetch = hang_fetch
                report = next(iter(services.catalogue.reports.values()))
                pending = asyncio.create_task(client.get(f'/api/reports/{report.id}/pdf', headers=headers))
            elif work != 'idle':
                assert (await client.post('/api/search', headers=headers, json={'query': 'Acme 2022'})).status_code == 202
            if work != 'idle':
                await asyncio.wait_for(entered.wait(), 15)
            server.should_exit = True
            await asyncio.wait_for(running, 10)
            if pending:
                await asyncio.gather(pending, return_exceptions=True)
        assert all(not process_alive(pid) and not Path(folder).exists() for pid, folder in observed)
        assert app.state.tasks.closing and not app.state.tasks.entries
        assert resources(services.fetcher).healthy
    finally:
        server.should_exit = True
        if not running.done():
            await asyncio.wait_for(running, 10)
        listener.close()
        if work == 'browser':
            # Captured by pytest on failure: bounded stage names/timings only.
            # Preserve the original entry deadline and shutdown assertions.
            print(json.dumps({'browser_stages': browser_trace.events}))
