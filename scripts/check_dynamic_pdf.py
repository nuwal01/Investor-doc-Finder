import asyncio
import json
from pathlib import Path

import pymupdf

from src.agent.controller import Agent
from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


async def main():
    listing = json.loads(Path(".local/accuracy-dynamic.json").read_text())
    request = ReportRequest(company_query="Krishana Phoschem Limited", period_end_year=2024)
    url = Agent._rank_links(listing["pdfs"], request, listing["contexts"])[0]
    fetcher = SafeFetcher(Settings())
    document = await fetcher.fetch(url)
    Path(".local/krishana-discovered.pdf").write_bytes(document.content)
    with pymupdf.open(stream=document.content, filetype="pdf") as pdf:
        Path(".local/krishana-discovered.txt").write_text("\n".join(p.get_text() for p in pdf), encoding="utf-8")
        print(json.dumps({"url": url, "page_count": len(pdf), "cover": pdf[0].get_text()}, ensure_ascii=True), flush=True)
    try:
        verified = await PdfVerifier(fetcher).verify(url, Company(name=request.company_query, official_domains=["krishnaphoschem.com"]), request, source_page=listing["url"])
        print(json.dumps(verified.evidence, ensure_ascii=True), flush=True)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
