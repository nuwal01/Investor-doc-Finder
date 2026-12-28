"""Personal data always travels with the user's JWT, so PostgreSQL RLS is enforced."""
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.agent.state import Task
from src.memory.catalogue import CatalogueError, SupabaseREST
from src.tools.document_identity import delivery_verified

REPORT_COLUMNS = "id,company_id,company_name,report_type,period,period_end_year,language,pdf_url,source_page,verified_at,evidence,sha256"


def _with_verification(rows, *, saved=False):
    """Apply current policy to library responses without rewriting stored evidence."""
    if not isinstance(rows, list):
        raise CatalogueError("The personal library response is incomplete.")
    result = []
    for row in rows:
        if not isinstance(row, dict) or "report" not in row:
            raise CatalogueError("The personal library response is incomplete.")
        report = row["report"]
        if report is None and not saved:
            result.append(row)
            continue
        if not isinstance(report, dict) or not isinstance(report.get("evidence"), dict):
            raise CatalogueError("The personal library response is incomplete.")
        current = delivery_verified(report["evidence"], report.get("verified_at"))
        result.append({**row, "report": {**report, "verification_current": current}})
    return result


class PersonalStore:
    def __init__(self, rest: SupabaseREST):
        self.rest = rest

    async def begin(self, user: Any, task: Task):
        await self.rest.request("POST", "idf_history", token=user.token, data={
            "id": task.id, "user_id": user.id, "query": task.query, "status": str(task.status),
            "created_at": task.created_at.isoformat(),
        })

    async def finish(self, user: Any, task: Task):
        await self.rest.request("PATCH", "idf_history", token=user.token,
                                params={"id": f"eq.{task.id}", "user_id": f"eq.{user.id}"},
                                data={"status": str(task.status), "report_id": task.report.id if task.report else None})

    async def history(self, user: Any):
        rows = await self.rest.request("GET", "idf_history", token=user.token, params={
            "select": f"id,query,status,created_at,report:idf_reports({REPORT_COLUMNS})", "user_id": f"eq.{user.id}",
            "order": "created_at.desc", "limit": "100",
        })
        return _with_verification(rows)

    async def delete_history(self, user: Any, history_id: str):
        await self.rest.request("DELETE", "idf_history", token=user.token,
                                params={"id": f"eq.{history_id}", "user_id": f"eq.{user.id}"})

    async def saved(self, user: Any):
        rows = await self.rest.request("GET", "idf_saved", token=user.token, params={
            "select": f"id,created_at,report:idf_reports({REPORT_COLUMNS})", "user_id": f"eq.{user.id}",
            "order": "created_at.desc", "limit": "100",
        })
        return _with_verification(rows, saved=True)

    async def save(self, user: Any, report_id: str):
        await self.rest.request("POST", "idf_saved", token=user.token,
                                params={"on_conflict": "user_id,report_id"},
                                data={"user_id": user.id, "report_id": report_id},
                                prefer="resolution=ignore-duplicates")

    async def unsave(self, user: Any, report_id: str):
        await self.rest.request("DELETE", "idf_saved", token=user.token,
                                params={"report_id": f"eq.{report_id}", "user_id": f"eq.{user.id}"})


class FixturePersonalStore:
    """Only explicitly injected tests use this owner-filtered fixture, never production auth."""
    def __init__(self, catalogue):
        self.catalogue = catalogue
        self.histories: dict[tuple[str, str], dict] = {}
        self.saved_rows: dict[tuple[str, str], dict] = {}

    async def begin(self, user, task):
        self.histories[user.id, task.id] = {"id": task.id, "query": task.query, "status": str(task.status),
                                           "created_at": task.created_at.isoformat(), "report": None}

    async def finish(self, user, task):
        row = self.histories.get((user.id, task.id))
        if row is not None:
            row.update(status=str(task.status), report=task.report.model_dump(mode="json") if task.report else None)

    async def history(self, user):
        return await self._library(self.histories, user)

    async def _library(self, source, user, *, saved=False):
        # Model the live report relation returned by PostgREST, not a stale
        # snapshot of evidence from the day the report was saved.
        rows = []
        for (owner, _), row in reversed(source.items()):
            if owner != user.id:
                continue
            report = await self.catalogue.get_report(row["report"]["id"]) if row["report"] else None
            if saved and not report:
                continue
            rows.append({**row, "report": report.model_dump(mode="json") if report else None})
            if len(rows) == 100:
                break
        return _with_verification(rows, saved=saved)

    async def delete_history(self, user, history_id):
        self.histories.pop((user.id, history_id), None)

    async def saved(self, user):
        return await self._library(self.saved_rows, user, saved=True)

    async def save(self, user, report_id):
        report = await self.catalogue.get_report(report_id)
        self.saved_rows.setdefault((user.id, report_id), {"id": str(uuid4()), "report": report.model_dump(mode="json"),
                                                       "created_at": datetime.now(timezone.utc).isoformat()})

    async def unsave(self, user, report_id):
        self.saved_rows.pop((user.id, report_id), None)
