"""Bounded evidence backfill. Existing IDs and relationships are never replaced."""
import argparse
import asyncio
import json
from pathlib import Path

from src.config.settings import Settings
from src.memory.catalogue import PostgresCatalogue
from src.memory.feedback import FeedbackStore
from src.tools.document_identity import current_verification
from src.tools.report_evidence import EVIDENCE_SCHEMA_VERSION


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--enqueue", action="store_true")
    parser.add_argument("--limit", type=int, default=20, choices=range(1,21))
    args = parser.parse_args()
    catalogue = PostgresCatalogue(Settings())
    store = FeedbackStore(catalogue.rest)
    try:
        rows = await catalogue.rest.request("GET", "idf_reports", params={"order":"company_name", "limit":"1000"})
        eligible = [catalogue.report(row) for row in rows if current_verification(row["evidence"])
                    and row["evidence"].get("evidence_schema_version") != EVIDENCE_SCHEMA_VERSION][:args.limit]
        summary = {"operation":"enqueue" if args.enqueue else "dry-run", "limit":args.limit,
                   "provider_calls":{"exa":0,"groq":0,"embedding":0},
                   "reports":[{"id":r.id,"company":r.company_name,"period":r.period} for r in eligible]}
        if args.enqueue:
            for report in eligible:
                await store.enqueue(report)
        Path(".local/features-backfill.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps({"eligible_count":len(eligible),"operation":summary["operation"],"provider_calls":summary["provider_calls"]}))
    finally:
        await catalogue.close()


if __name__ == "__main__":
    asyncio.run(main())

