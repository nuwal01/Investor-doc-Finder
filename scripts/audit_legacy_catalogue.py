"""Revalidate/quarantine legacy report rows in place without changing saved/history links.

Defaults to a dry run. ``--apply`` updates only rows still at the captured old
verification version and timestamp, so concurrent fresh searches cannot be
silently overwritten. The JSON artifact contains public report metadata and
relationship counts/hashes, never user IDs, queries, or credentials.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.memory.catalogue import PostgresCatalogue
from src.tools.document_identity import VERIFICATION_VERSION
from src.tools.errors import ProviderError, VerificationError
from src.tools.fetcher import SafeFetcher
from src.tools.inspector import on_official_domain
from src.tools.verifier import PdfVerifier


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


async def all_rows(rest, table, select="*"):
    result = []
    while True:
        batch = await rest.request("GET", table, params={"select": select, "order": "id", "limit": "500", "offset": str(len(result))})
        result.extend(batch)
        if len(batch) < 500:
            return result


async def relationships(rest):
    return {table: {row["id"]: row["report_id"] for row in await all_rows(rest, table, "id,report_id")}
            for table in ("idf_saved", "idf_history")}


def relationship_proof(before, after):
    proof = {}
    for table, original in before.items():
        preserved = {key: after[table].get(key, "MISSING") for key in original}
        proof[table] = {"original_count": len(original), "after_count": len(after[table]),
                        "original_subset_before_sha256": digest(original),
                        "original_subset_after_sha256": digest(preserved),
                        "original_relationships_unchanged": original == preserved}
    assert all(value["original_relationships_unchanged"] for value in proof.values()), "Original saved/history references changed during audit"
    return proof


def public_report(row):
    return {key: row.get(key) for key in ("id", "company_id", "company_name", "period", "pdf_url", "source_page", "sha256")}


async def audit(args):
    settings = Settings()
    catalogue = PostgresCatalogue(settings)
    verifier = PdfVerifier(SafeFetcher(settings))
    started = datetime.now(timezone.utc).isoformat()
    artifact = {"started_at": started, "applied": args.apply, "legacy_version": args.legacy_version,
                "current_verification_version": VERIFICATION_VERSION, "reports": [], "original_snapshot_checks": []}
    try:
        before_relations = await relationships(catalogue.rest)
        company_rows = await all_rows(catalogue.rest, "idf_companies")
        companies = {row["id"]: Company.model_validate({key: row[key] for key in Company.model_fields}) for row in company_rows}
        all_reports = await all_rows(catalogue.rest, "idf_reports")
        current = {row["id"]: row for row in all_reports}
        legacy = [row for row in all_reports if (
            row.get("evidence", {}).get("verification_version") == args.legacy_version if args.legacy_version != "all"
            else row.get("evidence", {}).get("verification_version") != VERIFICATION_VERSION
                 and not row.get("evidence", {}).get("quarantined"))]
        original = json.loads(Path(args.snapshot).read_text(encoding="utf-8-sig")) if args.snapshot else {"reports": []}
        for row in original.get("companies", []):
            companies.setdefault(row["id"], Company.model_validate({key: row[key] for key in Company.model_fields}))
        cache = {}

        async def inspect(row):
            key = (row["company_id"], row["pdf_url"], row.get("period_end_year") or row["evidence"]["period_end_year"])
            if key in cache:
                return cache[key]
            request = ReportRequest(company_query=row["company_name"], period_end_year=key[2],
                                    period_start_year=row.get("evidence", {}).get("period_start_year"),
                                    language=row.get("language") or row.get("evidence", {}).get("language", "en"))
            company = companies[row["company_id"]]
            provenance_failure = None
            try:
                try:
                    verified = await verifier.verify(row["pdf_url"], company, request, source_page=row.get("source_page"))
                except (ProviderError, VerificationError) as first:
                    if not row.get("source_page") or not on_official_domain(row["pdf_url"], company.official_domains):
                        raise
                    # Listings can change. A fresh download from the previously
                    # established official domain remains valid verifier provenance.
                    provenance_failure = str(first)
                    verified = await verifier.verify(row["pdf_url"], company, request)
                result = {"outcome": "verified", "verified": verified, "listing_attempt_failure": provenance_failure}
            except (ProviderError, VerificationError) as exc:
                result = {"outcome": "rejected" if isinstance(exc, VerificationError) else "source_unavailable",
                          "reason": str(exc), "listing_attempt_failure": provenance_failure}
            cache[key] = result
            return result

        for row in legacy:
            print(f"Auditing legacy report {row['id']}", flush=True)
            result = await inspect(row)
            previous_version = row.get("evidence", {}).get("verification_version")
            summary = {**public_report(row), "previous_verification_version": previous_version,
                       "verification_outcome": result["outcome"], "listing_attempt_failure": result["listing_attempt_failure"]}
            if result["outcome"] == "verified":
                verified = result["verified"]
                patch = {"pdf_url": verified.url, "period": verified.period, "period_end_year": verified.period_end_year,
                         "language": verified.language, "evidence": verified.evidence, "sha256": verified.sha256,
                         "verified_at": datetime.now(timezone.utc).isoformat()}
                summary.update({"action": "revalidated", "new_period": verified.period, "evidence": verified.evidence,
                                "new_sha256": verified.sha256})
            else:
                reason = f"Legacy cache revalidation ({VERIFICATION_VERSION}): {result['reason']}"
                patch = {"verified_at": "1970-01-01T00:00:00+00:00", "evidence": {
                    **row.get("evidence", {}), "quarantined": True, "quarantine_reason": reason,
                    "quarantine_checked_at": datetime.now(timezone.utc).isoformat(),
                    "quarantine_verification_version": VERIFICATION_VERSION}}
                summary.update({"action": "quarantined", "reason": reason})
            if args.apply:
                changed = await catalogue.rest.request("PATCH", "idf_reports", params={
                    "id": f"eq.{row['id']}", "verified_at": f"eq.{row['verified_at']}",
                    "pdf_url": f"eq.{row['pdf_url']}", "evidence->>verification_version": f"eq.{previous_version}" if previous_version else "is.null"},
                    data=patch, prefer="return=representation")
                summary["applied"] = bool(changed)
                if not changed:
                    summary["action"] = "skipped_concurrent_change"
                else:
                    assert changed[0]["id"] == row["id"]
                    assert changed[0]["company_id"] == row["company_id"]
                    assert changed[0].get("embedding") == row.get("embedding"), "Embedding changed during patch"
                    summary["id_company_embedding_preserved"] = True
            artifact["reports"].append(summary)

        for row in original.get("reports", []):
            result = await inspect(row)
            summary = {**public_report(row), "outcome": result["outcome"],
                       "current_row_already_replaced": current.get(row["id"], {}).get("pdf_url") != row["pdf_url"],
                       "listing_attempt_failure": result["listing_attempt_failure"]}
            if result["outcome"] == "verified":
                summary["evidence"] = result["verified"].evidence
            else:
                summary["reason"] = result["reason"]
            artifact["original_snapshot_checks"].append(summary)
        artifact["relationship_preservation"] = relationship_proof(before_relations, await relationships(catalogue.rest))
        after_reports = {row["id"]: row for row in await all_rows(catalogue.rest, "idf_reports")}
        artifact["original_report_ids_preserved"] = set(current).issubset(after_reports)
        assert artifact["original_report_ids_preserved"], "An original report row disappeared during audit"
        affected = {row["id"] for row in legacy}
        unrelated_before = {key: value for key, value in current.items() if key not in affected}
        artifact["unrelated_rows"] = {"count_at_start": len(unrelated_before),
                                     "unchanged_count": sum(after_reports.get(key) == value for key, value in unrelated_before.items()),
                                     "audit_mutations": 0}
        artifact["counts"] = dict(Counter(row["action"] for row in artifact["reports"]))
        artifact["completed_at"] = datetime.now(timezone.utc).isoformat()
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(artifact, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"counts": artifact["counts"], "relationship_preservation": artifact["relationship_preservation"],
                          "original_report_ids_preserved": artifact["original_report_ids_preserved"], "output": str(target)}, indent=2))
    finally:
        await verifier.close()
        await catalogue.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--legacy-version", default="idf-pdf-v1")
    parser.add_argument("--snapshot", default=None)
    parser.add_argument("--output", default=".local/accuracy-cache-repair.json")
    asyncio.run(audit(parser.parse_args()))
