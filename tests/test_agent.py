"""Fixture tests of the controller. No test here proves live Exa discovery."""
import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
from types import SimpleNamespace

import pytest

from src.agent.controller import Agent
from src.agent.parsing import parse_request
from src.agent.state import Company, Report, ReportRequest, TaskStatus, utcnow


def settings(**overrides):
    values = dict(max_elapsed_seconds=5, max_tool_steps=12, max_provider_calls=5,
                  max_retries=1, groq_api_key="", report_freshness_hours=168,
                  latest_freshness_hours=6, enable_embeddings=False, unresolved_retry_seconds=0)
    values.update(overrides)
    return SimpleNamespace(**values)


class Catalogue:
    def __init__(self):
        self.company = Company(name="Acme", aliases=["Acme Inc"], official_domains=["acme.test"])
        self.reports = []
        self.extra_matches = []

    async def resolve_company(self, query):
        return [self.company] + self.extra_matches

    async def exact(self, company_id, request):
        return next((r for r in self.reports if r.company_id == company_id and
                     r.language == request.language and
                     (request.latest or r.period_end_year == request.period_end_year)), None)

    async def semantic(self, vector, company_id, request):
        return self.reports

    async def save_report(self, report):
        self.reports = [report]
        return report

    async def refresh_report(self, original, refreshed):
        assert original.id == refreshed.id
        return await self.save_report(refreshed)

    @asynccontextmanager
    async def lease(self, key):
        yield True


class Search:
    def __init__(self, urls=None, error=None):
        self.calls = 0
        self.urls = urls if urls is not None else ["https://acme.test/wrong.pdf", "https://acme.test/right.pdf"]
        self.error = error

    async def search(self, query):
        self.calls += 1
        await asyncio.sleep(0.01)
        if self.error:
            raise self.error
        return [SimpleNamespace(url=url, title="Acme Annual Report") for url in self.urls]


class Verifier:
    def __init__(self):
        self.urls = []

    async def verify(self, url, company, request, **kwargs):
        self.urls.append(url)
        if "wrong" in url or "broken" in url:
            raise ValueError("Wrong period fixture")
        return SimpleNamespace(url=url, period="FY 2021–2022", period_end_year=2022,
                               language="en", evidence={"company": "Acme", "period": "FY 2021–2022"},
                               sha256="a" * 64, content=b"fixture")


def make_agent(**overrides):
    catalog = overrides.pop("catalog", Catalogue())
    search = overrides.pop("search", Search())
    verifier = overrides.pop("verifier", Verifier())
    return Agent(overrides.pop("settings", settings()), catalog, search,
                 overrides.pop("inspector", None), verifier, **overrides)


@pytest.mark.parametrize("query", ["RR Kabel 2022 annual report", "Find the annual report for RR Kabel in 2022", "RR Kabel's FY 2021-22 annual report"])
def test_reference_interpretation_without_seed(query):
    req = parse_request(query).request
    assert req.company_query.casefold() == "rr kabel"
    assert req.period_end_year == 2022
    assert req.report_type == "annual_report"


@pytest.mark.parametrize("query", ["annual report 2022", "Acme annual report", "Acme 2022 and Other 2022", "Acme 2020-2023 annual report", "Acme quarterly 2022", "Acme latest 2022 annual report"])
def test_ambiguity_clarifies(query):
    assert parse_request(query).clarification is not None


def test_language_and_latest():
    req = parse_request("Acme latest annual report in French").request
    assert req.latest and req.language == "fr" and req.period_end_year is None


async def test_recovery_after_failed_candidate():
    agent = make_agent()
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED
    assert len(result.verification_outcomes) == 2
    assert result.verification_outcomes[0]["verified"] is False
    assert result.report.pdf_url.endswith("right.pdf")
    assert result.provider_usage["exa"] == 1


async def test_equivalent_wording_cache_avoids_exa():
    agent = make_agent()
    first = await agent.run("Acme 2022 annual report")
    second = await agent.run("Please find the annual report for Acme in 2022")
    assert first.status == second.status == TaskStatus.COMPLETED
    assert second.cache_hit
    assert second.report.id == first.report.id
    assert agent.search.calls == 1
    assert second.provider_usage["exa"] == 0


async def test_concurrent_duplicate_searches_coalesce():
    agent = make_agent()
    results = await asyncio.gather(*(agent.run("Acme 2022 annual report") for _ in range(8)))
    assert all(r.status == TaskStatus.COMPLETED for r in results)
    assert agent.search.calls == 1
    assert sum(r.cache_hit for r in results) == 7
    assert len({r.report.id for r in results}) == 1
    assert agent._locks == {}


async def test_step_limit_stops_before_fetch():
    agent = make_agent(settings=settings(max_tool_steps=1))
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.LIMIT_REACHED
    assert agent.verifier.urls == []


async def test_elapsed_limit():
    agent = make_agent(settings=settings(max_elapsed_seconds=0.001))
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.LIMIT_REACHED


async def test_no_permanent_negative_cache():
    class Outage(Exception):
        code = "provider_limit"
    search = Search(error=Outage())
    agent = make_agent(search=search)
    failure = await agent.run("Acme 2022 annual report")
    assert failure.status == TaskStatus.PROVIDER_LIMIT
    search.error = None
    success = await agent.run("Acme 2022 annual report")
    assert success.status == TaskStatus.COMPLETED
    assert search.calls == 2


async def test_ambiguous_company_has_choices_without_discovery():
    catalog = Catalogue()
    catalog.extra_matches = [Company(name="Acme Holdings")]
    agent = make_agent(catalog=catalog)
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.CLARIFICATION
    assert len(result.clarification.choices) == 2
    assert agent.search.calls == 0


async def test_wrong_metadata_not_returned_by_semantic_match():
    catalog = Catalogue()
    catalog.reports = [Report(company_id="another-company", company_name="Another", period="FY 2021–2022",
                              period_end_year=2022, language="en", pdf_url="https://other.test/a.pdf", sha256="b" * 64)]
    class Embedder:
        async def embed(self, text):
            return [1.0] * 384
    agent = make_agent(catalog=catalog, embedder=Embedder(), settings=settings(enable_embeddings=True))
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED
    assert result.report.company_id == catalog.company.id
    assert not result.cache_hit


async def test_stale_broken_catalogue_recovers_via_discovery():
    catalog = Catalogue()
    catalog.reports = [Report(company_id=catalog.company.id, company_name="Acme", period="FY 2021–2022",
                              period_end_year=2022, language="en", pdf_url="https://acme.test/broken.pdf",
                              verified_at=utcnow() - timedelta(days=30), sha256="b" * 64)]
    agent = make_agent(catalog=catalog)
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED and not result.cache_hit
    assert "https://acme.test/broken.pdf" in agent.verifier.urls
    assert agent.search.calls == 1


async def test_model_cannot_invent_tool_urls():
    class Model:
        async def choose_action(self, context, allowed_actions):
            return {"kind": "fetch", "argument": "http://127.0.0.1/secret"}
    agent = make_agent(groq=Model(), settings=settings(groq_api_key="fixture"))
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED
    assert not any("127.0.0.1" in url for url in agent.verifier.urls)


async def test_bad_model_interpretation_cannot_execute():
    class Model:
        async def interpret(self, query):
            return {"company_query": "Acme", "report_type": "execute_shell", "period_end_year": 2022}
    agent = make_agent(groq=Model(), settings=settings(groq_api_key="fixture"))
    result = await agent.run("Find the company that makes gadgets 2022 annual report")
    assert result.status == TaskStatus.CLARIFICATION
    assert agent.search.calls == 0


def test_exact_period_guard():
    company = Company(name="Acme")
    report = Report(company_id=company.id, company_name="Acme", period="2022", period_end_year=2022,
                    language="en", pdf_url="https://acme.test/report.pdf", sha256="a" * 64)
    req = ReportRequest(company_query="Acme", period_start_year=2021, period_end_year=2022)
    assert not Agent._matches(report, company, req)


@pytest.mark.parametrize("url,expected", [
    ("https://investors.acme.com/annual", True),
    ("https://acme.co.uk/investors", True),
    ("https://acme.attacker.com/annual", False),
    ("https://acme.com.attacker.org/annual", False),
    ("https://notacme.com/annual", False),
    ("http://acme.com/annual", False),
])
def test_company_name_in_subdomain_does_not_establish_identity(url, expected):
    assert Agent._plausible_domain(url, "Acme") == expected


async def test_transient_retry_counts_every_provider_attempt():
    class Outage(Exception):
        code = "source_unavailable"
    class TransientSearch(Search):
        async def search(self, query):
            self.calls += 1
            if self.calls == 1:
                raise Outage()
            return [SimpleNamespace(url="https://acme.test/right.pdf", title="Annual report")]
    agent = make_agent(search=TransientSearch())
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED
    assert result.provider_usage["exa"] == 2


async def test_fresh_discovery_establishes_identity_before_external_pdf():
    class EmptyCatalogue(Catalogue):
        def __init__(self):
            super().__init__()
            self.known = False
        async def resolve_company(self, query):
            return [self.company] if self.known else []
        async def save_company(self, company):
            self.known = True
            self.company = company
            return company
    class Inspector:
        async def inspect(self, url, company):
            return SimpleNamespace(url=url, title="Acme investor relations", text="Acme Incorporated",
                                   official=True, pdf_links=["https://cdn.example.org/right.pdf"], page_links=[])
    agent = make_agent(catalog=EmptyCatalogue(), search=Search(["https://www.acme.com/investors"]), inspector=Inspector())
    result = await agent.run("Acme 2022 annual report")
    assert result.status == TaskStatus.COMPLETED
    assert result.report.source_page == "https://www.acme.com/investors"
    assert result.report.pdf_url == "https://cdn.example.org/right.pdf"
    assert result.company.identity_evidence["source_page"].endswith("investors")
    assert result.completed_actions[0]["kind"] == "search"


async def test_unrelated_semantic_company_suggestions_do_not_block_live_discovery():
    from src.memory.catalogue import MemoryCatalogue
    company = Company(name="Acme", official_domains=["acme.com"])
    report = Report(company_id=company.id, company_name=company.name, period="FY 2021–2022", period_end_year=2022,
                    language="en", pdf_url="https://acme.com/report.pdf", sha256="a" * 64, embedding=[1.0] * 384)
    catalogue = MemoryCatalogue([company], [report])
    class Embedder:
        async def embed(self, text):
            return [1.0] * 384
    discovery = Search()
    agent = make_agent(catalog=catalogue, search=discovery, embedder=Embedder(), settings=settings(enable_embeddings=True))
    suggestion = await agent.run("Acme Industries 2022 annual report")
    assert suggestion.report is None
    assert suggestion.status != TaskStatus.CLARIFICATION
    assert discovery.calls > 0


async def test_company_clarification_preserves_fiscal_range_and_language():
    catalogue = Catalogue()
    catalogue.extra_matches = [Company(name="Acme Holdings")]
    result = await make_agent(catalog=catalogue).run("Acme FY 2021-2022 annual report in French")
    assert result.status == TaskStatus.CLARIFICATION
    request = parse_request(result.clarification.choices[0]).request
    assert request.period_start_year == 2021 and request.period_end_year == 2022 and request.language == "fr"
