import asyncio
import json
from pathlib import Path

from src.agent.state import Company
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.inspector import OfficialInspector
from src.tools.renderer import render_page


async def main():
    # Follow the financial listing found in the official homepage; no answer URL is supplied.
    baseline = json.loads(Path(".local/accuracy-live-sources.json").read_text(encoding="utf-8"))[3]
    url = next(u for u in baseline["reference"]["page_links"] if "financial" in u)
    company = Company(name="Krishana Phoschem Limited", official_domains=["krishnaphoschem.com"])
    html, _ = await render_page(url, SafeFetcher(Settings()))
    Path(".local/accuracy-rendered.html").write_bytes(html)
    page = await OfficialInspector(SafeFetcher(Settings())).inspect(url, company)
    result = {"url": page.url, "official": page.official, "pdfs": page.pdf_links,
              "contexts": {u: page.link_contexts[u] for u in page.pdf_links}, "failures": page.resource_failures}
    Path(".local/accuracy-dynamic.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
