"""Fixture-only request limits, public errors and production diagnostics."""
import asyncio
import json
import logging

import httpx
import pytest
from fastapi import HTTPException

from scripts import start_production
from src.api.auth import AuthUser
from src.api.readiness import validate_production
from src.config.settings import Settings
from tests.test_api import bundle  # noqa: F401
from tests.test_runtime_controls import manager, readiness_bundle


@pytest.mark.parametrize("field,value", [
    ("supabase_url", "https://127.1"), ("supabase_url", "https://10.1.2.3"),
    ("supabase_url", "https://@api.example.com"), ("supabase_url", "https://api.example.com:invalid"),
    ("supabase_url", "https://api.example.com\\.example.org"),
    ("cors_origins", ["https://*.example.com"]), ("cors_origins", ["https://app.example.com/"]),
    ("cors_origins", ["https://app.example.com?"]), ("cors_origins", ["https://app.example.com:443"]),
    ("cors_origins", ["https://APP.example.com"]), ("groq_api_key", "   "),
    ("supabase_publishable_key", "sb_secret_private-fixture"),
    ("supabase_secret_key", "sb_publishable_public-fixture"),
])
def test_unsafe_production_config_fails_closed(field, value):
    settings = Settings(_env_file=None, supabase_url="https://api.example.com/",
                        cors_origins=["https://app.example.com"], exa_api_key="fixture",
                        groq_api_key="fixture", supabase_secret_key="sb_secret_fixture",
                        supabase_publishable_key="sb_publishable_fixture")
    validate_production(settings)
    setattr(settings, field, value)
    with pytest.raises(RuntimeError, match="^Production configuration is incomplete or unsafe[.]$"):
        validate_production(settings)


def test_production_has_one_worker_and_no_raw_access_log(monkeypatch):
    calls = []
    monkeypatch.setattr(start_production.uvicorn, "run", lambda app, **kw: calls.append((app, kw)))
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.setenv("ENVIRONMENT", "development")
    start_production.main()
    [(app, options)] = calls
    assert app == "src.api.app:app" and options["workers"] == 1
    assert options["port"] == 10000 and options["host"] == "0.0.0.0"
    assert options["access_log"] is False and options["proxy_headers"] is False
    monkeypatch.setenv("PORT", "bad-private-value")
    with pytest.raises(RuntimeError, match="^Invalid service port$"):
        start_production.main()
    assert len(calls) == 1


def test_reject_large_json_before_decoding_or_auth(request):
    client, services, _, app = request.getfixturevalue("bundle")
    app.dependency_overrides.clear()
    headers = {"Content-Type": "application/json", "Origin": "http://localhost:5173"}
    for data in (b"x" * 33000, iter([b"x" * 17000, b"x" * 17000])):
        response = client.post("/api/search", headers=headers, content=data)
        assert response.status_code == 413
        assert response.headers["access-control-allow-origin"] == headers["Origin"]
        assert response.headers["cache-control"] == "private, no-store"
    assert not services.personal.histories


def test_failure_log_and_headers_do_not_expose_request(request, caplog):
    client, _, _, _ = request.getfixturevalue("bundle")
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        assert client.get("/api/history").headers["cache-control"] == "private, no-store"
        result = client.get("/api/tasks/private-path?token=private-query",
                            headers={"Authorization": "Bearer private-token"})
        assert result.status_code == 422
        assert result.headers["cache-control"] == "private, no-store"
    assert not any(value in caplog.text for value in ("private-path", "private-query", "private-token"))
    logs = [json.loads(r.message) for r in caplog.records if r.name == "uvicorn.error"]
    assert any(row.get("route") == "/api/tasks/{task_id}" and row["status"] == 422 for row in logs)


async def test_chunk_limit_stops_before_next_chunk_and_deadline_cancels_receive():
    from src.api.http_safety import RequestBodyLimit
    sent = []
    async def send(message):
        sent.append(message)

    async def unreachable(*args):
        pytest.fail("Oversized requests must stop before route handling")

    scope = {"type": "http", "path": "/api/search", "method": "POST", "headers": []}
    chunks = iter([b"x" * 24000, b"y" * 15000])
    async def receive():
        return {"type": "http.request", "body": next(chunks), "more_body": True}

    await RequestBodyLimit(unreachable)(scope, receive, send)
    assert sent[0]["status"] == 413
    sent.clear()
    stopped = asyncio.Event()
    async def hang():
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    await RequestBodyLimit(unreachable, timeout=0.01)(scope, hang, send)
    assert stopped.is_set() and sent[0]["status"] == 408


async def test_full_task_store_only_evicts_on_new_admission():
    tasks, _, _, _ = manager(searches_per_user_hour=1)
    tasks.capacity = 1

    async def complete(query, task):
        task.finish("not_found", "Fixture.")

    tasks.services.agent.run = complete
    a, b = AuthUser("a", "fixture"), AuthUser("b", "fixture")
    old = await tasks.submit(a, "Acme 2022")
    await tasks.entries[old.id].runner
    with pytest.raises(HTTPException) as error:
        tasks.get(b.id, old.id)
    assert error.value.status_code == 404
    assert tasks.get(a.id, old.id) is old
    with pytest.raises(HTTPException) as error:
        await tasks.submit(a, "Acme 2023")
    assert error.value.status_code == 429 and tasks.get(a.id, old.id) is old
    new = await tasks.submit(b, "Acme 2024")
    assert list(tasks.entries) == [new.id]
    await tasks.close()


@pytest.mark.parametrize("action", ["shutdown", "discard"])
async def test_removed_reservation_cannot_start_an_orphan_search(action):
    tasks, _, _, ran = manager()
    entered, release = asyncio.Event(), asyncio.Event()

    async def pause(*args):
        entered.set()
        await release.wait()

    tasks.services.personal.begin = pause
    pending = asyncio.create_task(tasks.submit(AuthUser("a", "fixture"), "Acme 2022"))
    await entered.wait()
    if action == "shutdown":
        await tasks.close()
    else:
        await tasks.discard("a", next(iter(tasks.entries)))
    release.set()
    with pytest.raises(HTTPException) as error:
        await pending
    assert error.value.status_code in (404, 503)
    await asyncio.sleep(0)
    assert not ran and not tasks.entries


@pytest.mark.parametrize("failure", ["auth", "catalogue"])
async def test_readiness_rejects_success_status_with_wrong_payload(caplog, failure):
    ready, _ = readiness_bundle()
    client = ready.services.auth_client
    request = ready.services.catalogue.rest.request
    async def unexpected(*args, **kwargs):
        return {"detail": "private-fixture"}

    async with client, httpx.AsyncClient(transport=httpx.MockTransport(
            lambda req: httpx.Response(200, text="private-fixture"))) as broken:
        if failure == "auth":
            ready.services.auth_client = broken
        else:
            ready.services.catalogue.rest.request = unexpected
        with caplog.at_level(logging.INFO, logger="uvicorn.error"):
            assert not await ready.check()
            assert not await ready.check()
            ready.services.auth_client = client
            ready.services.catalogue.rest.request = request
            ready.expires = 0
            assert await ready.check()
    assert "private-fixture" not in caplog.text
    logs = [json.loads(r.message) for r in caplog.records if r.name == "uvicorn.error"]
    assert [row["state"] for row in logs if row.get("event") == "readiness_changed"] == ["not_ready", "ready"]
