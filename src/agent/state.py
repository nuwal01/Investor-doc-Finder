"""Validated request, execution, and public result contracts."""
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4
import time

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Company(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = Field(min_length=2, max_length=200)
    aliases: list[str] = Field(default_factory=list)
    official_domains: list[str] = Field(default_factory=list)
    identity_evidence: dict[str, Any] = Field(default_factory=dict)


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_query: str = Field(min_length=2, max_length=160)
    report_type: Literal["annual_report"] = "annual_report"
    period_start_year: int | None = Field(default=None, ge=1900, le=2100,
                                         description="Only for an explicitly requested consecutive fiscal range. Null for a lone year or latest.")
    period_end_year: int | None = Field(default=None, ge=1900, le=2100,
                                       description="The requested reporting year, or the end of an explicit fiscal range. Null for latest.")
    language: str = Field(default="en", pattern=r"^[a-z]{2}$")
    latest: bool = Field(default=False, description="True only when latest/newest is requested without a specific reporting year.")
    financial_scope: Literal["prefer_consolidated", "consolidated", "standalone"] = "prefer_consolidated"
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$",
                              description="Verified issuer country of incorporation or domicile; never exchange location.")

    @model_validator(mode="after")
    def valid_period(self):
        if self.latest and self.period_end_year is not None:
            raise ValueError("Latest and an explicit reporting year are mutually exclusive")
        if self.period_start_year is not None and (
            self.period_end_year is None or self.period_end_year != self.period_start_year + 1
        ):
            raise ValueError("A fiscal year range must contain consecutive years")
        return self

    def key(self, company_id: str) -> str:
        return f"{company_id}:{self.report_type}:{self.period_start_year or ''}:{self.period_end_year or 'latest'}:{self.language}:{self.financial_scope}:{self.country or ''}"


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    language: str | None = Field(default=None, pattern=r"^[a-z]{2}$")
    period_start_year: int | None = Field(default=None, ge=1900, le=2100)
    period_end_year: int | None = Field(default=None, ge=1900, le=2100)
    financial_scope: Literal["prefer_consolidated", "consolidated", "standalone"] | None = None

    @model_validator(mode="after")
    def valid_range(self):
        if self.period_start_year is not None and self.period_end_year != self.period_start_year + 1:
            raise ValueError("Use a reporting year or a consecutive financial-year range.")
        return self


class Report(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    company_id: str
    company_name: str
    report_type: Literal["annual_report"] = "annual_report"
    period: str
    period_end_year: int
    language: str
    pdf_url: str
    source_page: str | None = None
    verified_at: datetime = Field(default_factory=utcnow)
    evidence: dict[str, Any] = Field(default_factory=dict)
    sha256: str
    embedding: list[float] | None = Field(default=None, exclude=True)


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    CLARIFICATION = "clarification"
    NOT_FOUND = "not_found"
    COULD_NOT_VERIFY = "could_not_verify"
    SOURCE_UNAVAILABLE = "source_unavailable"
    PROVIDER_LIMIT = "provider_limit"
    LIMIT_REACHED = "limit_reached"
    CONFIGURATION_ERROR = "configuration_error"
    FAILED = "failed"


class Clarification(BaseModel):
    question: str
    choices: list[str] = Field(default_factory=list)


class Progress(BaseModel):
    message: str
    at: datetime = Field(default_factory=utcnow)


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["search", "inspect", "fetch"]
    argument: str = Field(min_length=1, max_length=2048)
    source_page: str | None = None
    source_links: list[str] = Field(default_factory=list)

    def key(self) -> str:
        # A second provenance path may make an otherwise rejected candidate verifiable.
        return f"{self.kind}:{self.argument}:{self.source_page or ''}"


class Task(BaseModel):
    _started: float = PrivateAttr(default_factory=time.perf_counter)
    _verified_fallback: Report | None = PrivateAttr(default=None)
    id: str = Field(default_factory=lambda: str(uuid4()))
    status: TaskStatus = TaskStatus.PENDING
    query: str = ""
    interpreted_request: ReportRequest | None = None
    filters: SearchFilters = Field(default_factory=SearchFilters)
    applied_constraints: dict[str, Any] = Field(default_factory=dict)
    constraint_conflicts: list[str] = Field(default_factory=list)
    company: Company | None = None
    progress: list[Progress] = Field(default_factory=list)
    candidates: list[dict[str, Any]] = Field(default_factory=list)
    completed_actions: list[dict[str, Any]] = Field(default_factory=list)
    verification_outcomes: list[dict[str, Any]] = Field(default_factory=list)
    official_report_pages: list[dict[str, str]] = Field(default_factory=list)
    non_pdf_downloads: list[dict[str, str]] = Field(default_factory=list)
    provider_usage: dict[str, int] = Field(default_factory=lambda: {"exa": 0, "groq": 0, "embedding": 0})
    report: Report | None = None
    clarification: Clarification | None = None
    message: str = ""
    cache_hit: bool = False
    recent_outcome_hit: bool = False
    retry_after_seconds: int | None = None
    bypass_report_cache: bool = False
    created_at: datetime = Field(default_factory=utcnow)
    finished_at: datetime | None = None
    elapsed_ms: float | None = None
    diagnostics: list[dict[str, Any]] = Field(default_factory=list)
    stage_summary: dict[str, Any] = Field(default_factory=dict)
    diagnostics_complete: bool = False

    def note(self, message: str) -> None:
        self.progress.append(Progress(message=message))

    def finish(self, status: TaskStatus | str, message: str) -> "Task":
        self.status = TaskStatus(status)
        self.message = message
        self.finished_at = utcnow()
        self.elapsed_ms = round((time.perf_counter() - self._started) * 1000, 2)
        self.note(message)
        return self

