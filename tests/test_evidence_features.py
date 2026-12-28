"""Feature regressions use synthetic documents and isolated stores, not live-provider proof."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pymupdf
import pytest

from src.agent.state import Company, ReportRequest, SearchFilters, Report
from src.agent.constraints import merge_constraints, report_matches_constraints
from src.tools.report_evidence import navigation_evidence
from src.tools.jurisdiction import extract_issuer_jurisdiction, query_jurisdiction
from src.tools.document_identity import current_verification
from src.api.revalidation import RevalidationWorker
from src.memory.feedback import fingerprint
from src.tools.errors import VerificationError, TransientSourceError
from tests.test_tools import pdf_bytes, verifier_for


def test_actual_statement_pages_include_cover_offsets_and_printed_labels():
    data = pdf_bytes(company="Acme Industries", period="2024")
    with pymupdf.open(stream=data, filetype="pdf") as original, pymupdf.open() as shifted:
        cover = shifted.new_page()
        cover.insert_text((40, 40), "Acme Industries submission letter Annual Report 2024")
        shifted.insert_pdf(original)
        shifted.set_page_labels([{"startpage": 0, "prefix": "F-", "style": "D", "firstpagenum": 1}])
        data = shifted.tobytes()
    verifier, _ = verifier_for(data)
    result = verifier._verify_content(data, Company(name="Acme Industries"),
                                     ReportRequest(company_query="Acme Industries", period_end_year=2024))
    assert result["evidence_schema_version"] == "idf-evidence-v1"
    assert len(result["navigation"]) == 5
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for key, destination in result["navigation"].items():
            assert destination["physical_page"] == result["financial_sections"][key]["page"]
            assert destination["physical_page"] > 2
            assert destination["printed_labels"][str(destination["physical_page"])] == pdf[destination["physical_page"]-1].get_label()
            assert destination["basis"] == result["financial_statement_scope"]
            assert len(pdf[destination["physical_page"]-1].get_text()) > 100


def test_navigation_invalid_unknown_and_mismatched_basis_are_unavailable():
    c = {"financial_statement_scope": "consolidated", "financial_sections": {
        "balance_sheet": {"page": 3, "pages": [3,4], "scope": "consolidated", "spread_side": "right"},
        "income_statement": {"page": 12}, "notes": {"page": 4, "scope": "standalone"},
        "cash_flows": {"page": 4, "pages": [3]}, "audit_opinion": {"page": True}}}
    result = navigation_evidence(c, 5, [])
    assert list(result["navigation"]) == ["balance_sheet"]
    section = result["navigation"]["balance_sheet"]
    assert section["physical_range"] == [3,4] and section["spread_side"] == "right"
    assert section["printed_labels"] == {}


def test_jurisdiction_requires_issuer_subject_and_no_subsidiary_inference():
    company = Company(name="Acme Industries")
    assert extract_issuer_jurisdiction(["Acme Industries is incorporated in India."], company)["country"] == "IN"
    assert extract_issuer_jurisdiction(["Acme Industries has a subsidiary incorporated in India."], company)["country"] is None
    assert extract_issuer_jurisdiction(["Revenue in India. Acme Industries trades on NSE."], company)["country"] is None
    query, codes = query_jurisdiction("Acme Industries 2024 annual report country: India")
    assert codes == ["IN"] and "country:" not in query


def test_filters_conflict_instead_of_silent_substitution():
    request = ReportRequest(company_query="Acme", period_end_year=2024, language="ja", financial_scope="consolidated")
    original, conflicts = merge_constraints("Acme 2024 Japanese consolidated annual report", request,
        SearchFilters(language="en", period_end_year=2023, financial_scope="standalone"))
    assert original == request and len(conflicts) == 3
    merged, conflicts = merge_constraints("Acme annual report", ReportRequest(company_query="Acme"),
                                         SearchFilters(period_end_year=2024, country="IN"))
    assert not conflicts and merged.period_end_year == 2024 and merged.country == "IN"


def make_report():
    return Report(company_id="issuer", company_name="Acme", period="2024", period_end_year=2024,
        language="en", pdf_url="https://acme.example/annual.pdf", sha256="a"*64,
        evidence={"verification_version":"idf-pdf-v9", "full_report":True,
            "detected_document_type":"annual_report", "complete_financial_statements":True,
            "financial_statement_scope":"consolidated", "issuer_jurisdiction":{"country":"IN"}})


def test_cached_constraints_do_not_relax_country_language_period_or_basis():
    report = make_report()
    request = ReportRequest(company_query="Acme", period_end_year=2024, country="IN")
    assert report_matches_constraints(report, request)
    for field, value in [("country","GB"), ("language","ja"), ("period_end_year",2023), ("financial_scope","standalone")]:
        wrong = request.model_copy(update={field:value})
        assert not report_matches_constraints(report, wrong)
        assert request.key("issuer") != wrong.key("issuer")


@pytest.mark.parametrize("failure,attempts,expected,changed", [
    (TransientSourceError(),1,"queued",False), (TransientSourceError(),3,"source_unavailable",False),
    (VerificationError("Official link unavailable"),1,"source_unavailable",False),
    ("content",1,"quarantined",True),
])
async def test_worker_only_quarantines_from_trusted_fetched_content(failure,attempts,expected,changed):
    report = make_report()
    job = {"id":"job", "report_id":report.id, "fingerprint":fingerprint(report), "attempts":attempts}
    if failure == "content":
        failure = VerificationError("Standalone sustainability report")
        failure.fetch_response = {"pdf_signature":True}
    store = SimpleNamespace(claim=AsyncMock(return_value=job),
        company=AsyncMock(return_value=Company(name="Acme")),
        replace_evidence=AsyncMock(return_value=True), finish=AsyncMock())
    catalogue = SimpleNamespace(get_report=AsyncMock(return_value=report))
    verifier = SimpleNamespace(verify=AsyncMock(side_effect=failure))
    worker = RevalidationWorker(store,catalogue,verifier)
    assert await worker.run_once()
    assert store.finish.call_args.args[2] == expected
    assert store.replace_evidence.called == changed
    assert current_verification(report.evidence)  # no complaint-side mutation


async def test_worker_revalidates_existing_id_and_never_uses_discovery():
    report = make_report()
    job = {"id":"job", "report_id":report.id, "fingerprint":fingerprint(report), "attempts":1}
    store = SimpleNamespace(claim=AsyncMock(return_value=job),
        company=AsyncMock(return_value=Company(name="Acme")),
        replace_evidence=AsyncMock(return_value=True), finish=AsyncMock())
    checked = SimpleNamespace(url=report.pdf_url, sha256=report.sha256, period=report.period, evidence=report.evidence)
    worker = RevalidationWorker(store, SimpleNamespace(get_report=AsyncMock(return_value=report)),
                                SimpleNamespace(verify=AsyncMock(return_value=checked)))
    await worker.run_once()
    assert store.finish.call_args.args[2] == "verified"
    assert store.replace_evidence.call_args.args[0].id == report.id

