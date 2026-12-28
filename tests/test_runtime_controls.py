"""Real owned processes plus isolated policy fixtures; no hosted acceptance claims."""
import asyncio
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from src.agent.state import Company, ReportRequest, TaskStatus
from src.api.auth import AuthUser
from src.api.delivery import DeliveryMiddleware
from src.api.readiness import Readiness, validate_production
from src.api.tasks import TaskManager
from src.config.settings import Settings
from src.models.groq import GroqClient
from src.runtime.limits import Capacity, ProviderBudget, SearchAdmission, resources
from src.runtime.parser import verify_content
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory, worker_environment
from src.tools.errors import ProviderError
from src.tools.exa import ExaClient
from src.tools.verifier import PdfVerifier
from tests.test_tools import pdf_bytes, StubFetcher
from tests.test_api import bundle  # noqa: F401 - shared isolated HTTP fixture


async def eventually(predicate):
    async with asyncio.timeout(10):
        while not predicate():
            await asyncio.sleep(0.01)


@pytest.mark.parametrize('work', ['memory', 'cpu'])
async def test_real_worker_pressure_limits_before_launcher_descendants(monkeypatch, work):
    # Delay assignment to expose launcher races deterministically on Windows.
    # A suspended launcher must not create an unowned interpreter during this gap.
    if os.name == 'nt':
        from src.runtime.processes import WindowsJob
        original = WindowsJob.__init__
        def delayed_assignment(self, *args):
            time.sleep(0.2)
            original(self, *args)
        monkeypatch.setattr(WindowsJob, '__init__', delayed_assignment)
    code = ('import os,sys,time; sys.stdin.buffer.read(1); chunks=[]\n'
            'try:\n'
            ' for index in range(256):\n'
            '  chunks.append(bytearray(1024*1024)); time.sleep(0.002)\n'
            'except MemoryError: os._exit(77)\n'
            'os._exit(0)\n' if work == 'memory' else
            'import sys; sys.stdin.buffer.read(1)\nwhile True: pass\n')
    gate = Capacity(1)
    async with gate.slot():
        async with owned_directory('idf-pressure-test-', gate) as directory:
            child = await OwnedProcess.start(sys.executable, '-c', code, capacity=gate,
                directory=directory, memory_mb=128, cpu_seconds=1, stdout=asyncio.subprocess.DEVNULL)
            try:
                child.process.stdin.write(b'1')
                await child.process.stdin.drain()
                child.process.stdin.close()
                await asyncio.wait_for(child.process.wait(), 10)
                assert child.process.returncode != 0, 'Resource limit must prevent successful completion'
                if os.name == 'nt' and work == 'memory':
                    assert child.process.returncode == 77, 'Allocation must fail under the job memory cap'
            finally:
                await finish_cleanup(child.stop())
            assert not process_alive(child.process.pid)
    assert gate.active == 0 and gate.healthy and not Path(directory).exists()


def manager(**limits):
    config = SimpleNamespace(max_tasks=100, max_concurrent_tasks=1, max_queued_tasks=1,
        max_elapsed_seconds=1, queue_wait_seconds=0.1, history_timeout_seconds=0.1, **limits)
    began, ended, ran = [], [], []
    async def begin(user, task):
        began.append(task.id)
    async def finish(user, task):
        ended.append(task.id)
    async def run(query, task):
        ran.append(task.id)
        await asyncio.Event().wait()
    services = SimpleNamespace(settings=config, personal=SimpleNamespace(begin=begin, finish=finish),
                               agent=SimpleNamespace(run=run))
    return TaskManager(services), began, ended, ran


async def test_global_queue_saturation_and_expiry_do_not_start_expired_work():
    tasks, began, ended, ran = manager()
    a, b, c = (AuthUser(str(uuid4()), 'fixture') for _ in range(3))
    first = await tasks.submit(a, 'Acme 2022')
    await eventually(lambda: first.id in ran)
    second = await tasks.submit(b, 'Acme 2023')
    with pytest.raises(HTTPException) as error:
        await tasks.submit(c, 'Acme 2024')
    assert error.value.status_code == 429 and error.value.headers['Retry-After']
    await eventually(lambda: second.id in ended)
    assert second.status == TaskStatus.LIMIT_REACHED and 'queue' in second.message
    assert second.id not in ran and len(began) == 2
    with pytest.raises(HTTPException):
        tasks.get(a.id, second.id)
    await tasks.close()
    assert first.id in ended and not tasks.entries
    with pytest.raises(HTTPException) as error:
        await tasks.submit(a, 'Acme 2025')
    assert error.value.status_code == 503


async def test_cancelled_history_admission_releases_reservation():
    tasks, *_ = manager()
    entered = asyncio.Event()
    async def begin(*args):
        entered.set()
        await asyncio.Event().wait()
    tasks.services.personal.begin = begin
    submission = asyncio.create_task(tasks.submit(AuthUser('a', 'fixture'), 'Acme 2022'))
    await entered.wait()
    submission.cancel()
    with pytest.raises(asyncio.CancelledError):
        await submission
    assert not tasks.entries


async def test_history_admission_and_finalization_have_deadlines():
    tasks, *_ = manager()
    async def hang(*args):
        await asyncio.Event().wait()
    tasks.services.personal.begin = hang
    with pytest.raises(HTTPException) as error:
        await tasks.submit(AuthUser('a', 'fixture'), 'Acme 2022')
    assert error.value.status_code == 503 and not tasks.entries
    async def begin(*args):
        pass
    tasks.services.personal.begin = begin
    tasks.services.personal.finish = hang
    await tasks.submit(AuthUser('a', 'fixture'), 'Acme 2022')
    await asyncio.sleep(0)
    async with asyncio.timeout(1):
        await tasks.close()
    assert not tasks.entries


def test_sustained_search_allowance_and_bounded_identity_tracking():
    clock = [0.0]
    limiter = SearchAdmission(SimpleNamespace(searches_per_user_hour=2, searches_per_hour=3), lambda: clock[0])
    assert limiter.admit('a') and limiter.admit('a')
    assert not limiter.admit('a')
    assert limiter.admit('b') and not limiter.admit('c')
    assert set(limiter.users) == {'a', 'b'}
    clock[0] = 3601
    assert limiter.admit('c') and set(limiter.users) == {'c'}


async def test_provider_clients_share_attempt_quota_without_network_on_rejection():
    config = Settings(_env_file=None, exa_api_key='fixture', groq_api_key='fixture', provider_calls_per_hour=1)
    calls = []
    def reply(request):
        calls.append(request)
        return httpx.Response(503)
    budget = ProviderBudget(config)
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        exa, groq = ExaClient(config, client, budget), GroqClient(config, client, budget)
        with pytest.raises(ProviderError):
            await exa.search('Acme 2022')
        with pytest.raises(ProviderError) as error:
            await groq.interpret('Acme 2022')
        assert error.value.code == 'provider_limit' and len(calls) == 1
        assert exa.calls == 1 and groq.calls == 0


async def test_provider_concurrency_timeout_and_cancel_release_capacity():
    config = Settings(_env_file=None, exa_api_key='fixture', max_concurrent_provider_calls=1, http_timeout_seconds=0.1)
    entered, stopped = asyncio.Event(), asyncio.Event()
    async def reply(request):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        exa = ExaClient(config, client)
        running = asyncio.create_task(exa.search('Acme 2022'))
        await entered.wait()
        with pytest.raises(ProviderError) as error:
            await exa.search('Acme 2023')
        assert error.value.code == 'runtime_busy' and exa.calls == 1
        with pytest.raises(ProviderError):
            await running
        assert stopped.is_set() and exa.budget.capacity.active == 0
        entered.clear()
        running = asyncio.create_task(exa.search('Acme 2024'))
        await entered.wait()
        running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await running
        assert exa.budget.capacity.active == 0 and exa.calls == 2


async def test_isolated_pdf_preserves_all_content_and_physical_page_evidence():
    fetcher = StubFetcher({})
    content = pdf_bytes()
    company = Company(name='Acme Industries')
    request = ReportRequest(company_query=company.name, period_end_year=2022)
    direct = PdfVerifier(fetcher)._verify_content(content, company, request)
    isolated = await verify_content(fetcher, content, company, request, None)
    assert isolated == direct
    assert isolated['page_count'] == 87
    assert resources(fetcher).parser.active == 0


async def test_raw_extraction_limit_is_resource_failure_not_content_rejection():
    fetcher = StubFetcher({})
    fetcher.settings.max_pdf_raw_text_chars = 1000
    with pytest.raises(ProviderError) as error:
        await verify_content(fetcher, pdf_bytes(), Company(name='Acme Industries'),
            ReportRequest(company_query='Acme Industries', period_end_year=2022), None)
    assert error.value.code == 'source_unavailable'


def test_native_allocation_failure_cannot_quarantine_content(monkeypatch):
    def exhausted(*args, **kwargs):
        raise MemoryError()
    monkeypatch.setattr('src.tools.verifier.pymupdf.open', exhausted)
    with pytest.raises(ProviderError) as error:
        PdfVerifier(StubFetcher({}))._verify_content(b'%PDF-', Company(name='Acme'), ReportRequest(company_query='Acme'))
    assert error.value.code == 'source_unavailable'


def process_alive(pid):
    if os.name == 'nt':
        import ctypes
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.OpenProcess.restype = ctypes.c_void_p
        api.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = api.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        code = ctypes.c_ulong()
        api.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        api.GetExitCodeProcess(handle, ctypes.byref(code))
        api.CloseHandle(handle)
        return code.value == 259
    try:
        stat = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        return stat[0] != 'Z'
    except FileNotFoundError:
        return False


@pytest.mark.parametrize('parent_exits', [False, True])
async def test_owned_worker_kills_descendants_even_after_parent_exit(tmp_path, parent_exits):
    script = tmp_path / 'child.py'
    pid_file = tmp_path / 'pids'
    script.write_text('import sys, os, subprocess, time\n'
        'sys.stdin.buffer.read(1)\n'
        'p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], '
        'stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
        'from pathlib import Path\n'
        'Path(sys.argv[1]).write_text(str(os.getpid()) + "," + str(p.pid))\n'
        + ('\n' if parent_exits else 'time.sleep(120)\n'))
    gate = Capacity(1)
    async with gate.slot():
        async with owned_directory('idf-test-worker-', gate) as directory:
            child = await OwnedProcess.start(sys.executable, str(script), str(pid_file), capacity=gate,
                directory=directory, memory_mb=256, cpu_seconds=10, stdout=asyncio.subprocess.DEVNULL)
            try:
                child.process.stdin.write(b'1')
                await child.process.stdin.drain()
                await eventually(pid_file.exists)
                pids = list(map(int, pid_file.read_text().split(',')))
                assert process_alive(pids[1])
                if parent_exits:
                    await child.process.wait()
            finally:
                await finish_cleanup(child.stop())
            await eventually(lambda: not any(process_alive(pid) for pid in pids))
        assert not Path(directory).exists()
    assert gate.healthy and gate.active == 0


@pytest.mark.parametrize('cancel', [False, True])
async def test_parser_timeout_and_cancel_kill_worker_and_clean_files(monkeypatch, cancel):
    fetcher = StubFetcher({})
    fetcher.settings.parser_timeout_seconds = 0.2 if not cancel else 10
    launched = asyncio.Event()
    observed = []
    original = OwnedProcess.start
    async def slow_start(*args, **kwargs):
        child = await original(sys.executable, '-c', 'import sys,time; sys.stdin.buffer.read(1); time.sleep(120)', **kwargs)
        observed.append((child.process.pid, kwargs['directory']))
        launched.set()
        return child
    monkeypatch.setattr(OwnedProcess, 'start', slow_start)
    running = asyncio.create_task(verify_content(fetcher, pdf_bytes(), Company(name='Acme Industries'),
        ReportRequest(company_query='Acme Industries', period_end_year=2022), None))
    await launched.wait()
    if cancel:
        running.cancel()
    with pytest.raises(asyncio.CancelledError if cancel else ProviderError):
        await running
    assert all(not process_alive(pid) and not Path(folder).exists() for pid, folder in observed)
    assert resources(fetcher).parser.active == 0


async def test_parser_saturation_starts_no_extra_worker():
    fetcher = StubFetcher({})
    gate = resources(fetcher).parser
    gate.active = gate.limit
    with pytest.raises(ProviderError) as error:
        await verify_content(fetcher, b'%PDF-', Company(name='Acme'), ReportRequest(company_query='Acme'), None)
    assert error.value.code == 'runtime_busy'


def test_worker_environment_omits_server_secrets_and_proxies(monkeypatch, tmp_path):
    monkeypatch.setenv('EXA_API_KEY', 'sensitive-fixture')
    monkeypatch.setenv('SUPABASE_SECRET_KEY', 'sensitive-fixture')
    monkeypatch.setenv('HTTPS_PROXY', 'sensitive-fixture')
    monkeypatch.setenv('OMP_THREAD_LIMIT', '32')
    assert 'sensitive-fixture' not in repr(worker_environment(tmp_path))
    assert worker_environment(tmp_path)['OMP_THREAD_LIMIT'] == '1'


async def test_repeated_cancel_waits_for_cleanup():
    entered, release, stopped = asyncio.Event(), asyncio.Event(), asyncio.Event()
    async def cleanup():
        entered.set()
        await release.wait()
        stopped.set()
    running = asyncio.create_task(finish_cleanup(cleanup()))
    await entered.wait()
    running.cancel()
    await asyncio.sleep(0)
    running.cancel()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await running
    assert stopped.is_set()


def readiness_bundle():
    calls = []
    async def auth(request):
        calls.append('auth')
        return httpx.Response(200, json={})
    async def database(*args, **kwargs):
        calls.append('database')
        assert kwargs['params'] == {'select': 'id', 'limit': '0'}
        return []
    config = Settings(_env_file=None, supabase_url='https://example.com', supabase_publishable_key='fixture',
        supabase_secret_key='fixture', exa_api_key='fixture', groq_api_key='fixture')
    services = SimpleNamespace(settings=config, mode='configured', fetcher=StubFetcher({}),
        agent=SimpleNamespace(embedder=None),
        auth_client=httpx.AsyncClient(transport=httpx.MockTransport(auth)),
        catalogue=SimpleNamespace(rest=SimpleNamespace(request=database)))
    return Readiness(services, SimpleNamespace(closing=False)), calls


async def test_readiness_cached_critical_dependencies_not_discovery_providers():
    ready, calls = readiness_bundle()
    try:
        assert await ready.check() and await ready.check()
        assert sorted(calls) == ['auth', 'database']
        ready.tasks.closing = True
        assert not await ready.check()
        ready.tasks.closing = False
        resources(ready.services.fetcher).parser.healthy = False
        assert not await ready.check()
    finally:
        await ready.services.auth_client.aclose()


async def test_readiness_timeout_single_flight_and_recovery():
    ready, calls = readiness_bundle()
    entered, stopped = asyncio.Event(), asyncio.Event()
    async def hang(*args, **kwargs):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()
    original = ready.services.catalogue.rest.request
    ready.services.catalogue.rest.request = hang
    ready.services.settings.readiness_timeout_seconds = 0.1
    try:
        first = asyncio.create_task(ready.check())
        await entered.wait()
        assert not await ready.check()
        assert not await first and stopped.is_set() and not ready.probing
        assert calls == ['auth']
        ready.services.catalogue.rest.request = original
        ready.expires = 0
        assert await ready.check()
    finally:
        await ready.services.auth_client.aclose()


def test_http_liveness_and_readiness_are_distinct_and_sanitized(request):
    client, services, report, app = request.getfixturevalue('bundle')
    assert client.get('/api/live').json() == {'status': 'alive'}
    assert client.get('/api/ready').json() == {'status': 'ready'}
    services.mode = 'configured'
    # Missing discovery configuration is not a dead process.
    response = client.get('/api/ready')
    assert response.status_code == 503 and response.json() == {'status': 'not_ready'}
    assert client.get('/api/health').status_code == 200
    assert client.get('/api/live').status_code == 200
    services.mode = 'fixture'
    app.state.tasks.closing = True
    assert client.get('/api/ready').status_code == 503
    assert client.get('/api/live').status_code == 200


async def test_failed_production_preflight_closes_services_before_worker_start(monkeypatch):
    from src.api.main import create_app
    config = Settings(_env_file=None, environment='production', supabase_url='https://example.com',
        supabase_publishable_key='fixture', supabase_secret_key='fixture', exa_api_key='fixture',
        groq_api_key='fixture', cors_origins=['https://app.example.com'])
    observed = []
    async def close():
        observed.append('close')
    async def reject(*args, **kwargs):
        raise RuntimeError('runtime unavailable')
    worker = SimpleNamespace(start=lambda: observed.append('started'), close=close)
    services = SimpleNamespace(settings=config, revalidation=worker, close=close)
    app = create_app(config, services)
    monkeypatch.setattr('src.runtime.preflight.check_runtime', reject)
    with pytest.raises(RuntimeError, match='runtime unavailable'):
        async with app.router.lifespan_context(app):
            pytest.fail('Failed preflight must not serve')
    assert observed == ['close', 'close']


@pytest.mark.parametrize('field,value', [('exa_api_key', ''), ('cors_origins', ['*']),
    ('cors_origins', ['http://localhost:5173']), ('supabase_url', 'https://secret@example.com')])
def test_production_configuration_fails_without_echoing_values(field, value):
    config = Settings(_env_file=None, supabase_url='https://example.com', supabase_publishable_key='fixture',
        supabase_secret_key='private-fixture', exa_api_key='fixture', groq_api_key='fixture',
        cors_origins=['https://app.example.com'])
    validate_production(config)
    setattr(config, field, value)
    with pytest.raises(RuntimeError) as error:
        validate_production(config)
    assert str(error.value) == 'Production configuration is incomplete or unsafe.'


@pytest.mark.parametrize('spelling', ['canonical', 'hex', 'urn', 'braces'])
def test_delivery_gate_covers_all_accepted_uuid_spellings(request, spelling):
    client, services, report, app = request.getfixturevalue('bundle')
    canonical = str(report.id)
    identifier = {'canonical': canonical, 'hex': canonical.replace('-', ''),
                  'urn': 'urn:uuid:' + canonical, 'braces': '{' + canonical + '}'}[spelling]
    url = f'/api/reports/{identifier}/pdf'
    # Exercise the real route's UUID parsing and integrity-checked delivery.
    assert client.get(url).status_code == 200
    gate = app.state.deliveries
    gate.active = gate.limit
    try:
        rejected = client.get(url)
        assert rejected.status_code == 503
        assert rejected.headers['retry-after'] == '5'
    finally:
        gate.active = 0


async def test_delivery_capacity_held_through_send_and_disconnect_cleans_up():
    gate = Capacity(1)
    state = SimpleNamespace(deliveries=gate, services=SimpleNamespace(settings=SimpleNamespace(delivery_timeout_seconds=2)))
    scope = {'type': 'http', 'method': 'GET', 'path': f'/api/reports/{uuid4()}/pdf',
             'app': SimpleNamespace(state=state)}
    sending, stopped = asyncio.Event(), asyncio.Event()
    events = asyncio.Queue()
    await events.put({'type': 'http.request', 'body': b''})
    async def app(scope, receive, send):
        try:
            await send({'type': 'http.response.start', 'status': 200, 'headers': []})
            await send({'type': 'http.response.body', 'body': b'%PDF-fixture'})
        finally:
            stopped.set()
    async def slow_send(message):
        if message['type'] == 'http.response.body':
            sending.set()
            await asyncio.Event().wait()
    middleware = DeliveryMiddleware(app)
    running = asyncio.create_task(middleware(scope, events.get, slow_send))
    await sending.wait()
    assert gate.active == 1
    rejected = []
    async def collect(message):
        rejected.append(message)
    await middleware(scope, events.get, collect)
    assert rejected[0]['status'] == 503
    await events.put({'type': 'http.disconnect'})
    await running
    assert stopped.is_set() and gate.active == 0


@pytest.mark.skipif(os.environ.get('IDF_BROWSER_RUNTIME_TESTS') != '1', reason='Requires installed Node/Playwright Chromium')
@pytest.mark.parametrize('cancel', [False, True])
async def test_busy_real_browser_timeout_cancel_and_concurrency_cleanup(monkeypatch, cancel):
    from src.tools.fetcher import FetchedDocument
    from src.tools.renderer import render_page
    entered = asyncio.Event()
    class Broker:
        # Include real Chromium startup under containment before the busy page.
        # This fixture deadline remains below the unchanged 25-second default.
        settings = Settings(_env_file=None, browser_timeout_seconds=10)
        async def fetch(self, url, max_bytes=None):
            entered.set()
            return FetchedDocument(url, b'<script>while(true){}</script>', 'text/html')
    fetcher = Broker()
    observed = []
    original = OwnedProcess.start
    async def observe(*args, **kwargs):
        child = await original(*args, **kwargs)
        observed.append((child.process.pid, kwargs['directory']))
        return child
    monkeypatch.setattr(OwnedProcess, 'start', observe)
    running = asyncio.create_task(render_page('https://example.com/spin', fetcher))
    try:
        await asyncio.wait_for(entered.wait(), 10)
        with pytest.raises(ProviderError) as error:
            await render_page('https://example.com/second', fetcher)
        assert error.value.code == 'runtime_busy'
        if cancel:
            running.cancel()
        with pytest.raises(asyncio.CancelledError if cancel else ProviderError):
            await running
    finally:
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert len(observed) == 1
    assert all(not process_alive(pid) and not Path(folder).exists() for pid, folder in observed)
    assert resources(fetcher).browser.active == 0


async def test_embedding_worker_cancel_and_capacity(monkeypatch):
    from src.models.embeddings import EmbeddingClient
    client = EmbeddingClient(Settings(_env_file=None))
    entered = asyncio.Event()
    observed = []
    original = OwnedProcess.start
    async def slow_start(*args, **kwargs):
        child = await original(sys.executable, '-c', 'import sys,time; sys.stdin.buffer.read(1); time.sleep(120)', **kwargs)
        observed.append((child.process.pid, kwargs['directory']))
        entered.set()
        return child
    monkeypatch.setattr(OwnedProcess, 'start', slow_start)
    running = asyncio.create_task(client.embed('Acme annual report 2022'))
    await entered.wait()
    with pytest.raises(ProviderError) as error:
        await client.embed('Acme annual report 2023')
    assert error.value.code == 'runtime_busy'
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running
    assert client.capacity.active == 0
    assert all(not process_alive(pid) and not Path(folder).exists() for pid, folder in observed)


async def test_delivery_deadline_cancels_hung_fetch_and_releases_capacity():
    gate = Capacity(1)
    state = SimpleNamespace(deliveries=gate, services=SimpleNamespace(settings=SimpleNamespace(delivery_timeout_seconds=0.05)))
    scope = {'type': 'http', 'method': 'GET', 'path': f'/api/reports/{uuid4()}/pdf', 'app': SimpleNamespace(state=state)}
    stopped = asyncio.Event()
    async def app(*args):
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()
    async def receive():
        await asyncio.Event().wait()
    responses = []
    async def send(message):
        responses.append(message)
    started = time.monotonic()
    await DeliveryMiddleware(app)(scope, receive, send)
    assert responses[0]['status'] == 503 and time.monotonic() - started < 1
    assert stopped.is_set() and gate.active == 0
