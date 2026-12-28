"""Deterministic failure/retry regressions; these do not prove live discovery."""
from datetime import timedelta

from src.agent.state import Report, TaskStatus, utcnow
from src.tools.errors import TransientSourceError
from src.tools.errors import ProviderError
from src.tools.fetcher import SafeFetcher, begin_page_reads, end_page_reads
from src.config.settings import Settings
import pytest
from src.agent.state import Company
from src.tools.inspector import OfficialInspector, begin_inspections, end_inspections
from src.tools.fetcher import FetchedDocument
from tests.test_tools import StubFetcher
from tests.test_agent import Catalogue, Search, Verifier, make_agent, settings


async def test_temporary_source_failure_does_not_quarantine_stale_report():
    class Store(Catalogue):
        quarantined = []
        async def quarantine_report(self, report, reason):
            self.quarantined.append(report.id)
    class Offline(Verifier):
        async def verify(self, *args, **kwargs):
            raise TransientSourceError()
    store = Store()
    store.reports = [Report(company_id=store.company.id, company_name='Acme', period='FY 2021–2022',
        period_end_year=2022, language='en', pdf_url='https://acme.test/report.pdf',
        verified_at=utcnow() - timedelta(days=30), sha256='a' * 64)]
    agent = make_agent(catalog=store, verifier=Offline(), search=Search(urls=[]),
                       settings=settings(unresolved_retry_seconds=120))
    first = await agent.run('Acme 2022 annual report')
    assert first.report is None
    assert store.quarantined == []
    agent.verifier = Verifier()
    retry = await agent.run('Acme 2022 annual report')
    assert retry.status == TaskStatus.COMPLETED and retry.cache_hit
    assert retry.interpreted_request == first.interpreted_request
    assert retry.provider_usage['exa'] == 0


async def test_unexpected_verifier_failure_is_technical_not_content_rejection():
    class Broken(Verifier):
        async def verify(self, *args, **kwargs):
            raise RuntimeError('private internal detail')
    result = await make_agent(verifier=Broken()).run('Acme 2022 annual report')
    assert result.report is None
    assert any(row.get('reason_code') == 'verification_technical_failure' for row in result.verification_outcomes)
    assert 'private internal detail' not in result.model_dump_json()


async def test_failed_first_discovery_then_retry_uses_identical_filters_and_recovers():
    from src.agent.state import Task, SearchFilters
    class Intermittent(Verifier):
        unavailable = True
        async def verify(self, *args, **kwargs):
            if self.unavailable:
                raise TransientSourceError()
            return await super().verify(*args, **kwargs)
    verifier = Intermittent()
    agent = make_agent(verifier=verifier, search=Search(['https://acme.test/right.pdf']),
                       settings=settings(unresolved_retry_seconds=120))
    filters = SearchFilters(language='en', financial_scope='prefer_consolidated', period_end_year=2022)
    first = await agent.run('Acme 2022 annual report', Task(filters=filters))
    assert first.status == TaskStatus.SOURCE_UNAVAILABLE and not first.report
    assert sum(bool(row.get('retry_scheduled')) for row in first.completed_actions) == 1
    verifier.unavailable = False
    retry = await agent.run('Acme 2022 annual report', Task(filters=filters))
    assert retry.status == TaskStatus.COMPLETED and not retry.recent_outcome_hit
    assert retry.interpreted_request == first.interpreted_request
    assert retry.filters == first.filters and retry.provider_usage['exa'] == 1


async def test_unresolved_cache_cannot_hide_new_verified_catalogue_result():
    agent = make_agent(search=Search(urls=[]), settings=settings(unresolved_retry_seconds=120))
    first = await agent.run('Acme 2022 annual report')
    assert first.status == TaskStatus.NOT_FOUND
    # Another search/worker can populate shared memory while this process retains a miss.
    report = Report(company_id=agent.catalog.company.id, company_name='Acme', period='FY 2021–2022',
        period_end_year=2022, language='en', pdf_url='https://acme.test/right.pdf', sha256='a' * 64)
    await agent.catalog.save_report(report)
    retry = await agent.run('Acme 2022 annual report')
    assert retry.status == TaskStatus.COMPLETED and retry.cache_hit
    assert not retry.recent_outcome_hit and retry.provider_usage['exa'] == 0


async def test_denied_source_is_fetched_once_per_task_and_retried_next_task(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        return 403, {'Content-Type': 'text/html'}, b''
    monkeypatch.setattr(fetcher, '_request', request)
    for expected in [1, 2]:
        token = begin_page_reads()
        try:
            for _ in range(3):
                with pytest.raises(ProviderError, match='HTTP 403'):
                    await fetcher.fetch('https://example.com/report.pdf')
            assert len(calls) == expected
        finally:
            end_page_reads(token)


async def test_transient_download_is_not_memoized(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if len(calls) == 1:
            raise TimeoutError()
        return 200, {'Content-Type': 'application/pdf'}, b'%PDF-fixture'
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        with pytest.raises(TransientSourceError):
            await fetcher.fetch('https://example.com/report.pdf')
        assert (await fetcher.fetch('https://example.com/report.pdf')).content == b'%PDF-fixture'
        assert len(calls) == 2
    finally:
        end_page_reads(token)


async def test_exact_official_inspection_reuses_rendered_links_within_task(monkeypatch):
    source = 'https://example.com/annual-reports'
    html = b'<title>Acme investor relations</title><script type="module" src="/app.js"></script>'
    fetcher = StubFetcher({source: FetchedDocument(source, html, 'text/html')})
    calls = []
    async def render(url, fetcher):
        calls.append(url)
        return b'<title>Acme reports</title><a href="/report.pdf">Annual report 2022</a>', []
    monkeypatch.setattr('src.tools.renderer.render_page', render)
    company = Company(name='Acme', official_domains=['example.com'])
    for expected in [1, 3]:
        token = begin_inspections()
        try:
            first = await OfficialInspector(fetcher).inspect(source, company)
            # A different inspector instance is used by provenance verification.
            second = await OfficialInspector(fetcher).inspect(source, company)
            assert first.pdf_links == second.pdf_links == ['https://example.com/report.pdf']
            assert len(calls) == expected
            # Cached provenance is isolated by issuer, aliases and official domains.
            other = await OfficialInspector(fetcher).inspect(source, Company(name='Other', official_domains=['example.com']))
            assert not other.official and len(calls) == expected + 1
        finally:
            end_inspections(token)


async def test_stale_html_pdf_is_not_reverified_through_another_source():
    source = 'https://acme.test/investors'
    stale = 'https://acme.test/annual-2022.pdf'
    class Inspector:
        async def inspect(self, url, company):
            from types import SimpleNamespace
            return SimpleNamespace(url=url, title='Acme Annual reports', text='Acme 2022',
                official=True, pdf_links=[stale], page_links=[])
    class Stale(Verifier):
        async def verify(self, url, company, request, **kwargs):
            from src.tools.errors import StaleDocument
            self.urls.append(url)
            raise StaleDocument(url)
    verifier = Stale()
    agent = make_agent(search=Search([stale, source]), inspector=Inspector(), verifier=verifier)
    task = await agent.run('Acme 2022 annual report')
    assert task.report is None
    assert verifier.urls == [stale]


async def test_early_alternate_at_five_actions_is_not_displaced_by_third_query():
    from types import SimpleNamespace
    class Discovery(Search):
        queries = []
        async def search(self, query):
            self.queries.append(query)
            self.calls += 1
            urls = (['https://acme.test/reports', 'https://acme.test/investors'] if self.calls == 1 else
                    ['https://acme.test/right.pdf'] if 'financial statements' in query else [])
            return [SimpleNamespace(url=url, title='Acme Annual reports') for url in urls]
    class Inspector:
        async def inspect(self, url, company):
            return SimpleNamespace(url=url, title='Acme annual reports', text='Acme 2022', official=True,
                pdf_links=[f'https://acme.test/wrong-{i}.pdf' for i in range(3)] if url.endswith('/reports') else [],
                page_links=[])
    discovery = Discovery()
    result = await make_agent(search=discovery, inspector=Inspector(),
        settings=settings(max_tool_steps=8)).run('Acme 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert len(discovery.queries) == 2 and 'financial statements' in discovery.queries[1]
    assert result.provider_usage['exa'] == 2


def test_summary_counts_continue_when_detail_buffer_is_full():
    import time
    from src.tools import diagnostics
    events = []
    token = diagnostics.bind(events)
    try:
        for _ in range(600):
            diagnostics.record('http_attempt', time.perf_counter(), hostname='example.com', status=403)
        assert len(events) == 500
        assert diagnostics.summary(events)['http_attempt']['count'] == 600
        assert diagnostics.summary(events)['http_attempt']['http_status_counts'] == {'403': 600}
    finally:
        diagnostics.reset(token)


def test_pdf_timeout_is_not_hidden_by_unrelated_incomplete_documents():
    from src.agent.controller import Agent
    from src.agent.state import Task
    task = Task(completed_actions=[
        {'kind': 'fetch', 'status': 'could_not_verify', 'reason': 'Incomplete annual report: missing notes.',
         'fetch_response': {'pdf_signature': True}},
        {'kind': 'fetch', 'status': 'source_unavailable', 'reason_code': 'http_timeout'},
    ])
    result = Agent._finish_unverified(task, TaskStatus.COULD_NOT_VERIFY, 'No report verified.')
    assert result.status == TaskStatus.SOURCE_UNAVAILABLE
    assert 'timed out' in result.message
    assert 'Other downloaded candidates' in result.message
    assert 'another reporting year' not in result.message
    assert result.report is None


async def test_fetch_deadline_is_logged_as_timeout_and_external_cancellation_stays_cancelled():
    import asyncio
    from src.tools import diagnostics
    class Waiting(SafeFetcher):
        async def _request(self, url, limit):
            await asyncio.sleep(10)
    events = []
    token = diagnostics.bind(events)
    try:
        with pytest.raises(TransientSourceError) as exc:
            await Waiting(Settings(http_timeout_seconds=0.1)).fetch('https://example.com/report.pdf')
        assert exc.value.reason_code == 'http_timeout'
        assert diagnostics.summary(events)['http_attempt']['error_counts'] == {'timeout': 1}
        pending = asyncio.create_task(Waiting(Settings()).fetch('https://example.com/report.pdf'))
        await asyncio.sleep(0.01)
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        assert diagnostics.summary(events)['http_attempt']['error_counts'] == {'timeout': 1, 'cancelled': 1}
    finally:
        diagnostics.reset(token)


async def test_incomplete_candidate_then_pdf_outage_retries_without_cached_failure():
    from src.agent.state import Task, SearchFilters
    from src.tools.errors import VerificationError
    class Mixed(Verifier):
        offline = True
        async def verify(self, url, *args, **kwargs):
            if 'wrong' in url:
                error = VerificationError('Incomplete annual report: missing notes.')
                error.fetch_response = {'pdf_signature': True}
                raise error
            if self.offline:
                error = TransientSourceError()
                error.reason_code = 'http_timeout'
                raise error
            return await super().verify(url, *args, **kwargs)
    verifier = Mixed()
    agent = make_agent(verifier=verifier, settings=settings(unresolved_retry_seconds=120))
    filters = SearchFilters(language='en', financial_scope='prefer_consolidated', period_end_year=2022)
    first = await agent.run('Acme 2022 annual report', Task(filters=filters))
    assert first.status == TaskStatus.SOURCE_UNAVAILABLE and first.report is None
    assert sum(bool(row.get('retry_scheduled')) for row in first.completed_actions) == 1
    verifier.offline = False
    retry = await agent.run('Acme 2022 annual report', Task(filters=filters))
    assert retry.status == TaskStatus.COMPLETED and not retry.recent_outcome_hit
    assert retry.interpreted_request == first.interpreted_request
    assert retry.report.pdf_url.endswith('/right.pdf')
    assert retry.provider_usage['exa'] == 1
