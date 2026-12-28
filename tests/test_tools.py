"""Synthetic PDFs and network responses prove verifier policy, not live discovery."""
import asyncio
import socket
import re

import httpx
import pymupdf
import pytest

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.errors import ProviderError, VerificationError
from src.tools.exa import ExaClient
from src.tools.fetcher import FetchedDocument, PublicResolver, SafeFetcher, public_ip, validate_url
from src.tools.inspector import OfficialInspector
from src.tools.verifier import PdfVerifier


ENGLISH = ("The company presents its annual financial statements to shareholders. "
           "Our board reviews the business performance and financial position during the year. "
           "Revenue increased as employees delivered reliable products to customers around the world. "
           "The independent auditors have reviewed the consolidated statements and the accompanying notes. ")
SPANISH = ("La empresa presenta sus estados financieros a los accionistas. Nuestro consejo revisa "
           "el rendimiento comercial y la situacion financiera durante el ejercicio. Los ingresos "
           "aumentaron y los empleados proporcionaron productos fiables a los clientes de todo el mundo. ")


def pdf_bytes(company="Acme Industries", period="2021-2022", body=ENGLISH, heading="Annual report"):
    years = re.findall(r"(?:19|20)\d{2}", period or heading + ' ' + body)
    year = int(years[-1]) if years else 2022
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), f"{company}\n{heading} {period}", fontsize=18)
        page.insert_textbox(pymupdf.Rect(50, 120, 550, 750), (body + "\n") * 6, fontsize=11)
        # Full synthetic annual report, including financial pages beyond the old 80-page cutoff.
        for _ in range(80):
            page = document.new_page()
            page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), body * 4, fontsize=11)
        for title in ["Consolidated balance sheet", "Consolidated income statement", "Consolidated cash flow statement",
                      "Notes to the financial statements", "Independent auditors report", "Corporate governance"]:
            page = document.new_page()
            numbers = "\n".join(f"Assets liabilities receivables revenue profit tax operating investing financing cash {i} {year} {year-1}" for i in range(15))
            content = title + "\n" + (f"We audited the consolidated financial statements of {company} for {year}. In our opinion they give a true and fair view.\n" if "auditors" in title else "") + numbers
            if title.startswith("Notes"):
                content += "\n" + ENGLISH
            page.insert_textbox(pymupdf.Rect(40, 40, 570, 800), content, fontsize=9)
        return document.tobytes()


@pytest.fixture
def company():
    return Company(name="Acme Industries", official_domains=["example.com"])


@pytest.fixture
def request_model():
    return ReportRequest(company_query="Acme Industries", period_end_year=2022)


class StubFetcher:
    def __init__(self, documents):
        self.settings = Settings(_env_file=None)
        self.documents = documents
        self.calls = []

    async def fetch(self, url, max_bytes=None):
        self.calls.append(url)
        return self.documents[url]

    async def close(self):
        pass


def verifier_for(content, mime="application/pdf", url="https://example.com/uploads/2024/report.pdf"):
    return PdfVerifier(StubFetcher({url: FetchedDocument(url, content, mime)})), url


@pytest.mark.parametrize("url", [
    "file:///etc/passwd", "ftp://example.com/report.pdf", "http://localhost/a", "http://127.0.0.1/a",
    "http://10.0.0.1/a", "http://169.254.169.254/latest/meta-data", "http://[::1]/a", "http://[fc00::1]/a",
    "http://[::ffff:127.0.0.1]/a", "https://example.com:8443/a", "http://user:password@example.com/a",
    "http://example.com\\@127.0.0.1/a", "http://example.com/\nsecret", "http://[fe80::1%25eth0]/a",
])
def test_blocks_unsafe_url(url):
    with pytest.raises(ProviderError):
        validate_url(url)


@pytest.mark.parametrize("value", ["0.0.0.0", "224.0.0.1", "100.64.0.1", "192.168.1.1", "::", "2002:7f00:1::"])
def test_blocks_nonpublic_and_transition_ips(value):
    assert not public_ip(value)


async def test_dns_rejects_mixed_public_and_private_answers(monkeypatch):
    async def resolve(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ["93.184.216.34", "127.0.0.1"]]
    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
    with pytest.raises(ProviderError, match="prohibited network"):
        await PublicResolver().resolve("example.com", 443)


async def test_resolver_pins_validated_numeric_addresses(monkeypatch):
    calls = 0

    async def resolve(*args, **kwargs):
        nonlocal calls
        calls += 1
        # A second DNS resolution would rebind to localhost.
        ip = "93.184.216.34" if calls == 1 else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
    addresses = await PublicResolver().resolve("example.com", 443)
    assert calls == 1
    assert addresses[0]["host"] == "93.184.216.34"
    assert addresses[0]["hostname"] == "example.com"
    assert addresses[0]["flags"] == socket.AI_NUMERICHOST


async def test_redirect_is_validated_before_next_connection(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))
    calls = []

    async def response(url, limit):
        calls.append(url)
        return 302, {"Location": "http://169.254.169.254/credentials"}, b""

    monkeypatch.setattr(fetcher, "_request", response)
    with pytest.raises(ProviderError):
        await fetcher.fetch("https://example.com/report.pdf")
    assert calls == ["https://example.com/report.pdf"]


async def test_redirect_loop_is_bounded(monkeypatch):
    fetcher = SafeFetcher(Settings(_env_file=None))

    async def response(url, limit):
        return 302, {"Location": url}, b""

    monkeypatch.setattr(fetcher, "_request", response)
    with pytest.raises(ProviderError, match="loop"):
        await fetcher.fetch("https://example.com/report.pdf")


async def test_pdf_content_period_ignores_upload_path(company, request_model):
    verifier, url = verifier_for(pdf_bytes())
    result = await verifier.verify(url, company, request_model)
    assert result.period == "FY 2021\u20132022"
    assert result.period_end_year == 2022
    assert result.language == "en"
    assert result.evidence["pdf_signature"]
    assert len(result.sha256) == 64


@pytest.mark.parametrize("content,mime,reason", [
    (b"<html>Acme Annual report 2022</html>", "application/pdf", "signature"),
    (b"%PDF-1.7\nnot a real PDF", "application/pdf", "parsed"),
    (pdf_bytes(company="Different Corporation"), "application/pdf", "company"),
    (pdf_bytes(period="2022-2023"), "application/pdf", "period"),
    (pdf_bytes(heading="Quarterly financial results"), "application/pdf", "annual report"),
    (pdf_bytes(body=SPANISH), "application/pdf", "language"),
], ids=["html", "malformed", "company", "period", "type", "language"])
async def test_rejects_unverified_documents(content, mime, reason, company, request_model):
    verifier, url = verifier_for(content, mime)
    with pytest.raises(VerificationError, match=reason):
        await verifier.verify(url, company, request_model)


async def test_mislabeled_pdf_requires_real_signature_and_full_parsed_content(company, request_model):
    verifier, url = verifier_for(pdf_bytes(), 'text/plain')
    result = await verifier.verify(url, company, request_model)
    assert result.evidence['mime_type'] == 'text/plain'
    assert result.evidence['full_report'] and result.evidence['pdf_signature']


async def test_docx_is_identified_from_bytes_even_when_mime_claims_pdf(company, request_model):
    import io
    import zipfile
    from src.tools.errors import NonPdfDocument
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        archive.writestr('word/document.xml', '<document>Annual report</document>')
    verifier, url = verifier_for(data.getvalue(), 'application/pdf')
    with pytest.raises(NonPdfDocument, match='Word'):
        await verifier.verify(url, company, request_model)


async def test_external_pdf_needs_real_official_page_link(company, request_model):
    page_url = "https://example.com/investors"
    pdf_url = "https://cdn.public-files.com/report.pdf"
    html = f'<html><title>Acme Industries Investors</title><a href="{pdf_url}">Annual report</a></html>'
    fetcher = StubFetcher({page_url: FetchedDocument(page_url, html.encode(), "text/html"),
                           pdf_url: FetchedDocument(pdf_url, pdf_bytes(), "application/pdf")})
    verifier = PdfVerifier(fetcher)
    with pytest.raises(VerificationError, match="link"):
        await verifier.verify(pdf_url, company, request_model, source_links=[pdf_url])
    result = await verifier.verify(pdf_url, company, request_model, source_page=page_url)
    assert result.evidence["official_provenance"]["linked_url"] == pdf_url
    assert result.evidence["official_provenance"]["source_page"] == page_url


async def test_forged_source_links_do_not_create_provenance(company, request_model):
    page_url = "https://example.com/investors"
    pdf_url = "https://cdn.public-files.com/report.pdf"
    fetcher = StubFetcher({page_url: FetchedDocument(page_url, b"<h1>Acme Industries Investors</h1>", "text/html")})
    with pytest.raises(VerificationError, match="does not link"):
        await PdfVerifier(fetcher).verify(pdf_url, company, request_model, source_page=page_url, source_links=[pdf_url])
    assert fetcher.calls == [page_url]


async def test_official_pdf_redirect_to_unverified_host_rejected(company, request_model):
    url = "https://example.com/report.pdf"
    fetcher = StubFetcher({url: FetchedDocument("https://cdn.public-files.com/report.pdf", pdf_bytes(), "application/pdf")})
    with pytest.raises(VerificationError, match="redirected"):
        await PdfVerifier(fetcher).verify(url, company, request_model)


async def test_official_page_requires_company_identity_and_domain(company):
    url = "https://example.com/investors"
    other = "https://example.com.attacker.com/investors"
    fetcher = StubFetcher({url: FetchedDocument(url, b"<h1>Different Company</h1>", "text/html"),
                           other: FetchedDocument(other, b"<h1>Acme Industries</h1>", "text/html")})
    assert not (await OfficialInspector(fetcher).inspect(url, company)).official
    assert not (await OfficialInspector(fetcher).inspect(other, company)).official


async def test_exa_translates_rate_limit_without_leaking_provider_body():
    transport = httpx.MockTransport(lambda request: httpx.Response(429, text="secret-provider-diagnostic"))
    client = ExaClient(Settings(_env_file=None, exa_api_key="fixture"), httpx.AsyncClient(transport=transport))
    with pytest.raises(ProviderError) as error:
        await client.search("Acme 2022 annual report")
    assert error.value.code == "provider_limit"
    assert "secret-provider" not in str(error.value)
    assert client.calls == 1
    await client.close()


async def test_fetch_stream_enforces_size_and_disables_environment(monkeypatch):
    seen = {}

    class Response:
        status = 200
        headers = {"Content-Type": "application/pdf"}
        content_length = None

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def iter_chunked(self, size):
            yield b"x" * 700
            yield b"x" * 700

        @property
        def content(self):
            return self

    class Session:
        def __init__(self, **kwargs):
            seen.update(kwargs)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            await seen["connector"].close()

        def get(self, url, **kwargs):
            assert kwargs["allow_redirects"] is False
            return Response()

    monkeypatch.setattr("src.tools.fetcher.aiohttp.ClientSession", Session)
    fetcher = SafeFetcher(Settings(_env_file=None))
    with pytest.raises(ProviderError, match="size limit"):
        await fetcher.fetch("https://example.com/report.pdf", max_bytes=1024)
    assert seen["trust_env"] is False
    assert seen["auto_decompress"] is False
