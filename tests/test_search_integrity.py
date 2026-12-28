"""Fixture regressions for interpretation, bounded publication and cached evidence."""
import asyncio
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from src.agent.parsing import parse_request
from src.agent.state import Company, Report, SearchFilters, Task, TaskStatus, utcnow
from src.memory.catalogue import CatalogueError, MemoryCatalogue, PostgresCatalogue
from src.tools.document_identity import VERIFICATION_VERSION, current_verification, document_identity
from src.tools.errors import VerificationError
from tests.test_agent import Catalogue, Search, make_agent, settings
from tests.test_memory import settings as database_settings
from tests.test_reliability import full_pages


@pytest.mark.parametrize("period,start", [("FY2022", None), ("fy2021–22", 2021), ("FY2021/2022", 2021)])
def test_compact_fiscal_year_does_not_become_part_of_issuer(period, start):
    request = parse_request(f"RR Kabel {period} annual report").request
    assert request.company_query == "RR Kabel"
    assert (request.period_start_year, request.period_end_year) == (start, 2022)


@pytest.mark.parametrize("title", [
    "annual financial report", "annual financial statements", "integrated annual report",
    "annual report and accounts", "annual report & accounts",
])
def test_supported_annual_title_does_not_change_company(title):
    query = f"Find the {title} for RR Kabel FY2021-22"
    request = parse_request(query).request
    assert request.company_query == "RR Kabel"
    assert request.period_end_year == 2022


@pytest.mark.parametrize("query", [
    "Acme consolidated and standalone 2022 annual report",
    "Acme 2022 annual report in English or French",
    "Acme FY 2021–22 and 2024 annual reports",
    "Acme FY2021-22 or FY2022-23 annual reports",
    "Acme interim report 2022",
    "Acme ESG report 2022",
])
async def test_conflicting_or_unsupported_request_cannot_start_discovery(query):
    agent = make_agent()
    task = await agent.run(query)
    assert task.status == TaskStatus.CLARIFICATION
    assert not agent.search.calls and not task.report


async def test_year_filter_and_latest_clarification_preserve_request_constraints():
    query = "Acme standalone annual report in French country: India"
    agent = make_agent(search=Search([]))
    missing = await agent.run(query)
    assert missing.status == TaskStatus.CLARIFICATION
    latest = await agent.run(missing.clarification.choices[0])
    filtered = await agent.run(query, Task(filters=SearchFilters(period_end_year=2022)))
    assert latest.interpreted_request.latest
    assert filtered.interpreted_request.period_end_year == 2022
    for result in (latest, filtered):
        request = result.interpreted_request
        assert (request.company_query, request.financial_scope, request.language, request.country) == (
            "Acme", "standalone", "fr", "IN")
    conflict = await agent.run(query, Task(filters=SearchFilters(period_end_year=2022, financial_scope="consolidated")))
    assert conflict.status == TaskStatus.CLARIFICATION and conflict.constraint_conflicts


async def test_model_can_resolve_name_without_overwriting_explicit_constraints():
    model = SimpleNamespace(interpret=AsyncMock(return_value={
        "company_query": "Acme", "period_end_year": 2024, "financial_scope": "consolidated", "language": "en",
    }))
    agent = make_agent(search=Search([]), groq=model, settings=settings(groq_api_key="fixture"))
    task = await agent.run("Find the company called Acme FY2021-22 standalone annual report in French")
    request = task.interpreted_request
    assert task.provider_usage["groq"] == 1
    assert (request.company_query, request.period_start_year, request.period_end_year,
            request.financial_scope, request.language) == ("Acme", 2021, 2022, "standalone", "fr")


def verification(**extra):
    return {"verification_version": VERIFICATION_VERSION, "detected_document_type": "annual_report",
            "full_report": True, "complete_financial_statements": True, "financial_statement_scope": "consolidated",
            **extra}


@pytest.mark.parametrize("evidence", [None, [], verification(financial_statement_scope={}),
                                      verification(detected_document_type=[]), verification(detected_document_title=[])])
def test_malformed_stored_identity_fails_closed_without_crashing_library(evidence):
    assert not current_verification(evidence)


@pytest.mark.parametrize("heading", [
    "Annual Report 2022 - Sustainability Report",
    "Annual Report Extract 2022",
    "Annual Report 2021–22 (ESG Report)",
    "Annual Report 2022: Interim Results",
])
def test_wrong_cover_subtitle_disqualifies_new_and_stored_report(heading):
    pages = full_pages()
    pages[0] = "Acme Industries\n" + heading
    with pytest.raises(VerificationError, match="Wrong document type|Report extract"):
        document_identity(pages, expected_year=2022)
    assert not current_verification(verification(detected_document_title=pages[0]))


def test_separate_narrative_mention_does_not_disqualify_annual_report():
    pages = full_pages()
    pages[0] = "Acme Industries\nAnnual Report 2022\nVisit our website to read the separate Sustainability Report."
    assert document_identity(pages, expected_year=2022)["full_report"]
    assert current_verification(verification(detected_document_title=pages[0]))


def cached_report(catalogue, **overrides):
    return Report(company_id=catalogue.company.id, company_name="Acme", period="FY 2021–2022",
                  period_end_year=2022, language="en", pdf_url="https://acme.test/cached.pdf",
                  sha256="a" * 64, **overrides)


@pytest.mark.parametrize("start", [None, 2020])
async def test_display_label_cannot_override_missing_or_conflicting_fiscal_evidence(start):
    catalogue = Catalogue()
    catalogue.reports = [cached_report(catalogue, evidence=verification(period_start_year=start))]
    task = await make_agent(catalog=catalogue, search=Search([])).run("Acme FY 2021-22 annual report")
    assert not task.cache_hit and task.report is None


async def test_future_dated_current_record_requires_reverification():
    catalogue = Catalogue()
    catalogue.reports = [cached_report(catalogue, evidence=verification(), verified_at=utcnow() + timedelta(days=3))]
    agent = make_agent(catalog=catalogue, search=Search([]))
    task = await agent.run("Acme 2022 annual report")
    assert task.report and agent.verifier.urls == ["https://acme.test/cached.pdf"]


async def test_latest_cache_cannot_cross_scope_or_country_and_prefers_consolidated_on_ties():
    class ScopedVerifier:
        async def verify(self, url, company, request, **kwargs):
            scope = "standalone" if "standalone" in url else "consolidated"
            return SimpleNamespace(url=url, period="2022", period_end_year=2022, language="en", sha256="b" * 64,
                evidence=verification(financial_statement_scope=scope, issuer_jurisdiction={"country": "IN"}))

    agent = make_agent(search=Search(["https://acme.test/standalone.pdf", "https://acme.test/group.pdf"]),
                       verifier=ScopedVerifier())
    query = "Acme latest annual report"
    first = await agent.run(query)
    assert first.report.evidence["financial_statement_scope"] == "consolidated"
    assert (await agent.run(query)).cache_hit
    for suffix in (" consolidated", " consolidated country: India"):
        task = await agent.run(query + suffix)
        assert not task.cache_hit and task.provider_usage["exa"] > 0
        assert (await agent.run(query + suffix)).cache_hit
    task.report.evidence["latest_checked_at"] = (utcnow() + timedelta(days=1)).isoformat()
    assert not (await agent.run(query + suffix)).cache_hit


async def test_expired_deadline_does_not_start_unbounded_fallback_publication():
    class SlowAlternate(Search):
        async def search(self, query):
            if self.calls:
                await asyncio.Event().wait()
            self.calls += 1
            return [SimpleNamespace(url="https://acme.test/annual.pdf", title="Annual report")]

    verified = SimpleNamespace(url="https://acme.test/annual.pdf", period="2022", period_end_year=2022,
                               language="en", sha256="a" * 64, evidence=verification(financial_statement_scope="standalone"))
    agent = make_agent(search=SlowAlternate(), verifier=SimpleNamespace(verify=AsyncMock(return_value=verified)),
                       settings=settings(max_elapsed_seconds=0.2))
    agent.catalog.save_report = AsyncMock(return_value=verified)
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.LIMIT_REACHED and not result.report
    agent.catalog.save_report.assert_not_awaited()


async def test_failed_catalogue_publication_stops_provider_work_and_is_retryable():
    agent = make_agent(search=Search(["https://acme.test/right.pdf"]), settings=settings(unresolved_retry_seconds=120))
    agent.catalog.save_report = AsyncMock(side_effect=CatalogueError("private test exception"))
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.SOURCE_UNAVAILABLE and not result.report
    assert result.provider_usage["exa"] == 1 and "catalogue" in result.message
    assert "private test exception" not in result.model_dump_json()
    assert not agent._recent_outcomes


async def test_lossy_sql_name_match_is_rechecked_against_issuer_and_aliases():
    # SQL strips non-ASCII letters, so "Koç" can appear as a candidate for "Ko".
    wrong = Company(name="Koç Holding", official_domains=["wrong.test"]).model_dump()
    right = Company(name="Ko Holding", official_domains=["right.test"]).model_dump()
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[wrong] if request.method == "POST" else [wrong, right])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalogue = PostgresCatalogue(database_settings(), client)
        companies = await catalogue.resolve_company("Ko Holding")
        assert [company.id for company in companies] == [right["id"]]
        assert await catalogue.resolve_company("Limited") == []
    assert len(calls) == 2


@pytest.mark.parametrize("status", [200, 503])
async def test_company_insert_conflict_or_outage_cannot_overwrite_another_issuer(status):
    company = Company(name="日本企業株式会社", official_domains=["issuer.test"])
    calls = []

    def handler(request):
        calls.append(request)
        if request.method == "POST":
            return httpx.Response(status, json=[])
        return httpx.Response(200, json=[Company(name="別の企業株式会社", id=company.id).model_dump()])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(CatalogueError):
            await PostgresCatalogue(database_settings(), client).save_company(company)
    assert [call.method for call in calls] == (["POST", "GET"] if status == 200 else ["POST"])
    assert calls[0].url.path.endswith("/idf_companies") and calls[0].url.params["on_conflict"] == "normalized_name"
    assert "resolution=ignore-duplicates" in calls[0].headers["prefer"]
    assert json.loads(calls[0].content) == company.model_dump()
    if status == 200:
        assert calls[1].url.params["id"] == f"eq.{company.id}"


async def test_concurrent_discovery_can_reuse_same_issuer_without_replacing_confirmed_domain():
    company = Company(name="Example Holdings", official_domains=["issuer.test"])
    calls = []

    def handler(request):
        calls.append(request.method)
        if request.method == "POST" and calls.count("POST") > 1:
            return httpx.Response(201, json=[])
        return httpx.Response(200, json=[company.model_dump()])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalogue = PostgresCatalogue(database_settings(), client)
        results = await asyncio.gather(*(catalogue.save_company(company) for _ in range(2)))
        assert results == [company, company]
        with pytest.raises(CatalogueError):
            await catalogue.save_company(company.model_copy(update={"official_domains": ["another.test"]}))
    assert "PATCH" not in calls


@pytest.mark.parametrize("concurrent_change", [True, False])
async def test_filing_company_enrichment_requires_unchanged_empty_domain_row(concurrent_change):
    original = Company(name="Example Holdings")
    enriched = original.model_copy(update={"official_domains": ["issuer.test"]})
    calls = []

    def handler(request):
        calls.append(request)
        if request.method == "POST":
            return httpx.Response(201, json=[])
        if request.method == "GET":
            return httpx.Response(200, json=[original.model_dump()])
        return httpx.Response(200, json=[] if concurrent_change else [enriched.model_dump()])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalogue = PostgresCatalogue(database_settings(), client)
        if concurrent_change:
            with pytest.raises(CatalogueError):
                await catalogue.save_company(enriched)
        else:
            assert await catalogue.save_company(enriched) == enriched
    assert [call.method for call in calls] == ["POST", "GET", "PATCH"]
    patch = calls[-1]
    assert patch.url.params["id"] == f"eq.{original.id}"
    assert patch.url.params["official_domains"] == "eq.{}"
    assert set(json.loads(patch.content)) == {"aliases", "official_domains", "identity_evidence"}


async def test_stale_quarantine_does_not_replace_concurrent_reverification():
    source = Catalogue()
    old = cached_report(source, evidence=verification())
    newer = old.model_copy(update={"sha256": "b" * 64, "verified_at": utcnow() + timedelta(seconds=1)})
    catalogue = MemoryCatalogue([source.company], [newer])
    await catalogue.quarantine_report(old, "Earlier content failed.")
    assert await catalogue.get_report(old.id) == newer
    writes = []

    def handler(request):
        writes.append(request)
        return httpx.Response(204)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await PostgresCatalogue(database_settings(), client).quarantine_report(old, "Earlier content failed.")
    assert len(writes) == 1
    assert writes[0].url.params["sha256"] == f"eq.{old.sha256}"
    assert writes[0].url.params["verified_at"] == f"eq.{old.verified_at.isoformat()}"


async def test_stale_success_cannot_overwrite_newer_report_during_verification():
    source = Catalogue()
    old = cached_report(source, evidence=verification(), verified_at=utcnow() - timedelta(days=30))
    newer = old.model_copy(update={"sha256": "b" * 64, "verified_at": utcnow()})
    catalogue = MemoryCatalogue([source.company], [old])

    async def checked(*args, **kwargs):
        await catalogue.save_report(newer)
        return SimpleNamespace(url=old.pdf_url, period=old.period, period_end_year=2022, language="en",
                               sha256="c" * 64, evidence=verification())

    agent = make_agent(catalog=catalogue, search=Search([]), verifier=SimpleNamespace(verify=checked))
    result = await agent.run("Acme 2022 annual report")
    assert await catalogue.get_report(old.id) == newer
    assert not result.report and result.status == TaskStatus.SOURCE_UNAVAILABLE
    writes = []

    def handler(request):
        writes.append(request)
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(CatalogueError):
            await PostgresCatalogue(database_settings(), client).refresh_report(old, newer)
    assert len(writes) == 1 and writes[0].method == "PATCH"
    assert writes[0].url.params["sha256"] == f"eq.{old.sha256}"
    assert writes[0].url.params["verified_at"] == f"eq.{old.verified_at.isoformat()}"
