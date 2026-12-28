"""General regressions derived from observed issuer layouts and discovery failures."""
from types import SimpleNamespace

import pymupdf
import pytest

from src.agent.state import Company, ReportRequest, Task, TaskStatus
from src.memory.catalogue import MemoryCatalogue
from src.tools.document_identity import document_identity
from src.tools.errors import ProviderError, TransientSourceError, VerificationError
from src.tools.fetcher import FetchedDocument
from src.tools.inspector import OfficialInspector
from tests.test_agent import Search, make_agent, settings
from tests.test_tools import StubFetcher, pdf_bytes, verifier_for


def full_pages():
    with pymupdf.open(stream=pdf_bytes(), filetype="pdf") as pdf:
        return [page.get_text() for page in pdf]


@pytest.mark.parametrize('heading', ['Notes to the Group financial statements',
    'Overview and Notes to the Standalone Financial Statements'])
def test_actual_notes_heading_variations(heading):
    pages = full_pages()
    pages[84] = pages[84].replace('Notes to the financial statements', heading)
    if 'Standalone' in heading:
        pages = [page.replace('Consolidated', 'Standalone').replace('consolidated', 'standalone') for page in pages]
    assert document_identity(pages)['financial_sections']['notes']['page'] == 85


def test_notes_index_without_contents_label_cannot_replace_notes():
    pages = full_pages()
    pages[84] = 'Notes to the consolidated financial statements\n' + '\n'.join(
        f'{i}. Accounting policies and estimates {i + 180}' for i in range(35))
    with pytest.raises(VerificationError, match='notes'):
        document_identity(pages)


@pytest.mark.parametrize('continuation', [True, False])
def test_split_balance_sheet_requires_explicit_adjacent_continuation(continuation):
    pages = full_pages()
    pages[81] = 'Consolidated balance sheet\n' + '\n'.join(f'Assets receivables {i} 2022 2021' for i in range(25))
    pages.insert(82, ('Consolidated balance sheet (contd.)\n' if continuation else 'Management discussion\n')
        + '\n'.join(f'Liabilities payables {i} 2022 2021' for i in range(25)))
    if continuation:
        evidence = document_identity(pages)['financial_sections']['balance_sheet']
        assert evidence['pages'] == [82, 83]
    else:
        with pytest.raises(VerificationError, match='balance_sheet'):
            document_identity(pages)


async def test_financial_heading_drawn_after_table_uses_visual_reading_order():
    data = pdf_bytes()
    with pymupdf.open(stream=data, filetype='pdf') as pdf:
        page = pdf[81]
        page.add_redact_annot(page.rect)
        page.apply_redactions()
        rows = '\n'.join(f'Assets liabilities receivables {i} 2022 2021' for i in range(25))
        page.insert_textbox(pymupdf.Rect(40, 110, 570, 800), rows, fontsize=10)
        page.insert_text((40, 40), 'Consolidated balance sheet', fontsize=18)
        data = pdf.tobytes()
    verifier, _ = verifier_for(data)
    evidence = verifier._verify_content(data, Company(name='Acme Industries'),
        ReportRequest(company_query='Acme Industries', period_end_year=2022))
    assert evidence['financial_sections']['balance_sheet']['page'] == 82


async def test_direct_official_pdf_can_establish_company_after_full_verification():
    url = 'https://acmeindustries.com/annual-report-2022.pdf'
    verifier, _ = verifier_for(pdf_bytes(), url=url)
    catalogue = MemoryCatalogue()
    result = await make_agent(catalog=catalogue, search=Search([url]), verifier=verifier).run('Acme Industries 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert result.company.identity_evidence['method'].endswith('verified full annual-report PDF')
    assert result.provider_usage['exa'] == 1


async def test_failed_direct_pdf_does_not_save_unverified_company():
    url = 'https://acmeindustries.com/annual-report-2022.pdf'
    verifier, _ = verifier_for(pdf_bytes(heading='Sustainability report'), url=url)
    catalogue = MemoryCatalogue()
    result = await make_agent(catalog=catalogue, search=Search([url]), verifier=verifier).run('Acme Industries 2022 annual report')
    assert result.report is None
    assert await catalogue.resolve_company('Acme Industries') == []


async def test_initial_pdf_name_mismatch_can_retry_after_official_legal_name_resolution():
    source = 'https://acmeindustries.com/annual-reports/'
    target = 'https://acmeindustries.com/annual-report-2022.pdf'
    html = f'<title>Acmee Industries Limited</title><h1>Acmee Industries Limited</h1><a href="{target}">Annual report 2022</a>'.encode()
    fetcher = StubFetcher({source: FetchedDocument(source, html, 'text/html'),
        target: FetchedDocument(target, pdf_bytes(company='Acmee Industries Limited'), 'application/pdf')})
    from src.tools.verifier import PdfVerifier
    # This correctness case now starts two real isolated PDF workers. Allow
    # bounded startup time beyond the shared five-second mock-controller budget.
    result = await make_agent(catalog=MemoryCatalogue(), search=Search([target, source]),
        inspector=OfficialInspector(fetcher), verifier=PdfVerifier(fetcher),
        settings=settings(max_elapsed_seconds=15)).run('Acme Industries Limited 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert result.company.name == 'Acmee Industries Limited'
    assert result.verification_outcomes[0]['verified'] is False
    assert 'opening pages' in result.verification_outcomes[0]['reason']
    assert result.verification_outcomes[-1]['verified'] is True
    assert any('official page identifies' in step.message for step in result.progress)


async def test_alternate_query_gets_budget_before_irrelevant_queue_is_exhausted():
    class Discovery(Search):
        async def search(self, query):
            self.calls += 1
            urls = [f'https://acme.test/old-{i}.pdf' for i in range(12)] if self.calls == 1 else ['https://acme.test/annual-report-2022.pdf']
            return [SimpleNamespace(url=url, title='Archive' if self.calls == 1 else 'Annual report 2022') for url in urls]

    class Verify:
        async def verify(self, url, company, request, **kwargs):
            if '/old-' in url:
                raise VerificationError('Wrong document type: presentation')
            return SimpleNamespace(url=url, period='2022', period_end_year=2022, language='en',
                evidence={}, sha256='a' * 64, content=b'fixture')

    result = await make_agent(search=Discovery(), verifier=Verify(), settings=settings(max_tool_steps=10)).run('Acme 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert result.provider_usage['exa'] == 2
    assert len(result.completed_actions) <= 10


async def test_connection_failure_retries_within_task_budget_but_403_does_not():
    from tests.test_agent import Verifier
    class Flaky(Verifier):
        async def verify(self, *args, **kwargs):
            if not self.urls:
                self.urls.append(args[0])
                raise TransientSourceError()
            return await super().verify(*args, **kwargs)
    result = await make_agent(search=Search(['https://acme.test/right.pdf']), verifier=Flaky()).run('Acme 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert sum(bool(action.get('retry_scheduled')) for action in result.completed_actions) == 1
    assert result.provider_usage['exa'] == 1


async def test_all_blocked_sources_return_unavailable_even_on_step_limit():
    class Blocked:
        async def inspect(self, *args, **kwargs):
            raise ProviderError('source_unavailable', 'Source returned HTTP 403')
    result = await make_agent(search=Search(['https://acme.test/investors']), inspector=Blocked(),
        settings=settings(max_tool_steps=3)).run('Acme 2022 annual report')
    assert result.status == TaskStatus.SOURCE_UNAVAILABLE
    assert result.report is None
    assert not any(action.get('retry_scheduled') for action in result.completed_actions)


async def test_official_extensionless_download_preserves_context_and_word_failure_explanation():
    url = 'https://example.com/investor/annual-report-2022/download-center/'
    target = 'https://cdn.example.com/content/Annual_Report'
    html = f'<title>Acme Annual Report 2022</title><h2>Annual report 2022</h2><a href="{target}">Download</a>'.encode()
    page = await OfficialInspector(StubFetcher({url: FetchedDocument(url, html, 'text/html')})).inspect(
        url, Company(name='Acme', official_domains=['example.com']))
    assert target in page.pdf_links
    assert page.link_contexts[target]['heading'] == 'Annual report 2022'
    task = Task(query='Acme 2022 annual report', non_pdf_downloads=[{'url': target, 'format': 'Word (DOCX)'}],
        official_report_pages=[{'url': url, 'title': 'Acme Annual Report 2022'}])
    task = make_agent()._finish_unverified(task, TaskStatus.COULD_NOT_VERIFY, 'No PDF verified.')
    assert 'Word (DOCX)' in task.message and 'official report page' in task.message
    assert task.report is None


async def test_download_center_is_navigation_and_its_period_ranks_before_old_centers():
    url = 'https://example.com/reports/ar23/index.html'
    targets = ['https://example.com/reports/ar11/download_center.html',
               'https://example.com/reports/ar23/download-center/index.html']
    html = ('<title>Acme Annual Report 2023</title><h2>Annual report</h2>'
        + ''.join(f'<a href="{target}">Download Center</a>' for target in targets)).encode()
    page = await OfficialInspector(StubFetcher({url: FetchedDocument(url, html, 'text/html')})).inspect(
        url, Company(name='Acme', official_domains=['example.com']))
    assert not page.pdf_links and set(page.page_links) == set(targets)
    from src.agent.controller import Agent
    assert Agent._rank_links(page.page_links, ReportRequest(company_query='Acme', period_end_year=2023),
        page.link_contexts)[0] == targets[1]
