"""Exact-first catalogue; vector similarity never relaxes metadata checks."""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

import httpx
from src.tools.diagnostics import timed, http_request

from src.agent.state import Company, Report, ReportRequest
from src.agent.parsing import normalize_company


def normalized(value: str) -> str:
    return normalize_company(value)


def exact_metadata(report: Report, company_id: str, request: ReportRequest) -> bool:
    if request.country and report.evidence.get('issuer_jurisdiction', {}).get('country') != request.country:
        return False
    if request.financial_scope != "prefer_consolidated" and report.evidence.get("financial_statement_scope") != request.financial_scope:
        return False
    if (report.company_id, report.report_type, report.language) != (
        company_id, request.report_type, request.language
    ):
        return False
    if request.period_end_year is not None and report.period_end_year != request.period_end_year:
        return False
    if request.period_start_year is not None:
        years = re.findall(r"\b(?:19|20|21)\d{2}\b", report.period)
        if report.evidence.get("period_start_year") != request.period_start_year and (
            not years or int(years[0]) != request.period_start_year
        ):
            return False
    return request.latest or request.period_end_year is not None


class CatalogueError(RuntimeError):
    """Persistence failed; details must not include credentials or private queries."""


_SERVICE_CREDENTIALS = object()


def valid_bearer_token(value: object) -> bool:
    """Only enforce bearer header syntax. Supabase verifies the actual identity."""
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", value) is not None


class SupabaseREST:
    def __init__(self, settings: Any, client: httpx.AsyncClient | None = None):
        self.settings = settings
        self.client = client or httpx.AsyncClient(timeout=15, follow_redirects=False, trust_env=False)
        self.owns_client = client is None

    async def close(self):
        if self.owns_client:
            await self.client.aclose()

    @timed('database_request')
    async def request(self, method: str, path: str, *, token: object = _SERVICE_CREDENTIALS,
                      params: dict | None = None, data: Any = None, prefer: str | None = None):
        # Only a deliberate omission selects server authority. A missing or invalid
        # user token must never promote personal operations to the service role.
        service = token is _SERVICE_CREDENTIALS
        if not service and not valid_bearer_token(token):
            raise CatalogueError("A valid user session is required.")
        key = self.settings.supabase_secret_key if service else self.settings.supabase_publishable_key
        if hasattr(key, "get_secret_value"):
            key = key.get_secret_value()
        headers = {"apikey": key, "Accept": "application/json"}
        if not service:
            headers["Authorization"] = f"Bearer {token}"
        elif key.startswith("eyJ"):
            # Compatibility for legacy service_role JWTs. New secret keys are apikey-only.
            headers["Authorization"] = f"Bearer {key}"
        if prefer:
            headers["Prefer"] = prefer
        try:
            response = await http_request(lambda url, **kwargs: self.client.request(method, url, **kwargs),
                                                 f"{self.settings.supabase_url.rstrip('/')}/rest/v1/{path}",
                                                 headers=headers, params=params, json=data)
            response.raise_for_status()
            return response.json() if response.content else None
        except (httpx.HTTPError, ValueError):
            raise CatalogueError("The catalogue service is temporarily unavailable.") from None


class MemoryCatalogue:
    """Explicit fixture/local agent memory. Never used as a fake authenticated database."""
    def __init__(self, companies: list[Company] | None = None, reports: list[Report] | None = None):
        self.companies = {item.id: item for item in companies or []}
        self.reports = {item.id: item for item in reports or []}
        self._leases: set[str] = set()

    async def resolve_company(self, query: str) -> list[Company]:
        name = normalized(query)
        if not name:
            return []
        return [company for company in self.companies.values()
                if name in {normalized(company.name), *(normalized(alias) for alias in company.aliases)}]

    async def save_company(self, company: Company) -> Company:
        old = next((value for value in self.companies.values() if normalized(value.name) == normalized(company.name)), None)
        if old:
            company = company.model_copy(update={"id": old.id})
        self.companies[company.id] = company
        return company

    async def exact(self, company_id: str, request: ReportRequest) -> Report | None:
        matches = [report for report in self.reports.values() if exact_metadata(report, company_id, request)]
        return max(matches, key=lambda item: item.period_end_year, default=None)

    async def semantic(self, vector: list[float], company_id: str, request: ReportRequest) -> list[Report]:
        def score(report):
            embedded = report.embedding or []
            if len(embedded) != len(vector) or not embedded:
                return -1
            denominator = math.sqrt(sum(x*x for x in vector) * sum(x*x for x in embedded))
            return sum(x*y for x, y in zip(vector, embedded)) / denominator if denominator else -1
        matches = [report for report in self.reports.values()
                   if exact_metadata(report, company_id, request) and report.embedding]
        return sorted(matches, key=score, reverse=True)[:5]

    async def save_report(self, report: Report) -> Report:
        old = next((item for item in self.reports.values() if (
            item.company_id, item.report_type, item.period, item.language
        ) == (report.company_id, report.report_type, report.period, report.language)), None)
        if old:
            report = report.model_copy(update={"id": old.id})
        self.reports[report.id] = report
        return report

    async def get_report(self, report_id: str) -> Report | None:
        return self.reports.get(report_id)

    async def refresh_report(self, original: Report, refreshed: Report) -> Report:
        current = self.reports.get(original.id)
        if not current or (current.sha256, current.verified_at) != (original.sha256, original.verified_at):
            raise CatalogueError("The catalogue report changed during verification.")
        self.reports[original.id] = refreshed
        return refreshed

    async def suggest_companies(self, vector: list[float], request: ReportRequest) -> list[Company]:
        scored = {}
        for report in self.reports.values():
            embedded = report.embedding or []
            if len(embedded) != len(vector) or not embedded or report.language != request.language:
                continue
            if request.period_end_year is not None and report.period_end_year != request.period_end_year:
                continue
            denominator = math.sqrt(sum(x*x for x in vector) * sum(x*x for x in embedded))
            similarity = sum(x*y for x, y in zip(vector, embedded)) / denominator if denominator else -1
            if similarity >= 0.65:
                scored[report.company_id] = max(scored.get(report.company_id, -1), similarity)
        return [self.companies[key] for key in sorted(scored, key=scored.get, reverse=True)[:5] if key in self.companies]

    async def invalidate_report(self, report_id: str, *, expected: Report | None = None):
        current = self.reports.get(report_id)
        if current and (expected is None or (
                current.sha256 == expected.sha256 and current.verified_at == expected.verified_at)):
            self.reports[report_id] = current.model_copy(update={
                "verified_at": datetime(1970, 1, 1, tzinfo=timezone.utc)
            })

    async def quarantine_report(self, report: Report, reason: str):
        current = self.reports.get(report.id)
        if not current or (current.sha256, current.verified_at) != (report.sha256, report.verified_at):
            return
        report = report.model_copy(update={"evidence": {**report.evidence, "quarantined": True,
                    "quarantine_reason": reason}, "verified_at": datetime(1970, 1, 1, tzinfo=timezone.utc)})
        self.reports[report.id] = report

    @asynccontextmanager
    async def lease(self, key: str):
        acquired = key not in self._leases
        if acquired:
            self._leases.add(key)
        try:
            yield acquired
        finally:
            if acquired:
                self._leases.discard(key)

    async def close(self):
        pass


class PostgresCatalogue:
    def __init__(self, settings: Any, client: httpx.AsyncClient | None = None):
        self.rest = SupabaseREST(settings, client)
        self.settings = settings

    @staticmethod
    def report(row: dict) -> Report:
        row = dict(row)
        if isinstance(row.get("embedding"), str):
            row["embedding"] = json.loads(row["embedding"])
        return Report.model_validate(row)

    async def resolve_company(self, query: str) -> list[Company]:
        name = normalized(query)
        if not name:
            return []

        def matches(row):
            return name in {normalized(row["name"]), *(normalized(a) for a in row.get("aliases", []))}

        # The deployed SQL expression can discard letters, even an entire
        # non-Latin name. Treat RPC rows as candidates, never identity proof.
        candidates = await self.rest.request("POST", "rpc/idf_resolve_company", data={"search_name": name})
        rows = [row for row in candidates if matches(row)]
        if not rows:
            # Old SQL normalization drops accents. Fold existing names/aliases without rewriting IDs.
            offset = 0
            while True:
                batch = await self.rest.request("GET", "idf_companies", params={"order": "id", "limit": "500", "offset": str(offset)})
                rows.extend(row for row in batch if matches(row))
                if len(batch) < 500:
                    break
                offset += 500
        return [Company.model_validate({key: row[key] for key in Company.model_fields}) for row in rows]

    async def save_company(self, company: Company) -> Company:
        # The legacy upsert replaces issuer evidence on a normalized_name
        # conflict, including collisions caused by ASCII-only SQL normalization.
        # Insert atomically without overwriting any existing identity.
        name = normalized(company.name)
        if not name:
            raise CatalogueError("Issuer identity could not be established.")

        def confirmed(rows):
            if not isinstance(rows, list) or len(rows) != 1:
                raise CatalogueError("The catalogue issuer could not be confirmed.")
            saved = Company.model_validate({key: rows[0][key] for key in Company.model_fields})
            if saved.id != company.id or normalized(saved.name) != name:
                raise CatalogueError("The catalogue issuer identity conflicts with this discovery.")
            return saved

        data = company.model_dump(mode="json")
        rows = await self.rest.request("POST", "idf_companies", params={"on_conflict": "normalized_name"},
            prefer="resolution=ignore-duplicates,return=representation", data=data)
        if rows != []:
            return confirmed(rows)

        # Concurrent discovery may already have saved the same issuer. A
        # different issuer owning the SQL key must never inherit these domains.
        params = {"id": f"eq.{company.id}"}
        existing = confirmed(await self.rest.request("GET", "idf_companies", params=params))
        if existing.official_domains or not company.official_domains:
            if company.official_domains and set(existing.official_domains) != set(company.official_domains):
                raise CatalogueError("The catalogue issuer domains changed during discovery.")
            return existing

        # A filing can establish the issuer before its own website is known.
        # Enrich only that same, still domainless row under its existing ID.
        updates = {key: data[key] for key in ("aliases", "official_domains", "identity_evidence")}
        updates["aliases"] = list(dict.fromkeys([*existing.aliases, *company.aliases]))
        rows = await self.rest.request("PATCH", "idf_companies",
            params={**params, "official_domains": "eq.{}"}, prefer="return=representation", data=updates)
        return confirmed(rows)

    async def exact(self, company_id: str, request: ReportRequest) -> Report | None:
        params = {"company_id": f"eq.{company_id}", "report_type": f"eq.{request.report_type}",
                  "language": f"eq.{request.language}", "order": "period_end_year.desc", "limit": "20"}
        if request.period_end_year is not None:
            params["period_end_year"] = f"eq.{request.period_end_year}"
        rows = await self.rest.request("GET", "idf_reports", params=params)
        return next((report for row in rows if exact_metadata(report := self.report(row), company_id, request)), None)

    async def semantic(self, vector: list[float], company_id: str, request: ReportRequest) -> list[Report]:
        rows = await self.rest.request("POST", "rpc/idf_match_reports", data={
            "query_embedding": vector, "match_company_id": company_id, "match_report_type": request.report_type,
            "match_end_year": request.period_end_year, "match_language": request.language, "match_count": 5,
        })
        return [report for row in rows if exact_metadata(report := self.report(row), company_id, request)]

    async def save_report(self, report: Report) -> Report:
        data = report.model_dump(mode="json")
        data["embedding"] = report.embedding
        rows = await self.rest.request("POST", "rpc/idf_upsert_report", data={"report": data})
        return self.report(rows[0] if isinstance(rows, list) else rows)

    async def get_report(self, report_id: str) -> Report | None:
        rows = await self.rest.request("GET", "idf_reports", params={"id": f"eq.{report_id}", "limit": "1"})
        return self.report(rows[0]) if rows else None

    async def refresh_report(self, original: Report, refreshed: Report) -> Report:
        # A slow recheck must not undo a newer verification, quarantine or invalidation.
        rows = await self.rest.request("PATCH", "idf_reports", params={
            "id": f"eq.{original.id}", "sha256": f"eq.{original.sha256}",
            "verified_at": f"eq.{original.verified_at.isoformat()}"},
            data=refreshed.model_dump(mode="json", include={"pdf_url", "evidence", "sha256", "verified_at"}),
            prefer="return=representation")
        if not rows or len(rows) != 1:
            raise CatalogueError("The catalogue report changed during verification.")
        return self.report(rows[0])

    async def suggest_companies(self, vector: list[float], request: ReportRequest) -> list[Company]:
        rows = await self.rest.request("POST", "rpc/idf_suggest_companies", data={
            "query_embedding": vector, "match_end_year": request.period_end_year,
            "match_language": request.language, "match_count": 5,
        })
        return [Company.model_validate({key: row[key] for key in Company.model_fields}) for row in rows]

    async def invalidate_report(self, report_id: str, *, expected: Report | None = None):
        params = {"id": f"eq.{report_id}"}
        if expected is not None:
            params.update(sha256=f"eq.{expected.sha256}", verified_at=f"eq.{expected.verified_at.isoformat()}")
        await self.rest.request("PATCH", "idf_reports", params=params,
                                data={"verified_at": "1970-01-01T00:00:00+00:00"})

    async def quarantine_report(self, report: Report, reason: str):
        await self.rest.request("PATCH", "idf_reports", params={"id": f"eq.{report.id}",
            "sha256": f"eq.{report.sha256}", "verified_at": f"eq.{report.verified_at.isoformat()}"}, data={
            "evidence": {**report.evidence, "quarantined": True, "quarantine_reason": reason},
            "verified_at": "1970-01-01T00:00:00+00:00"})

    @asynccontextmanager
    async def lease(self, key: str):
        owner = str(uuid4())
        digest = hashlib.sha256(key.encode()).hexdigest()
        acquired = await self.rest.request("POST", "rpc/idf_acquire_search_lease", data={
            "lease_key": digest, "lease_owner": owner,
            "ttl_seconds": min(900, int(self.settings.max_elapsed_seconds) + 30),
        })
        try:
            yield bool(acquired)
        finally:
            if acquired:
                try:
                    await asyncio.shield(self.rest.request("POST", "rpc/idf_release_search_lease", data={
                        "lease_key": digest, "lease_owner": owner,
                    }))
                except CatalogueError:
                    # Expiry permits another worker to recover if the database goes away.
                    pass

    async def close(self):
        await self.rest.close()
