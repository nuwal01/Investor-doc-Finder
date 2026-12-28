import asyncio
import json
from pathlib import Path

from src.agent.state import Company
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.inspector import OfficialInspector


async def main():
    rows = json.loads(Path(".local/accuracy-live-sources.json").read_text(encoding="utf-8"))
    inspector = OfficialInspector(SafeFetcher(Settings()))
    for index in [1, 3]:
        row = rows[index]
        urls = [h["url"] for h in row["hits"] if not h["url"].endswith(".pdf") and
                ("hermes.com" in h["url"] or "krishnaphoschem.com" in h["url"])]
        urls.append(row["reference"]["url"])
        urls.extend(row["reference"].get("page_links", []))
        for n, url in enumerate(dict.fromkeys(urls)):
            try:
                company = Company(name=row["query"].split(" 20")[0], official_domains=[url.split('/')[2]])
                page = await inspector.inspect(url, company)
                document = await inspector.fetcher.fetch(url)
                Path(f".local/page-{index}-{n}.html").write_bytes(document.content)
                result = {"url": url, "official": page.official, "title": page.title, "pdfs": page.pdf_links,
                          "pages": page.page_links, "contexts": page.link_contexts}
                Path(f".local/page-{index}-{n}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                print(json.dumps({**result, "contexts": {u: c for u, c in page.link_contexts.items() if u in page.pdf_links}}, ensure_ascii=True), flush=True)
            except Exception as exc:
                print(json.dumps({"url": url, "error": str(exc)}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
