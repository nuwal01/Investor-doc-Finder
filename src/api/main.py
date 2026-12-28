"""FastAPI routes expose tasks and verified IDs, never arbitrary fetch URLs."""
import hashlib
import re
import time
import json
from contextlib import asynccontextmanager
from uuid import UUID
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from src.api.auth import AuthUser, current_user
from src.api.services import Services, build_services
from src.api.tasks import TaskManager
from src.memory.catalogue import CatalogueError
from src.tools.document_identity import delivery_verified
from src.agent.parsing import parse_request
from src.agent.controller import Agent
from src.agent.state import SearchFilters
from src.tools import diagnostics
from src.api.delivery import DeliveryMiddleware
from src.api.http_safety import ApiResponsePolicy, RequestBodyLimit
from src.api.readiness import Readiness, validate_production
from src.runtime.limits import Capacity


class SearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    bypass_report_cache: bool = False
    filters: SearchFilters = Field(default_factory=SearchFilters)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Enter a company and reporting year.")
        return value


class ClarificationInput(BaseModel):
    answer: str = Field(min_length=1, max_length=1000)
    filters: SearchFilters | None = None


class IssueInput(BaseModel):
    category: Literal['wrong_company', 'wrong_period', 'wrong_type', 'incomplete_financials',
                      'wrong_language_or_basis', 'broken_pdf']
    comment: str = Field(default='', max_length=2000)


def create_app(settings=None, services: Services | None = None) -> FastAPI:
    if settings is None:
        from src.config.settings import Settings
        settings = Settings()

    @asynccontextmanager
    async def lifespan(app):
        if getattr(settings, 'environment', 'development') == 'production':
            validate_production(settings)
        app.state.services = services or build_services(settings)
        app.state.tasks = TaskManager(app.state.services)
        app.state.deliveries = Capacity(getattr(settings, 'max_concurrent_deliveries', 2))
        app.state.readiness = Readiness(app.state.services, app.state.tasks)
        try:
            if getattr(settings, 'environment', 'development') == 'production':
                from src.runtime.preflight import RuntimeDiagnostics, check_runtime
                app.state.readiness.runtime_ready = False
                trace = RuntimeDiagnostics()
                try:
                    await check_runtime(settings, require_linux=True, diagnostics=trace)
                finally:
                    diagnostics.logger.info(json.dumps({"event": "runtime_preflight",
                        "last_stage": trace.current_stage, "stage_elapsed_ms": trace.elapsed_ms}))
                app.state.readiness.runtime_ready = True
            if app.state.services.revalidation:
                app.state.services.revalidation.start()
            yield
        finally:
            app.state.readiness.runtime_ready = False
            await app.state.tasks.close()
            if app.state.services.revalidation:
                await app.state.services.revalidation.close()
            await app.state.services.close()

    app = FastAPI(title="Investor Doc Finder", version="0.1.0", lifespan=lifespan)
    origins = getattr(settings, "cors_origins", ["http://localhost:5173", "http://127.0.0.1:5173"])
    if isinstance(origins, str):
        origins = [origin.strip() for origin in origins.split(",") if origin.strip()]
    app.add_middleware(RequestBodyLimit)

    @app.middleware('http')
    async def search_timing(request: Request, call_next):
        if request.url.path != '/api/search':
            return await call_next(request)
        request.state.search_started = time.perf_counter()
        request.state.search_events = []
        trace_token = diagnostics.bind(request.state.search_events, request.state.search_started)
        try:
            response = await call_next(request)
        finally:
            diagnostics.reset(trace_token)
        task = getattr(request.state, 'search_task', None)
        if task is not None:
            response.headers['X-IDF-Request-ID'] = task.id
            diagnostics.logger.info(json.dumps({'event': 'search_submission', 'request_id': task.id,
                'status': response.status_code,
                'elapsed_ms': round((time.perf_counter() - request.state.search_started) * 1000, 2)}))
        return response

    app.add_middleware(DeliveryMiddleware)
    # CORS must cover admission errors as well as successful route responses.
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])
    app.add_middleware(ApiResponsePolicy)

    @app.exception_handler(CatalogueError)
    async def catalogue_error(request, exc):
        return JSONResponse(status_code=503, content={"detail": "The catalogue service is temporarily unavailable."})

    @app.get("/api/health")
    async def health(request: Request):
        current = request.app.state.services
        config = current.settings
        return {"status": "ok", "mode": current.mode, "configured": {
            "exa": bool(config.exa_api_key), "groq": bool(config.groq_api_key),
            "supabase": bool(config.supabase_url and config.supabase_publishable_key and config.supabase_secret_key),
            "embeddings": bool(config.enable_embeddings),
        }}

    @app.get('/api/live')
    async def live():
        return {'status': 'alive'}

    @app.get('/api/ready')
    async def ready(request: Request):
        available = await request.app.state.readiness.check()
        return JSONResponse({'status': 'ready' if available else 'not_ready'},
                            status_code=200 if available else 503, headers={'Cache-Control': 'no-store'})

    @app.post("/api/search", status_code=202)
    async def search(body: SearchInput, request: Request, user: AuthUser = Depends(current_user)):
        current = request.app.state.services
        if current.mode == "unconfigured":
            raise HTTPException(503, "Configure Supabase before starting searches.")
        started = getattr(request.state, 'search_started', time.perf_counter())
        validated = time.perf_counter()
        task = await request.app.state.tasks.submit(user, body.query, bypass_report_cache=body.bypass_report_cache, filters=body.filters)
        task.diagnostics.append({'stage': 'request_validation_auth', 'offset_ms': 0,
                                 'elapsed_ms': round((validated - started) * 1000, 2)})
        task.diagnostics.extend(getattr(request.state, 'search_events', []))
        request.state.search_task = task
        return task

    @app.get("/api/tasks/{task_id}")
    async def task(task_id: UUID, request: Request, user: AuthUser = Depends(current_user)):
        return request.app.state.tasks.get(user.id, str(task_id))

    @app.post("/api/tasks/{task_id}/clarify", status_code=202)
    async def clarify(task_id: UUID, body: ClarificationInput, request: Request, user: AuthUser = Depends(current_user)):
        manager = request.app.state.tasks
        previous = manager.get(user.id, str(task_id))
        if previous.status != "clarification":
            raise HTTPException(409, "This search is not waiting for clarification.")
        answer = body.answer.strip()
        parsed = parse_request(answer)
        query = answer
        original = previous.interpreted_request
        if not parsed.request or (not parsed.request.latest and parsed.request.period_end_year is None):
            if original:
                if re.fullmatch(r"(?:19|20)\d{2}", answer):
                    original = original.model_copy(update={"period_end_year": int(answer), "latest": False})
                    query = Agent._choice(original.company_query, original)
                else:
                    query = Agent._choice(answer, original)
            else:
                query = previous.query + " " + answer
        return await manager.submit(user, query, bypass_report_cache=previous.bypass_report_cache,
                                    filters=body.filters if body.filters is not None else previous.filters)

    @app.get('/api/reports/{report_id}/issues')
    async def issues(report_id: UUID, request: Request, user: AuthUser = Depends(current_user)):
        current = request.app.state.services
        if not current.feedback:
            raise HTTPException(503, 'Report feedback is not configured.')
        return await current.feedback.own(user, str(report_id))

    @app.post('/api/reports/{report_id}/issues', status_code=201)
    async def submit_issue(report_id: UUID, body: IssueInput, request: Request, user: AuthUser = Depends(current_user)):
        current = request.app.state.services
        if not current.feedback:
            raise HTTPException(503, 'Report feedback is not configured.')
        if not await current.catalogue.get_report(str(report_id)):
            raise HTTPException(404, 'Report not found.')
        result = await current.feedback.submit(user, str(report_id), body.category, body.comment.strip())
        if current.revalidation:
            current.revalidation.wake.set()
        return result

    @app.get("/api/history")
    async def history(request: Request, user: AuthUser = Depends(current_user)):
        return await request.app.state.services.personal.history(user)

    @app.delete("/api/history/{history_id}", status_code=204)
    async def delete_history(history_id: UUID, request: Request, user: AuthUser = Depends(current_user)):
        await request.app.state.tasks.discard(user.id, str(history_id))
        await request.app.state.services.personal.delete_history(user, str(history_id))
        return Response(status_code=204)

    @app.get("/api/saved")
    async def saved(request: Request, user: AuthUser = Depends(current_user)):
        return await request.app.state.services.personal.saved(user)

    @app.put("/api/saved/{report_id}", status_code=204)
    async def save(report_id: UUID, request: Request, user: AuthUser = Depends(current_user)):
        current = request.app.state.services
        if await current.catalogue.get_report(str(report_id)) is None:
            raise HTTPException(404, "Report not found.")
        await current.personal.save(user, str(report_id))
        return Response(status_code=204)

    @app.delete("/api/saved/{report_id}", status_code=204)
    async def unsave(report_id: UUID, request: Request, user: AuthUser = Depends(current_user)):
        await request.app.state.services.personal.unsave(user, str(report_id))
        return Response(status_code=204)

    @app.get("/api/reports/{report_id}/pdf")
    async def pdf(report_id: UUID, request: Request, download: bool = False,
                  expected_sha256: str | None = Query(None, pattern=r"^[0-9a-f]{64}$"),
                  user: AuthUser = Depends(current_user)):
        current = request.app.state.services
        report = await current.catalogue.get_report(str(report_id))
        if report is None:
            raise HTTPException(404, "Report not found.")
        # A catalogue upsert can preserve an ID while replacing the verified PDF.
        # The browser pins the revision it displayed. The trusted catalogue remains
        # the sole authority for both the URL and the hash checked below.
        report = report.model_copy()
        if not delivery_verified(report.evidence, report.verified_at):
            raise HTTPException(409, "This report needs revalidation. Search again before opening or downloading it.")
        if expected_sha256 is not None and expected_sha256 != report.sha256:
            raise HTTPException(409, "The verified report has been updated. Search again to view the current copy.")
        changed = False
        try:
            fetched = await current.fetcher.fetch(report.pdf_url)
            data = fetched.content
            if not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != report.sha256:
                changed = True
                raise ValueError("The verified content has changed")
        except Exception:
            if changed:
                try:
                    await current.catalogue.invalidate_report(report.id, expected=report)
                except CatalogueError:
                    pass
            message = ('The PDF content has changed. Run the search again to verify a fresh copy.' if changed else
                       'The PDF source is unavailable right now. Please retry opening or downloading it later.')
            raise HTTPException(502, {"code": "download_failure", "message": message}) from None
        filename = re.sub(r"[^A-Za-z0-9._-]+", "-", f"{report.company_name}-{report.period}").strip("-.")[:120] or "annual-report"
        disposition = "attachment" if download else "inline"
        return Response(data, media_type="application/pdf", headers={
            "Content-Disposition": f'{disposition}; filename="{filename}.pdf"',
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        })

    return app


app = create_app()
