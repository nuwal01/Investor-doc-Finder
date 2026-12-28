"""Optional real Chromium with mocked public HTTP; no live-provider acceptance claims."""
import os

import pytest

from src.config.settings import Settings
from src.tools.fetcher import FetchedDocument, validate_url
from src.tools.ocr import damaged_pages, improved_text
from src.tools.renderer import render_page


def test_sparse_image_cover_recovery_is_bounded_and_does_not_erase_wrong_type():
    class Page:
        def get_images(self):
            return [1]
    assert damaged_pages([Page()] * 20, [''] * 20, maximum=1) == [0]
    assert improved_text('', 'Acme Annual Report 2023')
    assert improved_text('', 'Acme Sustainability Report 2023')
    assert not improved_text('', 'Acme logo only')
    assert not improved_text('Existing readable title' * 20, 'Annual Report 2023')


def test_damaged_scan_recovery_is_bounded_and_includes_statement_boundary():
    class Page:
        def get_images(self):
            return [1]
    pages = [Page() for _ in range(20)]
    readable = "The company presents the assets and liabilities of the business. " * 20
    texts = [readable] * 20
    texts[4:15] = ["xzy 123 qrvl " * 50] * 11
    selected = damaged_pages(pages, texts, maximum=5)
    assert len(selected) == 5 and selected[:3] == [4, 15, 14]
    assert not improved_text(readable, "garbled zxy " * 30)
    assert improved_text(texts[4], readable)


@pytest.mark.skipif(os.environ.get("IDF_BROWSER_RUNTIME_TESTS") != "1", reason="Requires installed Node/Playwright Chromium")
async def test_dynamic_listing_uses_safe_fetcher_and_blocks_private_requests_and_writes():
    class Broker:
        settings = Settings(_env_file=None)
        calls = []

        async def fetch(self, url, max_bytes=None):
            self.calls.append(url)
            validate_url(url)
            if url.endswith("listing.html"):
                body = b'''<title>Acme Industries</title><script type="module" src="/app.js"></script>'''
                return FetchedDocument(url, body, "text/html")
            if url.endswith("app.js"):
                body = br'''fetch('https://127.0.0.1/private').catch(()=>{});
                  fetch('https://example.com/write', {method:'POST', body:'forbidden'}).catch(()=>{});
                  document.body.innerHTML += '<h2>2024</h2><span onclick="window.open(\'https://example.com/view?file=https://cdn.example.com/full.pdf\')">Annual Report 2024</span>';
                '''
                return FetchedDocument(url, body, "text/javascript")
            raise AssertionError("Unexpected browser request: " + url)

    fetcher = Broker()
    html, failures = await render_page("https://example.com/listing.html", fetcher)
    assert b'href="https://cdn.example.com/full.pdf"' in html
    assert "https://127.0.0.1/private" in fetcher.calls
    assert any(row["url"] == "https://127.0.0.1/private" for row in failures)
    assert not any("/write" in url or "cdn.example.com" in url for url in fetcher.calls)
