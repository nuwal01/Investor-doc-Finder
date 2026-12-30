"""Regressions derived from live international traces; synthetic evidence is not discovery."""
import asyncio
import gzip
import zlib

import pytest

from src.agent.controller import Agent
from src.agent.state import Company, ReportRequest, Task, TaskStatus
from src.config.settings import Settings
from src.tools import diagnostics
from src.tools.errors import ProviderError, VerificationError
from src.tools.fetcher import SafeFetcher, BoundedDecoder, begin_page_reads, end_page_reads
from src.tools.financial_content import financial_sections
from tests.test_reliability import full_pages
from tests.test_tools import pdf_bytes, verifier_for
from tests.test_tools import StubFetcher
from src.tools.fetcher import FetchedDocument
from src.tools.inspector import OfficialInspector


@pytest.mark.parametrize('encoding,compress', [('gzip', gzip.compress), ('deflate', zlib.compress)])
def test_compressed_content_has_encoded_and_decoded_limits(encoding, compress):
    content = b'<html>Official annual reports</html>' * 20
    encoded = compress(content)
    decoder = BoundedDecoder(encoding, len(content))
    assert b''.join(decoder.feed(encoded[i:i+5]) for i in range(0, len(encoded), 5)) == content
    decoder.finish()
    with pytest.raises(ProviderError, match='size limit'):
        BoundedDecoder(encoding, 100).feed(compress(b'x' * 100000))
    decoder = BoundedDecoder(encoding, len(content))
    decoder.feed(encoded[:-3])
    with pytest.raises(ProviderError, match='incomplete'):
        decoder.finish()
    decoder = BoundedDecoder(encoding, len(content))
    decoder.feed(encoded + b'extra')
    with pytest.raises(ProviderError, match='trailing'):
        decoder.finish()


async def test_completed_html_and_pdf_reuse_is_task_and_fetcher_local(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    other_fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if url.endswith('.pdf'):
            return 200, {'Content-Type': 'application/pdf'}, b'%PDF-fixture'
        return 200, {'Content-Type': 'text/html'}, b'<html>Official report links</html>'
    monkeypatch.setattr(fetcher, '_request', request)
    monkeypatch.setattr(other_fetcher, '_request', request)
    urls = ('https://example.com/reports', 'https://example.com/reports.pdf')
    token = begin_page_reads()
    try:
        for url in urls:
            original = await fetcher.fetch(url)
            reused = await fetcher.fetch(url)
            assert reused == original
            assert reused.content is original.content
            assert reused.redirect_chain == (url,) and reused.url == url
            assert calls.count(url) == 1
            assert await other_fetcher.fetch(url) == original
            assert calls.count(url) == 2
    finally:
        end_page_reads(token)
    for url in urls:
        await fetcher.fetch(url)
        assert calls.count(url) == 3
    token = begin_page_reads()
    try:
        for url in urls:
            await fetcher.fetch(url)
            await fetcher.fetch(url)
            assert calls.count(url) == 4
    finally:
        end_page_reads(token)


async def test_redirect_to_an_already_read_page_reuses_only_the_validated_destination(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if url.endswith('/alias'):
            return 302, {'Location': '/reports'}, b''
        return 200, {'Content-Type': 'text/html'}, b'Official reports'
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        original = await fetcher.fetch('https://example.com/reports')
        document = await fetcher.fetch('https://example.com/alias')
        assert await fetcher.fetch('https://example.com/alias') == document
    finally:
        end_page_reads(token)
    assert calls == ['https://example.com/reports', 'https://example.com/alias']
    assert document.redirect_chain == ('https://example.com/alias', 'https://example.com/reports')
    assert document.url == original.url and document.content is original.content
    assert document.content_type == original.content_type
    assert document.encoded_bytes == original.encoded_bytes


@pytest.mark.parametrize('redirect_limit,alias,allowed', [(2, '/alias', True), (1, '/alias', False),
                                                       (0, '/middle', False)])
async def test_reused_redirect_suffix_preserves_total_hop_budget(monkeypatch, redirect_limit, alias, allowed):
    fetcher = SafeFetcher(Settings(_env_file=None, max_redirects=2))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if url.endswith('/alias'):
            return 302, {'Location': '/middle'}, b''
        if url.endswith('/middle'):
            return 302, {'Location': '/reports'}, b''
        return 200, {'Content-Type': 'text/html'}, b'Official reports'
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        original = await fetcher.fetch('https://example.com/middle')
        fetcher.settings.max_redirects = redirect_limit
        if allowed:
            reused = await fetcher.fetch('https://example.com' + alias)
            assert reused.content is original.content and reused.url == original.url
            assert reused.redirect_chain == ('https://example.com/alias', 'https://example.com/middle',
                                             'https://example.com/reports')
        else:
            with pytest.raises(ProviderError, match='redirect limit'):
                await fetcher.fetch('https://example.com' + alias)
        assert calls == ['https://example.com/middle', 'https://example.com/reports'] + (
            ['https://example.com/alias'] if alias == '/alias' else [])
    finally:
        end_page_reads(token)


async def test_reused_redirect_suffix_cannot_loop_back_into_new_prefix(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if url.endswith('/middle'):
            return 302, {'Location': '/reports'}, b''
        if calls.count(url) == 1:
            return 200, {'Content-Type': 'text/html'}, b'Official reports'
        return 302, {'Location': '/middle'}, b''
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        await fetcher.fetch('https://example.com/middle')
        with pytest.raises(ProviderError, match='loop'):
            await fetcher.fetch('https://example.com/reports')
        assert calls == ['https://example.com/middle', 'https://example.com/reports',
                         'https://example.com/reports']
    finally:
        end_page_reads(token)


@pytest.mark.parametrize('cached_suffix', [False, True])
async def test_redirect_reuse_revalidates_private_destinations(monkeypatch, cached_suffix):
    from src.tools.fetcher import _page_reads
    fetcher = SafeFetcher(Settings(_env_file=None))
    public = 'https://example.com/reports'
    private = 'http://127.0.0.1/private'
    calls = []
    async def request(url, limit):
        calls.append(url)
        return 302, {'Location': public if cached_suffix else private}, b''
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        # Corrupted in-memory fixtures exercise both the new redirect and the
        # cached suffix. Real entries can only come from successful safe fetches.
        key_url = public if cached_suffix else private
        chain = (public, private) if cached_suffix else (private,)
        _page_reads.get()[(id(fetcher), key_url)] = FetchedDocument(private, b'private', 'text/html', chain)
        with pytest.raises(ProviderError, match='not public or permitted'):
            await fetcher.fetch('https://example.com/alias')
        assert calls == ['https://example.com/alias']
    finally:
        end_page_reads(token)


@pytest.mark.parametrize('encoded_bytes,body', [(200, b'Official reports'), (20, b'x' * 200)])
async def test_redirect_reuse_preserves_encoded_and_decoded_limits(monkeypatch, encoded_bytes, body):
    from src.tools.fetcher import _attempt
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []
    async def request(url, limit):
        calls.append(url)
        if url.endswith('/alias'):
            return 302, {'Location': '/reports'}, b''
        if max(encoded_bytes, len(body)) > limit:
            raise ProviderError('source_unavailable', 'The source exceeds the download size limit.')
        _attempt.get()['encoded_bytes'] = encoded_bytes
        return 200, {'Content-Type': 'text/html'}, body
    monkeypatch.setattr(fetcher, '_request', request)
    token = begin_page_reads()
    try:
        await fetcher.fetch('https://example.com/reports')
        with pytest.raises(ProviderError, match='size limit'):
            await fetcher.fetch('https://example.com/alias', max_bytes=100)
        assert calls == ['https://example.com/reports', 'https://example.com/alias',
                         'https://example.com/reports']
    finally:
        end_page_reads(token)


async def test_documentless_official_page_gets_one_early_alternate_query(monkeypatch):
    from tests.test_agent import make_agent, Search
    from src.memory.catalogue import MemoryCatalogue
    from types import SimpleNamespace
    class Discovery(Search):
        async def search(self, query):
            self.calls += 1
            urls = ['https://example.com/investors'] if self.calls == 1 else ['https://example.com/annual-report-2024.pdf']
            return [SimpleNamespace(url=url, title='Annual report 2024') for url in urls]
    source = 'https://example.com/investors'
    fetcher = StubFetcher({source: FetchedDocument(source,
        b'<title>Acme Industries</title><a href="/investors/old">Investor archive</a>', 'text/html')})
    # This regression exercises alternate-query scheduling. Real PDF worker startup
    # competes with the controller's five-second fixture budget under suite load.
    # PDF content and worker lifecycle have their own integration coverage.
    verifier, url = verifier_for(pdf_bytes(period='2024'), url='https://example.com/annual-report-2024.pdf')
    async def verify_fixture_content(fetcher, content, company, request, link_context):
        return verifier._verify_content(content, company, request, link_context)
    monkeypatch.setattr('src.runtime.parser.verify_content', verify_fixture_content)
    result = await make_agent(catalog=MemoryCatalogue([Company(name='Acme Industries', official_domains=['example.com'])]),
        search=Discovery(), inspector=OfficialInspector(fetcher), verifier=verifier).run('Acme Industries 2024 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert [row['kind'] for row in result.completed_actions] == ['search', 'inspect', 'search', 'fetch']
    assert result.provider_usage['exa'] == 2
    assert verifier.fetcher.calls == [url]


async def test_diagnostics_are_isolated_and_cancelled_calls_are_finalized():
    @diagnostics.timed('probe')
    async def wait():
        await asyncio.sleep(1)
    events = []
    token = diagnostics.bind(events)
    try:
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(.01):
                await wait()
    finally:
        diagnostics.reset(token)
    assert events[0]['status'] == 'cancelled'
    assert events[0]['elapsed_ms'] > 0
    assert 'secret' not in diagnostics.safe_url('https://user:secret@example.com/a?token=secret')


def test_official_filing_navigation_precedes_quarterly_pdf_and_news():
    request = ReportRequest(company_query='Acme', period_end_year=2023)
    links = ['https://news.example/annual-report-2023', 'https://acme.com/FY23_Q4_Statements.pdf',
             'https://investor.acme.com/sec-filings/default.aspx']
    assert Agent._rank_links(links, request, company=Company(name='Acme', official_domains=['acme.com']))[0] == links[2]
    links = ['https://acme.com/other-2024.pdf', 'https://acme.com/20F2023.pdf']
    assert Agent._rank_links(links, request)[0] == links[1]


def test_unavailable_alternative_does_not_erase_downloaded_pdf_rejection():
    task = Task(completed_actions=[{'kind': 'fetch', 'status': 'could_not_verify',
        'fetch_response': {'pdf_signature': True}, 'reason': 'Wrong document type: sustainability report'},
        {'kind': 'inspect', 'status': 'source_unavailable', 'reason': 'HTTP 403'}])
    Agent._finish_unverified(task, TaskStatus.LIMIT_REACHED, 'Limit')
    assert task.status == TaskStatus.COULD_NOT_VERIFY
    assert 'sustainability report' in task.message and 'also unavailable' in task.message


async def test_relative_shop_links_do_not_inherit_investor_navigation_relevance():
    url = 'https://example.com/investor-relations/index.html'
    html = b'<title>Acme investor relations</title><a href="www.example.com/shop">Shop</a><a href="settings">Settings</a><a href="2024.html">Annual report 2024</a>'
    result = await OfficialInspector(StubFetcher({url: FetchedDocument(url, html, 'text/html')})).inspect(
        url, Company(name='Acme', official_domains=['example.com']))
    assert result.page_links == ['https://example.com/investor-relations/2024.html']


async def test_full_annual_financial_statements_still_require_all_sections():
    company = Company(name='Acme Industries', official_domains=['example.com'])
    request = ReportRequest(company_query=company.name, period_end_year=2024)
    data = pdf_bytes(period='2024', heading='Annual Financial Statements')
    verifier, url = verifier_for(data)
    result = await verifier.verify(url, company, request)
    assert result.evidence['complete_financial_statements']
    pages = full_pages()
    pages[0] = 'Acme Industries\nAnnual Financial Statements 2022'
    pages[85] = 'No auditor opinion is included.'
    with pytest.raises(VerificationError, match='audit_opinion'):
        from src.tools.document_identity import document_identity
        document_identity(pages)


def test_combined_audit_with_explicit_section_dividers_keeps_bases_separate():
    pages = full_pages()
    audit = pages[85].replace('audited the consolidated financial', 'audited the consolidated and separate financial')
    # Keep the report long enough, but put the genuine financial sets next to the audit.
    group = [page.replace('Consolidated ', '') for page in pages[81:85]]
    standalone = [page.replace('Consolidated ', '') for page in pages[81:85]]
    combined = pages[:20] + [audit, 'Consolidated Financial Statements for the year ended 31 December 2022'] + group
    combined += ['Acme Industries Company Financial Statements for the year ended 31 December 2022'] + standalone + [pages[86]]
    for scope, expected in [('consolidated', 23), ('standalone', 28)]:
        evidence = financial_sections(combined, 2022, Company(name='Acme Industries'), scope)
        assert evidence['financial_statement_scope'] == scope
        assert evidence['financial_sections']['balance_sheet']['page'] == expected
    unscoped = [page if index not in {21, 26} else '' for index, page in enumerate(combined)]
    with pytest.raises(VerificationError, match='coherent'):
        financial_sections(unscoped, 2022, Company(name='Acme Industries'), 'standalone')
    # Removing the standalone table cannot borrow the explicitly consolidated table.
    combined[27] = 'Missing standalone balance sheet'
    with pytest.raises(VerificationError, match='coherent'):
        financial_sections(combined, 2022, Company(name='Acme Industries'), 'standalone')
