"""HTTP/privacy checks against explicit fixture dependencies, not real account login."""
import hashlib
import asyncio
import os
import time
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from src.agent.state import Company, Report, TaskStatus
from src.api.auth import AuthUser, current_user
from src.api.main import create_app
from src.api.services import Services
from src.memory.catalogue import MemoryCatalogue
from src.memory.personal import FixturePersonalStore


USER_A, USER_B = str(uuid4()), str(uuid4())
PDF = b"%PDF-1.7\nfixture bytes; API delivery test only\n%%EOF"


def test_saved_fixture_isolation_is_bidirectional(bundle):
    client, services, report, app = bundle
    for owner in (USER_A, USER_B):
        assert client.put(f"/api/saved/{report.id}", headers={"x-fixture-user": owner}).status_code == 204
    for owner, other in ((USER_A, USER_B), (USER_B, USER_A)):
        headers = {"x-fixture-user": owner}
        assert len(client.get("/api/saved", headers=headers).json()) == 1
        assert client.delete(f"/api/saved/{report.id}", headers={"x-fixture-user": other}).status_code == 204
        assert len(client.get("/api/saved", headers=headers).json()) == 1
        assert client.put(f"/api/saved/{report.id}", headers={"x-fixture-user": other}).status_code == 204


@pytest.mark.parametrize("auth_state", ["missing", "expired", "revoked", "anonymous"])
def test_auth_denial_blocks_private_reads_and_writes(bundle, auth_state):
    client, services, report, app = bundle
    app.dependency_overrides.clear()
    response = httpx.Response(200, json={"id": USER_A, "is_anonymous": True}) if auth_state == "anonymous" else httpx.Response(401)
    services.auth_client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: response))
    services.resources.append(services.auth_client)
    headers = {} if auth_state == "missing" else {"Authorization": f"Bearer fixture-{auth_state}"}
    for method, path, body in [
        ("GET", "/api/history", None), ("GET", "/api/saved", None),
        ("PUT", f"/api/saved/{report.id}", None), ("DELETE", f"/api/saved/{report.id}", None),
        ("POST", "/api/search", {"query": "Acme 2022"}),
        ("GET", f"/api/reports/{report.id}/pdf", None),
    ]:
        assert client.request(method, path, headers=headers, json=body).status_code == 401


def settings(**overrides):
    values = dict(supabase_url="https://fixture.supabase.co", supabase_publishable_key="sb_publishable_fixture",
                  supabase_secret_key="sb_secret_fixture", exa_api_key="", groq_api_key="", enable_embeddings=False,
                  max_elapsed_seconds=2, cors_origins=["http://localhost:5173"], max_tasks=5, max_concurrent_tasks=2,
                  task_ttl_seconds=60)
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeFetcher:
    data = PDF
    urls = []
    async def fetch(self, url):
        self.urls.append(url)
        return SimpleNamespace(content=self.data)


class FakeAgent:
    def __init__(self, report):
        self.report = report

    async def run(self, query, task):
        task.report = self.report
        task.finish(TaskStatus.COMPLETED, "Synthetic fixture result.")
        return task


@pytest.fixture
def bundle():
    company = Company(name='Acme / "unsafe"\r\n')
    report = Report(company_id=company.id, company_name=company.name, period="FY 2021–2022", period_end_year=2022,
                    language="en", pdf_url="https://acme.example/annual.pdf", sha256=hashlib.sha256(PDF).hexdigest(),
                    evidence={"verification_version": "idf-pdf-v9", "detected_document_type": "annual_report", "full_report": True, "complete_financial_statements": True, "financial_statement_scope": "consolidated"})
    catalogue = MemoryCatalogue([company], [report])
    auth_client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(401)))
    services = Services(settings(), catalogue, FixturePersonalStore(catalogue), FakeAgent(report), FakeFetcher(), auth_client,
                        mode="fixture", resources=[auth_client])
    app = create_app(services.settings, services)
    async def fixture_user(request: Request):
        return AuthUser(request.headers.get("x-fixture-user", USER_A), "explicit-fixture-token")
    app.dependency_overrides[current_user] = fixture_user
    with TestClient(app) as client:
        yield client, services, report, app


def wait_done(client, task_id, **kwargs):
    for _ in range(50):
        response = client.get(f"/api/tasks/{task_id}", **kwargs)
        if response.json().get("status") not in ("pending", "running"):
            return response
        time.sleep(0.01)
    pytest.fail("Fixture task did not finish")


def test_search_history_and_tasks_are_owner_only(bundle):
    client, services, report, app = bundle
    created = client.post("/api/search", json={"query": "Acme 2022 annual report"})
    assert created.status_code == 202
    task_id = created.json()["id"]
    assert wait_done(client, task_id).json()["report"]["id"] == report.id
    assert client.get("/api/history").json()[0]["query"] == "Acme 2022 annual report"
    other = {"x-fixture-user": USER_B}
    assert client.get(f"/api/tasks/{task_id}", headers=other).status_code == 404
    assert client.get("/api/history", headers=other).json() == []
    assert client.delete(f"/api/history/{task_id}", headers=other).status_code == 204
    assert len(client.get("/api/history").json()) == 1
    assert client.delete(f"/api/history/{task_id}").status_code == 204
    assert client.get("/api/history").json() == []
    assert client.get(f"/api/tasks/{task_id}").status_code == 404


def test_save_unsave_owner_isolation_and_missing_report(bundle):
    client, services, report, app = bundle
    assert client.put(f"/api/saved/{report.id}").status_code == 204
    assert client.put(f"/api/saved/{report.id}").status_code == 204
    assert len(client.get("/api/saved").json()) == 1
    other = {"x-fixture-user": USER_B}
    assert client.get("/api/saved", headers=other).json() == []
    client.delete(f"/api/saved/{report.id}", headers=other)
    assert len(client.get("/api/saved").json()) == 1
    assert client.delete(f"/api/saved/{report.id}").status_code == 204
    assert client.get("/api/saved").json() == []
    assert client.put(f"/api/saved/{uuid4()}").status_code == 404


def test_pdf_only_verified_id_hash_and_safe_filename(bundle):
    client, services, report, app = bundle
    response = client.get(f"/api/reports/{report.id}/pdf?download=true")
    assert response.status_code == 200
    assert response.content == PDF
    assert response.headers["content-disposition"].startswith('attachment; filename="Acme-unsafe-')
    assert "\r" not in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "private, no-store"
    assert client.get("/api/reports/https%3A%2F%2F127.0.0.1/pdf").status_code in (404, 422)
    services.fetcher.data = b"%PDF-1.7\nchanged"
    response = client.get(f"/api/reports/{report.id}/pdf")
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "download_failure"
    assert services.catalogue.reports[report.id].verified_at.year == 1970


def test_temporary_pdf_delivery_failure_preserves_verification_and_retry_bytes(bundle):
    from src.tools.errors import TransientSourceError
    client, services, report, _ = bundle
    original_fetch = services.fetcher.fetch
    original_verified_at = report.verified_at
    async def unavailable(url):
        raise TransientSourceError()
    services.fetcher.fetch = unavailable
    failed = client.get(f'/api/reports/{report.id}/pdf')
    assert failed.status_code == 502
    assert services.catalogue.reports[report.id].verified_at == original_verified_at
    services.fetcher.fetch = original_fetch
    for suffix in ['', '?download=false', '?download=true']:
        delivered = client.get(f'/api/reports/{report.id}/pdf{suffix}')
        assert delivered.status_code == 200
        assert hashlib.sha256(delivered.content).hexdigest() == report.sha256


def test_changed_pdf_stays_blocked_in_the_library_and_on_retry_until_reverified(bundle):
    client, services, report, _ = bundle
    url = f"/api/reports/{report.id}/pdf"
    assert client.put(f"/api/saved/{report.id}").status_code == 204
    assert client.get("/api/saved").json()[0]["report"]["verification_current"] is True
    services.fetcher.data = b"%PDF-1.7\nchanged"
    assert client.get(url).status_code == 502
    calls = len(services.fetcher.urls)
    services.fetcher.data = PDF
    for download in (False, True):
        response = client.get(url, params={"download": download, "expected_sha256": report.sha256})
        assert response.status_code == 409
        assert "revalidation" in response.json()["detail"]
    assert len(services.fetcher.urls) == calls
    assert client.get("/api/saved").json()[0]["report"]["verification_current"] is False
    services.catalogue.reports[report.id] = report
    assert client.get(url).content == PDF
    assert client.get("/api/saved").json()[0]["report"]["verification_current"] is True


def test_pdf_actions_pin_the_displayed_revision_before_fetch(bundle):
    client, services, report, _ = bundle
    url = f'/api/reports/{report.id}/pdf'
    for download in [False, False, True]:
        response = client.get(url, params={'download': download, 'expected_sha256': report.sha256})
        assert response.status_code == 200 and response.content == PDF
    calls = len(services.fetcher.urls)
    replacement = report.model_copy(update={'sha256': 'a' * 64})
    services.catalogue.reports[report.id] = replacement
    stale = client.get(url, params={'expected_sha256': report.sha256})
    assert stale.status_code == 409 and 'search again' in stale.json()['detail'].lower()
    malformed = client.get(url, params={'expected_sha256': 'invalid'})
    assert malformed.status_code == 422
    assert len(services.fetcher.urls) == calls
    assert services.catalogue.reports[report.id] == replacement


def test_failed_delivery_cannot_invalidate_a_concurrent_verification(bundle):
    client, services, report, _ = bundle
    replacement = report.model_copy(update={'sha256': 'b' * 64})

    async def race(url):
        services.catalogue.reports[report.id] = replacement
        return SimpleNamespace(content=b'%PDF-1.7\nchanged')

    services.fetcher.fetch = race
    response = client.get(f'/api/reports/{report.id}/pdf', params={'expected_sha256': report.sha256})
    assert response.status_code == 502
    assert services.catalogue.reports[report.id] == replacement


def test_no_auth_bypass_health_and_missing_config(bundle):
    client, services, report, app = bundle
    app.dependency_overrides.clear()
    assert client.get("/api/health").json()["mode"] == "fixture"
    assert "secret" not in client.get("/api/health").text
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/history", headers={"Authorization": "Bearer forged"}).status_code == 401
    services.settings.supabase_url = ""
    assert client.post("/api/search", json={"query": "Acme 2022"}, headers={"Authorization": "Bearer forged"}).status_code == 503


def test_auth_validates_at_supabase_and_rejects_anonymous(bundle):
    client, services, report, app = bundle
    app.dependency_overrides.clear()
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"id": USER_A, "email": "fixture@example.test", "is_anonymous": False})
    services.auth_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    services.resources.append(services.auth_client)
    assert client.get("/api/history", headers={"Authorization": "Bearer real-looking-fixture"}).status_code == 200
    assert seen[0].url.path == "/auth/v1/user"
    assert seen[0].headers["apikey"] == "sb_publishable_fixture"
    assert seen[0].headers["authorization"] == "Bearer real-looking-fixture"
    services.auth_client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"id": USER_A, "is_anonymous": True})))
    services.resources.append(services.auth_client)
    assert client.get("/api/history", headers={"Authorization": "Bearer anon"}).status_code == 401


def test_invalid_query_is_rejected(bundle):
    client, *_ = bundle
    assert client.post("/api/search", json={"query": "  "}).status_code == 422
    assert client.post("/api/search", json={"query": "x" * 1001}).status_code == 422


def test_task_capacity_and_deletion_cancel_pending_work(bundle):
    client, services, report, app = bundle
    class SlowAgent:
        async def run(self, query, task):
            await asyncio.sleep(60)
    services.agent = SlowAgent()
    accepted = [client.post("/api/search", json={"query": f"Acme annual report {2020 + index}"}) for index in range(5)]
    assert all(response.status_code == 202 for response in accepted)
    assert client.post("/api/search", json={"query": "Acme 2025 annual report"}).status_code == 429
    task_id = accepted[-1].json()["id"]
    assert client.delete(f"/api/history/{task_id}").status_code == 204
    assert client.get(f"/api/tasks/{task_id}").status_code == 404
    assert all(row["id"] != task_id for row in client.get("/api/history").json())
    assert client.post("/api/search", json={"query": "Acme 2025 annual report"}).status_code == 202


@pytest.mark.live_auth
async def test_live_supabase_two_account_rls():
    """Opt in against a dedicated migrated test project; no account creation, no service key.

    This creates and removes one history row belonging to pre-existing test account A.
    It is deliberately separate from mocked transport and in-memory owner checks.
    """
    if os.getenv("IDF_RUN_LIVE_AUTH") != "1":
        pytest.skip("Set IDF_RUN_LIVE_AUTH=1 for explicit real Supabase account/RLS verification")
    from dotenv import load_dotenv
    load_dotenv(override=False)
    names = ["SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "IDF_TEST_USER_A_EMAIL", "IDF_TEST_USER_A_PASSWORD",
             "IDF_TEST_USER_B_EMAIL", "IDF_TEST_USER_B_PASSWORD"]
    if not all(os.getenv(name) for name in names):
        pytest.skip("Missing two-account test configuration; no secrets should be pasted into chat")
    base = os.environ["SUPABASE_URL"].rstrip("/")
    api_key = os.environ["SUPABASE_PUBLISHABLE_KEY"]
    async with httpx.AsyncClient(timeout=20, follow_redirects=False, trust_env=False) as client:
        sessions = []
        for account in ("A", "B"):
            response = await client.post(f"{base}/auth/v1/token?grant_type=password", headers={"apikey": api_key}, json={
                "email": os.environ[f"IDF_TEST_USER_{account}_EMAIL"], "password": os.environ[f"IDF_TEST_USER_{account}_PASSWORD"],
            })
            assert response.status_code == 200, "Test account sign-in failed (response intentionally hidden)"
            payload = response.json()
            sessions.append((payload["user"]["id"], {"apikey": api_key, "Authorization": f"Bearer {payload['access_token']}"}))
        (owner, headers_a), (other, headers_b) = sessions
        assert owner != other, "Two distinct existing accounts are required"
        history_id = str(uuid4())
        path = f"{base}/rest/v1/idf_history"
        try:
            response = await client.post(path, headers=headers_a, json={
                "id": history_id, "user_id": owner, "query": "IDF isolated privacy test", "status": "completed",
            })
            assert response.status_code == 201
            own = await client.get(path, headers=headers_a, params={"id": f"eq.{history_id}"})
            assert own.status_code == 200 and len(own.json()) == 1
            other_read = await client.get(path, headers=headers_b, params={"id": f"eq.{history_id}"})
            assert other_read.status_code == 200 and other_read.json() == []
            for method in ("PATCH", "DELETE"):
                response = await client.request(method, path, headers={**headers_b, "Prefer": "return=representation"},
                                                params={"id": f"eq.{history_id}"},
                                                json={"query": "tampered"} if method == "PATCH" else None)
                assert response.status_code == 200 and response.json() == []
            spoof = await client.post(path, headers=headers_b, json={
                "id": str(uuid4()), "user_id": owner, "query": "spoof", "status": "completed",
            })
            assert spoof.status_code in (401, 403)
            reassignment = await client.patch(path, headers=headers_a, params={"id": f"eq.{history_id}"}, json={"user_id": other})
            assert reassignment.status_code in (401, 403)
            shared_write = await client.post(f"{base}/rest/v1/idf_companies", headers=headers_a, json={"name": "Forbidden fixture company"})
            assert shared_write.status_code in (401, 403)
            report_rows = await client.get(f"{base}/rest/v1/idf_reports", headers=headers_b, params={"select": "id", "limit": "1"})
            assert report_rows.status_code == 200
            assert report_rows.json(), "Saved isolation requires an approved report fixture; no checks may be omitted"
            report_id = report_rows.json()[0]["id"]
            saved_path = f"{base}/rest/v1/idf_saved"
            own_saved = await client.get(saved_path, headers=headers_a, params={"report_id": f"eq.{report_id}"})
            assert own_saved.status_code == 200
            created_save = not own_saved.json()
            if created_save:
                inserted = await client.post(saved_path, headers={**headers_a, "Prefer": "return=representation"},
                                             json={"user_id": owner, "report_id": report_id})
                assert inserted.status_code == 201
                saved_id = inserted.json()[0]["id"]
            else:
                saved_id = own_saved.json()[0]["id"]
            try:
                params = {"id": f"eq.{saved_id}"}
                hidden = await client.get(saved_path, headers=headers_b, params=params)
                assert hidden.status_code == 200 and hidden.json() == []
                for method in ("PATCH", "DELETE"):
                    denied = await client.request(method, saved_path, headers={**headers_b, "Prefer": "return=representation"},
                                                  params=params, json={"user_id": other} if method == "PATCH" else None)
                    assert denied.status_code == 200 and denied.json() == []
                reassign = await client.patch(saved_path, headers=headers_a, params=params, json={"user_id": other})
                assert reassign.status_code in (401, 403)
                spoof_save = await client.post(saved_path, headers=headers_b, json={"user_id": owner, "report_id": report_id})
                assert spoof_save.status_code in (401, 403)
                retained = await client.get(saved_path, headers=headers_a, params=params)
                assert retained.status_code == 200 and len(retained.json()) == 1
            finally:
                if created_save:
                    await client.delete(saved_path, headers=headers_a, params={"id": f"eq.{saved_id}"})
        finally:
            await client.delete(path, headers=headers_a, params={"id": f"eq.{history_id}"})
            for _, headers in sessions:
                await client.post(f"{base}/auth/v1/logout?scope=local", headers=headers)
