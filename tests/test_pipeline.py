"""Fixture end-to-end discovery uses real HTML/PDF tools and empty shared memory."""
import httpx
from tests.test_tools import pdf_bytes

from src.agent.controller import Agent
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue
from src.tools.exa import ExaClient
from src.tools.fetcher import FetchedDocument
from src.tools.inspector import OfficialInspector
from src.tools.verifier import PdfVerifier


def annual_pdf(company="Acme Corporation", period="2021-2022"):
    return pdf_bytes(company=company, period=period)


class FixtureFetcher:
    def __init__(self, settings, documents):
        self.settings = settings
        self.documents = documents
        self.calls = []

    async def fetch(self, url, max_bytes=None):
        self.calls.append(url)
        data, mime = self.documents[url]
        return FetchedDocument(url, data, mime)


async def test_empty_catalogue_discovery_verifies_pdf_recovers_and_reuses_across_requests():
    settings = Settings(exa_api_key="fixture-only", enable_embeddings=False)
    source = "https://investors.acme.com/annual-reports"
    bad = "https://cdn.example.org/annual-report-wrong-2022.pdf"
    good = "https://cdn.example.org/annual-report-2022.pdf"
    html = f'<html><title>Acme investor relations</title><body>Acme Corporation annual financial reports<a href="{bad}">Annual Report 2022</a><a href="{good}">Annual Report 2022</a></body></html>'.encode()
    fetcher = FixtureFetcher(settings, {source: (html, "text/html"), bad: (annual_pdf("Other Corporation"), "application/pdf"),
                                        good: (annual_pdf(), "application/pdf")})
    async def transport(request):
        assert request.url == "https://api.exa.ai/search"
        assert request.headers["x-api-key"] == "fixture-only"
        return httpx.Response(200, json={"results": [{"url": source, "title": "Acme investor relations"}]})
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        discovery = ExaClient(settings, client)
        catalogue = MemoryCatalogue()
        agent = Agent(settings, catalogue, discovery, OfficialInspector(fetcher), PdfVerifier(fetcher))
        task = await agent.run("Acme 2022 annual report")
        assert task.status == "completed", task.model_dump()
        assert task.report.period == "FY 2021–2022"
        assert task.report.pdf_url == good
        assert task.report.source_page == source
        assert task.report.evidence["official_provenance"]["kind"] == "official_page_link"
        assert task.report.evidence["pdf_signature"]
        assert task.report.evidence["language"] == "en"
        assert task.company.official_domains == ["acme.com"]
        assert task.verification_outcomes[0]["verified"] is False
        assert task.verification_outcomes[1]["verified"] is True
        second = await agent.run("Please get the Acme Corporation FY 2021-2022 annual report")
        assert second.cache_hit and second.report.id == task.report.id
        assert discovery.calls == 1
        assert second.provider_usage["exa"] == 0
