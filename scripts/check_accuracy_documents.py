"""Inspect actual provider-discovered PDF contents without using fixed answers."""
import asyncio
import json
from pathlib import Path

import pymupdf

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


async def main():
    rows = json.loads(Path(".local/accuracy-live-sources.json").read_text(encoding="utf-8"))
    fetcher = SafeFetcher(Settings())
    verifier = PdfVerifier(fetcher)
    for index, row in enumerate(rows):
        hits = [h for h in row["hits"] if h["url"].endswith(".pdf")][:2]
        for n, hit in enumerate(hits):
            name = row["query"].split(" 20")[0]
            try:
                fetched = await fetcher.fetch(hit["url"])
                Path(f".local/source-{index}-{n}.pdf").write_bytes(fetched.content)
                with pymupdf.open(stream=fetched.content, filetype="pdf") as pdf:
                    text = "\n".join(f"=== PAGE {i + 1} ===\n{p.get_text()}" for i, p in enumerate(pdf))
                    Path(f".local/source-{index}-{n}.txt").write_text(text, encoding="utf-8")
                    print(json.dumps({"index": index, "url": hit["url"], "pages": len(pdf), "cover": pdf[0].get_text()}, ensure_ascii=True), flush=True)
                request = ReportRequest(company_query=name, period_end_year=2024 if index in {0, 3} else 2022)
                evidence = verifier._verify_content(fetched.content, Company(name=name), request)
                print(json.dumps({"index": index, "verified": evidence}, ensure_ascii=True), flush=True)
            except Exception as exc:
                print(json.dumps({"index": index, "url": hit["url"], "error": str(exc)}, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
