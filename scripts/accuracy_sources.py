"""Read-only live provider and official-page evidence for the accuracy investigation."""
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from scripts.investigate_accuracy import QUERIES
from src.agent.factory import build_agent
from src.agent.state import Company
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue


async def main():
    agent = build_agent(Settings(enable_embeddings=False), MemoryCatalogue())
    references = ["https://www.tullowoil.com/sustainability/reporting-centre/",
                  "https://finance.hermes.com/en/financial-publications/",
                  "https://www.hikma.com/investors/results-and-presentations/",
                  "https://www.krishnaphoschem.com/"]
    evidence = []
    for i, query in enumerate(QUERIES):
        hits = await agent.search.search(query + " official investor relations")
        result = await agent.run(query)
        row = {"query": query, "hits": [asdict(h) for h in hits], "task": result.model_dump(mode="json")}
        company = Company(name=query.split(" 20")[0], official_domains=[references[i].split('/')[2]])
        try:
            page = await agent.inspector.inspect(references[i], company)
            row["reference"] = asdict(page)
        except Exception as exc:
            row["reference_error"] = str(exc)
        evidence.append(row)
        Path(".local/accuracy-live-sources.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"query": query, "status": result.status, "hits": [{"url": h.url, "title": h.title} for h in hits], "actions": result.completed_actions}, ensure_ascii=True), flush=True)
    await agent.search.close()
    await agent.verifier.close()
    await agent.groq.close()


if __name__ == "__main__":
    asyncio.run(main())
