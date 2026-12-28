"""General regressions: fictional issuers and actual content constraints, not seeded answers."""
import pytest
import pymupdf

from src.agent.controller import Agent
from src.agent.parsing import normalize_company, parse_request
from src.agent.state import Company, Report, TaskStatus
from src.memory.catalogue import MemoryCatalogue
from src.tools.document_identity import VERIFICATION_VERSION, current_verification, document_identity
from src.tools.errors import VerificationError
from src.tools.fetcher import FetchedDocument
from src.tools.filings import filing_authority
from src.tools.financial_content import financial_sections
from src.tools.inspector import OfficialInspector, identity_match
from src.tools.verifier import PdfVerifier
from tests.test_agent import Search, make_agent
from tests.test_reliability import full_pages
from tests.test_tools import StubFetcher, pdf_bytes


def test_plural_cash_flows_title_still_requires_complete_numeric_statements():
    pages = full_pages()
    pages = [p.replace('cash flow statement', 'cash flows statements').replace('Cash flow statement', 'Cash flows statements').replace('Cash Flow Statement', 'Cash Flows Statements')
             for p in pages]
    assert document_identity(pages)['complete_financial_statements']
    cash_page = document_identity(pages)['financial_sections']['cash_flows']['page'] - 1
    pages[cash_page] = 'Cash flows statements\n2022 2021\nFigures are provided in another report.'
    with pytest.raises(VerificationError, match='cash_flows'):
        document_identity(pages)


@pytest.mark.parametrize('name,domain', [('Delta River Chemicals Limited', 'drcl.in'),
                                       ('Royal Bank of Mountains', 'rbm.com'), ('Koç Ventures', 'koc.com.tr')])
def test_initials_propose_domains_without_certifying_identity(name, domain):
    assert Agent._plausible_domain('https://' + domain + '/reports', name)
    assert not Agent._plausible_domain('https://reports-aggregator.example/report', name)


def test_native_names_remain_distinct_and_aliases_need_explicit_evidence():
    assert normalize_company('日本企業株式会社') != normalize_company('別の企業株式会社')
    assert normalize_company('أرامكو') != normalize_company('شركة مختلفة')
    assert identity_match('日本企業株式会社', Company(name='日本企業株式会社'))
    assert not identity_match('Another Issuer', Company(name='日本企業株式会社'))
    assert parse_request('Royal Bank of Mountains 2023 annual report').request.company_query == 'Royal Bank of Mountains'


@pytest.mark.parametrize('query,language,name', [
    ('Koç Ventures 2023 faaliyet raporu in Turkish', 'tr', 'Koç Ventures'),
    ('شركة المثال 2023 التقرير السنوي in Arabic', 'ar', 'شركة المثال'),
    ('日本企業株式会社 2024 有価証券報告書 in Japanese', 'ja', '日本企業株式会社'),
    ('Koç Ventures 2023 faaliyet raporu in English', 'en', 'Koç Ventures'),
])
def test_native_terms_preserve_explicit_report_language(query, language, name):
    request = parse_request(query).request
    assert request.language == language and request.company_query == name


def test_submission_letter_needs_actual_enclosed_cover_and_complete_statements():
    pages = ['Submission of Annual Report. Enclosed for filing. Acme Industries FY 2021-2022'] + full_pages()
    result = document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))
    assert result['cover_page'] == 2 and result['submission_letter_pages'] == [1]
    pages[1] = 'Enclosure missing. See the company website for the annual report.'
    with pytest.raises(VerificationError):
        document_identity(pages[:1] + ['No enclosed report'] * 30)


@pytest.mark.parametrize('section', [81, 82, 83, 84, 85])
def test_every_required_financial_section_is_mandatory(section):
    pages = full_pages()
    pages[section] = 'See the separate financial statements on our website.'
    with pytest.raises(VerificationError, match='Incomplete annual report'):
        document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))


def test_current_cover_cannot_authorize_previous_year_statements():
    pages = full_pages()
    pages[81] = 'Annual report 2022\n' + pages[81].replace('2022', '2021').replace('2021', '2020')
    with pytest.raises(VerificationError, match='balance_sheet'):
        document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))


def test_numbers_in_an_index_are_not_actual_financial_rows():
    pages = full_pages()
    pages[83] = 'Consolidated cash flow statement\n2022 2021\nOperating activities\nInvesting activities\nFinancing activities\n' + ('See the separate financial statements for amounts. ' * 40) + '\n'.join(str(i) for i in range(50))
    with pytest.raises(VerificationError, match='cash_flows'):
        document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))


def test_a_different_issuer_audit_is_not_sufficient():
    pages = full_pages()
    pages[85] = pages[85].replace('Acme Industries', 'Other Holdings')
    with pytest.raises(VerificationError, match='audit'):
        document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))


def test_consolidated_statements_cannot_borrow_standalone_audit_or_notes():
    for index in [84, 85]:
        pages = full_pages()
        pages[index] = pages[index].replace('consolidated', 'standalone').replace('Notes to the financial', 'Notes to the standalone financial')
        with pytest.raises(VerificationError, match='coherent'):
            document_identity(pages, expected_year=2022, company=Company(name='Acme Industries'))


def test_scope_is_selected_from_complete_sets_and_respects_explicit_request():
    consolidated = full_pages()
    standalone = [p.replace('Consolidated', 'Standalone').replace('consolidated', 'standalone') for p in consolidated]
    pages = standalone + consolidated[81:]
    assert document_identity(pages)['financial_statement_scope'] == 'consolidated'
    assert document_identity(pages, preference='standalone')['financial_statement_scope'] == 'standalone'
    assert parse_request('Acme 2022 standalone annual report').request.financial_scope == 'standalone'


@pytest.mark.parametrize('url', ['https://archives.nseindia.com.evil.test/annual_reports/a.pdf',
    'http://archives.nseindia.com/annual_reports/a.pdf', 'https://archives.nseindia.com/other/a.pdf',
    'https://user@archives.nseindia.com/annual_reports/a.pdf',
    'https://archives.nseindia.com:no/annual_reports/a.pdf',
    'https://archives.nseindia.com/annual_reports/%2e%2e/other/a.pdf'])
def test_exchange_trust_has_exact_authority_and_route_boundaries(url):
    assert filing_authority(url) is None


async def test_exchange_filing_verified_without_turning_exchange_into_issuer_domain():
    url = 'https://archives.nseindia.com/annual_reports/example.pdf'
    fetcher = StubFetcher({url: FetchedDocument(url, pdf_bytes(), 'application/pdf')})
    result = await make_agent(catalog=MemoryCatalogue(), search=Search([url]),
        verifier=PdfVerifier(fetcher)).run('Acme Industries 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert result.company.official_domains == []
    assert result.report.evidence['official_provenance']['kind'] == 'exchange_filed'


async def test_stale_pdf_html_is_inspected_for_current_links_with_same_budget():
    old = 'https://acmeindustries.com/old.pdf'
    new = 'https://acmeindustries.com/current.pdf'
    html = f'<title>Acme Industries</title><a href="{new}">Annual report 2022</a>'.encode()
    fetcher = StubFetcher({old: FetchedDocument(old, html, 'text/html'),
        new: FetchedDocument(new, pdf_bytes(), 'application/pdf')})
    result = await make_agent(catalog=MemoryCatalogue(), search=Search([old]),
        inspector=OfficialInspector(fetcher), verifier=PdfVerifier(fetcher)).run('Acme Industries 2022 annual report')
    assert result.status == TaskStatus.COMPLETED and result.report.pdf_url == new
    assert result.verification_outcomes[0]['verified'] is False
    assert 'HTML' in result.verification_outcomes[0]['reason']
    assert result.provider_usage['exa'] == 1


def test_old_or_incomplete_evidence_cannot_authorize_cached_delivery():
    evidence = {'verification_version': 'idf-pdf-v7', 'full_report': True, 'detected_document_type': 'annual_report'}
    assert not current_verification(evidence)
    evidence['verification_version'] = VERIFICATION_VERSION
    assert not current_verification(evidence)


async def test_legacy_cache_missing_cash_flow_is_quarantined_in_place():
    company = Company(name='Acme Industries', official_domains=['example.com'])
    url = 'https://example.com/old.pdf'
    with pymupdf.open(stream=pdf_bytes(), filetype='pdf') as pdf:
        pdf.delete_page(83)
        data = pdf.tobytes()
    report = Report(company_id=company.id, company_name=company.name, period='FY 2021–2022',
        period_end_year=2022, language='en', pdf_url=url, sha256='a'*64,
        evidence={'verification_version': 'idf-pdf-v7', 'full_report': True})
    catalogue = MemoryCatalogue([company], [report])
    fetcher = StubFetcher({url: FetchedDocument(url, data, 'application/pdf')})
    result = await make_agent(catalog=catalogue, search=Search([]), verifier=PdfVerifier(fetcher)).run('Acme Industries 2022 annual report')
    assert result.report is None
    preserved = await catalogue.get_report(report.id)
    assert preserved.id == report.id and preserved.evidence['quarantined']
    assert 'cash_flows' in preserved.evidence['quarantine_reason']


async def test_complete_standalone_fallback_retained_after_bounded_consolidated_search():
    url = 'https://acmeindustries.com/report.pdf'
    data = pdf_bytes()
    with pymupdf.open(stream=data, filetype='pdf') as pdf:
        for page in [pdf[81], pdf[82], pdf[83], pdf[85]]:
            text = page.get_text().replace('Consolidated', 'Standalone').replace('consolidated', 'standalone')
            page.add_redact_annot(page.rect)
            page.apply_redactions()
            page.insert_textbox(pymupdf.Rect(40, 40, 570, 800), text, fontsize=9)
        data = pdf.tobytes()
    fetcher = StubFetcher({url: FetchedDocument(url, data, 'application/pdf')})
    result = await make_agent(catalog=MemoryCatalogue(), search=Search([url]), verifier=PdfVerifier(fetcher)).run('Acme Industries 2022 annual report')
    assert result.status == TaskStatus.COMPLETED
    assert result.report.evidence['financial_statement_scope'] == 'standalone'
    assert result.provider_usage['exa'] == 2


@pytest.mark.parametrize('language', ['tr', 'ja', 'ar'])
def test_equivalent_native_titles_need_actual_figures_notes_and_independent_audit(language):
    titles = {
        'tr': ['Konsolide Bilançolar', 'Konsolide Gelir Tabloları', 'Konsolide Nakit Akış Tabloları',
               'Konsolide Finansal Tablolara İlişkin Notlar', 'Bağımsız Denetçi Raporu\nAlfa Holding konsolide tabloları denetlemiş ve gerçeğe uygun.'],
        'ja': ['連結財政状態計算書', '連結損益計算書', '連結キャッシュ・フロー計算書',
               '連結財務諸表注記', '独立監査人の監査報告書\nAlfa Holding 連結財務諸表について監査を行った。適正に表示している。'],
        'ar': ['قائمة المركز المالي الموحدة', 'قائمة الدخل الموحدة', 'قائمة التدفقات النقدية الموحدة',
               'إيضاحات حول القوائم المالية الموحدة', 'تقرير المراجع المستقل\nراجعنا القوائم المالية الموحدة Alfa Holding وهي تعرض بعدالة.'],
    }[language]
    rows = {'tr': ['Varlıklar yükümlülükler alacaklar', 'Hasılat kar vergi', 'İşletme yatırım finansman'],
            'ja': ['資産 負債 資本', '収益 利益 費用', '営業 投資 財務'],
            'ar': ['الأصول الالتزامات حقوق', 'الإيرادات ربح تكلفة', 'التشغيلية الاستثمارية التمويلية']}[language]
    pages = ['Annual report 2022 Alfa Holding'] + ['Corporate governance ' * 50] * 20
    for title, labels in zip(titles[:3], rows):
        pages.append(title + '\n2022 2021\n' + '\n'.join(f'{labels} {i+100}.50 {i+90}.25' for i in range(20)))
    prose = 'The accounting policies explain measurement recognition and preparation of the financial statements and provide information about the business and its operations for investors. '
    pages.append(titles[3] + '\n' + prose * 10)
    pages.append(titles[4] + '\n2022\n' + prose * 10)
    evidence = financial_sections(pages, 2022, Company(name='Alfa Holding'))
    assert evidence['financial_statement_scope'] == 'consolidated'
    pages[-3] = titles[2] + '\n2022 2021\n' + 'No figures available. ' * 50
    with pytest.raises(VerificationError, match='cash_flows'):
        financial_sections(pages, 2022, Company(name='Alfa Holding'))
