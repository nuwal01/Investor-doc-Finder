"""Read-only baseline: live catalogue, provider responses and original agent outcomes."""
import asyncio
import json
from pathlib import Path

from src.config.settings import Settings
from src.memory.catalogue import PostgresCatalogue
from src.agent.factory import build_agent

QUERIES = ["Tullow Oil 2024 annual report", "Hermès International 2022 annual report",
           "Hikma 2022 annual report", "Krishana Phoschem Limited 2024 annual report"]


async def main():
    settings = Settings()
    catalogue = PostgresCatalogue(settings)
    companies = await catalogue.rest.request("GET", "idf_companies")
    reports = await catalogue.rest.request("GET", "idf_reports", params={"select": "id,company_id,company_name,period,pdf_url,source_page,evidence,verified_at,sha256"})
    Path(".local/accuracy-catalogue-before.json").write_text(json.dumps({"companies": companies, "reports": reports}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"companies": companies, "reports": reports}, ensure_ascii=True))
    # Never publish baseline results or modify live catalogue.
    async def no_save(value):
        return value
    catalogue.save_report = no_save
    catalogue.save_company = no_save
    agent = build_agent(settings, catalogue)
    for index, query in enumerate(QUERIES):
        result = await agent.run(query)
        Path(f".local/accuracy-before-{index}.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
        print(result.model_dump_json(), flush=True)
    await agent.search.close()
    await agent.verifier.close()
    await agent.groq.close()
    await catalogue.close()


if __name__ == "__main__":
    asyncio.run(main())
