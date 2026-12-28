"""Regression coverage for document identity, discovery, clarification and old cache data."""
import pytest
import pymupdf

from src.agent.controller import Agent
from src.agent.parsing import normalize_company
from src.agent.state import Company, ReportRequest, Report, Task
from src.memory.catalogue import MemoryCatalogue
from src.tools.document_identity import current_verification
from src.tools.errors import VerificationError
from src.tools.fetcher import FetchedDocument
from src.tools.inspector import OfficialInspector, identity_match
from tests.test_tools import pdf_bytes, verifier_for, StubFetcher, ENGLISH
from tests.test_agent import make_agent, Search
from tests.test_api import bundle as api_bundle, USER_B

bundle = api_bundle


@pytest.mark.parametrize("name,domain", [("Hermès International", "finance.hermes.com"),
    ("Hikma", "www.hikma.com"), ("Krishana Phoschem Limited", "www.krishnaphoschem.com")])
def test_four_case_domain_proposals(name, domain):
    assert Agent._plausible_domain("https://" + domain + "/investors", name)
    assert not Agent._plausible_domain("https://" + domain + ".attacker.org/investors", name)


def test_unicode_alias_identity():
    assert normalize_company("Herme\u0300s International") == normalize_company("Hermes International")
    assert identity_match("HERMÈS INTERNATIONAL", Company(name="Hermes International"))
    assert identity_match("Krishana Phoschem Ltd.", Company(name="Krishana Phoschem Limited"))
    assert not identity_match("Krishana Chemicals", Company(name="Krishana Phoschem Limited"))


def test_discovery_query_variation_removes_only_trailing_legal_suffixes():
    from src.agent.parsing import discovery_name
    assert discovery_name("Example Industries Ltd.") == "Example Industries"
    assert discovery_name("Example International plc") == "Example International"
    assert discovery_name("Limited Brands") == "Limited Brands"


def test_leading_article_and_short_brand_are_only_domain_proposals():
    assert normalize_company("The Acme Group plc") == normalize_company("Acme Group")
    assert Agent._plausible_domain("https://www.acme.com/investors", "The Acme Group plc")
    assert not Agent._plausible_domain("https://www.acme.com.attacker.net/investors", "The Acme Group plc")


async def test_generic_report_cover_requires_official_annual_label_and_full_content():
    data = pdf_bytes(company="Acme Industries", period="", heading="Report for fiscal 2024",
                     body="Financial year ended 30 September 2024. " + ENGLISH)
    verifier, _ = verifier_for(data)
    company = Company(name="Acme Industries")
    request = ReportRequest(company_query=company.name, period_end_year=2024)
    with pytest.raises(VerificationError, match="cover"):
        verifier._verify_content(data, company, request)
    result = verifier._verify_content(data, company, request, {"anchor_text": "Annual report 2024"})
    assert result["full_report"] and result["official_annual_label_required"]
    assert result["reporting_period_end_date"] == "2024-09-30"


def test_library_folder_does_not_misclassify_link_ranking():
    full = "https://example.com/results/annual-reports/acme-annual-report-2024.pdf"
    extract = "https://example.com/results/annual-reports/financial-statements-2024.pdf"
    assert Agent._rank_links([extract, full], ReportRequest(company_query="Acme", period_end_year=2024))[0] == full


def test_legal_suffix_in_domain_is_a_proposal_not_identity_proof():
    assert Agent._plausible_domain("https://www.acmeplc.com/investors", "Acme plc")
    assert not Agent._plausible_domain("https://www.acmeplc.com.attacker.net/investors", "Acme plc")


async def test_financial_extract_with_running_annual_title_and_all_sections_is_rejected():
    data = pdf_bytes(company="Acme Industries", period="2024",
                     heading="Financial statements\nContents\nAnnual Report")
    verifier, url = verifier_for(data)
    # Put section content first, as in a separately published financial extract.
    with pymupdf.open(stream=data, filetype="pdf") as source, pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((40, 40), "Financial statements\nContents\nAcme Industries\nAnnual Report 2024")
        pdf.insert_pdf(source, from_page=1)
        extracted = pdf.tobytes()
    verifier, url = verifier_for(extracted)
    with pytest.raises(VerificationError, match="Report extract"):
        await verifier.verify(url, Company(name="Acme Industries", official_domains=["example.com"]),
                              ReportRequest(company_query="Acme Industries", period_end_year=2024))


async def test_full_report_with_cash_flow_on_right_of_spread_is_verified():
    data = pdf_bytes(company="Acme Industries", period="2024")
    with pymupdf.open(stream=data, filetype="pdf") as source, pymupdf.open() as pdf:
        pdf.insert_pdf(source, to_page=82)
        page = pdf.new_page(width=1190, height=842)
        page.insert_textbox(pymupdf.Rect(30, 30, 560, 810), ENGLISH * 8, fontsize=9)
        rows = "\n".join(f"Operating investing financing cash net {i} 2024 2023" for i in range(22))
        page.insert_textbox(pymupdf.Rect(630, 30, 1160, 810), "Consolidated cash flow statement\n" + rows, fontsize=10)
        pdf.insert_pdf(source, from_page=84)
        spread = pdf.tobytes()
    verifier, url = verifier_for(spread)
    result = await verifier.verify(url, Company(name="Acme Industries", official_domains=["example.com"]),
                                   ReportRequest(company_query="Acme Industries", period_end_year=2024))
    assert result.evidence["financial_sections"]["cash_flows"]["page"] == 84


@pytest.mark.parametrize("heading,missing", [("Consolidated balance sheet", "balance_sheet"),
    ("Consolidated income statement", "income_statement"), ("Consolidated cash flow statement", "cash_flows")])
def test_narrative_mentions_with_numbers_do_not_replace_statement_headings(heading, missing):
    from src.tools.document_identity import document_identity
    with pymupdf.open(stream=pdf_bytes(), filetype="pdf") as pdf:
        pages = [page.get_text().replace(heading, "The discussion refers to the " + heading.lower() + " and its performance.") for page in pdf]
    with pytest.raises(VerificationError, match=missing):
        document_identity(pages)


def test_full_consolidated_heading_is_preferred_to_early_generic_summary():
    from src.tools.document_identity import document_identity
    with pymupdf.open(stream=pdf_bytes(), filetype="pdf") as pdf:
        pages = [page.get_text() for page in pdf]
    pages[3] = pages[82].replace('Consolidated income statement', 'Income statement')
    assert document_identity(pages)['financial_sections']['income_statement']['page'] == 83


@pytest.mark.parametrize("heading", ["Sustainability Report", "ESG Report", "BRSR Report", "Interim Report",
                                     "Investor Presentation", "Full-year Results", "CSR Extract"])
async def test_wrong_types_rejected_even_with_annual_mentions_and_financial_content(heading):
    data = pdf_bytes(company="Tullow Oil", period="2024", heading=heading,
                     body="See our Annual Report 2024 for the complete financial statements. " + ENGLISH)
    verifier, url = verifier_for(data)
    with pytest.raises(VerificationError, match="Wrong document type"):
        await verifier.verify(url, Company(name="Tullow Oil", official_domains=["example.com"]),
                              ReportRequest(company_query="Tullow Oil", period_end_year=2024))


@pytest.mark.parametrize("heading,kind", [("Annual Report and Accounts", "annual_report"),
                                          ("Universal Registration Document", "universal_registration_document")])
async def test_complete_annual_equivalents_and_sustainability_sections(heading, kind):
    data = pdf_bytes(company="Hermes International", period="2022", heading=heading,
                     body=ENGLISH + " Sustainability sections describe our climate and social reporting. ")
    verifier, url = verifier_for(data)
    result = await verifier.verify(url, Company(name="Hermes International", official_domains=["example.com"]),
                                   ReportRequest(company_query="Hermes International", period_end_year=2022))
    assert result.evidence["detected_document_type"] == kind
    assert result.evidence["financial_sections"]["audit_opinion"]["page"] > 80
    assert current_verification(result.evidence)


async def test_csr_extract_with_urd_footer_is_not_full_report():
    with pymupdf.open() as pdf:
        for i in range(30):
            p = pdf.new_page()
            p.insert_text((40, 40), "Hermes International\n2022 Universal Registration Document\nCorporate social responsibility\n" + ENGLISH)
        data = pdf.tobytes()
    verifier, url = verifier_for(data)
    with pytest.raises(VerificationError, match="Incomplete annual report"):
        await verifier.verify(url, Company(name="Hermes International", official_domains=["example.com"]),
                              ReportRequest(company_query="Hermes International", period_end_year=2022))


async def test_link_rows_keep_types_separate_and_rank_annual():
    url = "https://example.com/sustainability/reporting-centre/"
    html = b'<title>Tullow Oil</title><h2>Reports</h2><table><tr><td>2024 Sustainability Report</td><td><a href="s.pdf">Download</a></td></tr><tr><td>2024 Annual Reports &amp; Accounts</td><td><a href="a.pdf">Download</a></td></tr></table>'
    page = await OfficialInspector(StubFetcher({url: FetchedDocument(url, html, "text/html")})).inspect(url, Company(name="Tullow Oil", official_domains=["example.com"]))
    ranked = Agent._rank_links(page.pdf_links, ReportRequest(company_query="Tullow Oil", period_end_year=2024), page.link_contexts)
    assert ranked[0].endswith("a.pdf")
    context = page.link_contexts[ranked[0]]
    assert context["source_page"] == url and context["heading"] == "Reports"
    assert context["years"] == ["2024"] and context["anchor_text"] == "Download"
    assert "Sustainability" not in context["row_text"]


async def test_previously_verified_sustainability_cache_is_quarantined_and_search_continues():
    company = Company(name="Tullow Oil", official_domains=["example.com"])
    url = "https://example.com/old.pdf"
    report = Report(company_id=company.id, company_name=company.name, period="2024", period_end_year=2024,
                    language="en", pdf_url=url, sha256="a" * 64, evidence={"verification_version": "idf-pdf-v1"})
    catalogue = MemoryCatalogue([company], [report])
    verifier, _ = verifier_for(pdf_bytes(company="Tullow Oil", period="2024", heading="Sustainability Report"), url=url)
    search = Search([])
    result = await make_agent(catalog=catalogue, verifier=verifier, search=search).run("Tullow Oil 2024 annual report")
    assert result.report is None and search.calls > 0
    preserved = await catalogue.get_report(report.id)
    assert preserved.id == report.id and preserved.evidence["quarantined"]
    assert "Sustainability Report" in result.verification_outcomes[0]["reason"]


@pytest.mark.parametrize("version", ["idf-pdf-v1", "idf-pdf-v2", "idf-pdf-v3", "idf-pdf-v4", "idf-pdf-v5", "idf-pdf-v6", "idf-pdf-v7", "idf-pdf-v8"])
def test_old_pdf_id_cannot_bypass_new_checks(bundle, version):
    client, services, report, _ = bundle
    report.evidence = {"verification_version": version, "detected_document_type": "annual_report", "full_report": True}
    for suffix in ["", "?download=true", "?download=false"]:
        assert client.get(f"/api/reports/{report.id}/pdf{suffix}").status_code == 409


def test_clarification_text_resumes_original_period_language_and_owner(bundle):
    from src.api.tasks import TaskEntry
    from src.agent.state import Clarification
    import time
    client, services, report, app = bundle
    task = Task(query="Company FY 2021-2022 annual report in French", status="clarification",
                interpreted_request=ReportRequest(company_query="Company", period_start_year=2021, period_end_year=2022, language="fr"),
                clarification=Clarification(question="Which company?", choices=[]))
    from tests.test_api import USER_A
    app.state.tasks.entries[task.id] = TaskEntry(USER_A, task, time.monotonic())
    assert client.post(f"/api/tasks/{task.id}/clarify", json={"answer": "Hikma"}, headers={"x-fixture-user": USER_B}).status_code == 404
    response = client.post(f"/api/tasks/{task.id}/clarify", json={"answer": "Hikma"})
    assert response.status_code == 202
    assert response.json()["query"] == "Hikma FY 2021-2022 annual report in french"


async def test_duplicate_catalogue_rows_do_not_create_false_ambiguity():
    agent = make_agent()
    agent.catalog.extra_matches = [agent.catalog.company.model_copy(update={"id": "another"})]
    result = await agent.run("Acme 2022 annual report")
    assert result.status == "completed"
