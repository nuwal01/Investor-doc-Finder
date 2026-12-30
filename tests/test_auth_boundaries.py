"""Credential and response checks with synthetic Auth and PostgREST transports."""
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from src.api.auth import AuthUser, current_user
from src.memory.catalogue import CatalogueError, SupabaseREST
from src.memory.feedback import FeedbackStore
from src.memory.personal import PersonalStore


def settings():
    return SimpleNamespace(supabase_url="https://fixture.invalid",
                           supabase_publishable_key="fixture-public", supabase_secret_key="fixture-service")


@pytest.mark.parametrize("token", [None, "", "  ", "invalid token", "bad\r\nvalue", "bad\u2603"])
async def test_invalid_owner_token_never_selects_service_credentials(token):
    def unexpected(request):
        pytest.fail("Invalid user credentials must be rejected before making an HTTP request.")

    async with httpx.AsyncClient(transport=httpx.MockTransport(unexpected)) as client:
        rest = SupabaseREST(settings(), client)
        user = AuthUser(str(uuid4()), token)
        with pytest.raises(CatalogueError):
            await PersonalStore(rest).history(user)
        with pytest.raises(CatalogueError):
            await PersonalStore(rest).save(user, str(uuid4()))
        with pytest.raises(CatalogueError):
            await FeedbackStore(rest).submit(user, str(uuid4()), "wrong_type", "private feedback")


@pytest.mark.parametrize("payload", [{"id": 42}, {"id": []}, {"id": str(uuid4()), "is_anonymous": 0}])
async def test_malformed_provider_identity_does_not_authorize_a_user(payload):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))) as client:
        services = SimpleNamespace(settings=settings(), auth_client=client)
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(services=services)))
        with pytest.raises(HTTPException) as failure:
            await current_user(request, HTTPAuthorizationCredentials(scheme="Bearer", credentials="fixture-user"))
        assert failure.value.status_code == 401


async def test_bad_rest_json_is_a_sanitized_service_failure():
    def handler(request):
        return httpx.Response(200, content=b"private server diagnostic")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(CatalogueError) as failure:
            await PersonalStore(SupabaseREST(settings(), client)).history(AuthUser(str(uuid4()), "fixture-user"))
        assert "private server diagnostic" not in str(failure.value)


async def test_invalid_bearer_header_is_rejected_before_auth_request():
    with pytest.raises(HTTPException) as failure:
        await current_user(None, HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad header"))
    assert failure.value.status_code == 401


async def test_library_applies_current_policy_without_updating_stored_reports():
    evidence = {"verification_version": "idf-pdf-v9", "detected_document_type": "annual_report",
                "full_report": True, "complete_financial_statements": True, "financial_statement_scope": "consolidated"}
    rows = [{"report": {"id": str(uuid4()), "verified_at": timestamp,
                        "evidence": {**evidence, "detected_document_title": title}}}
            for title, timestamp in (
                ("Annual Report 2022", "2022-10-10T00:00:00Z"),
                ("Annual Report 2022 - Sustainability Report", "2022-10-10T00:00:00Z"),
                ("Annual Report 2022", "1970-01-01T00:00:00+00:00"),
                ("Annual Report 2022", "1970-01-01T05:30:00+05:30"),
            )]
    user = AuthUser(str(uuid4()), "fixture-user")

    def handler(request):
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer fixture-user"
        assert request.headers["apikey"] == "fixture-public"
        assert request.url.params["user_id"] == f"eq.{user.id}"
        return httpx.Response(200, json=rows)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        store = PersonalStore(SupabaseREST(settings(), client))
        for result in (await store.history(user), await store.saved(user)):
            assert [row["report"]["verification_current"] for row in result] == [True, False, False, False]
            assert [row["report"]["evidence"] for row in result] == [row["report"]["evidence"] for row in rows]


async def test_missing_saved_relation_is_not_a_fabricated_or_empty_library():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=[{"report": None}]))) as client:
        store = PersonalStore(SupabaseREST(settings(), client))
        user = AuthUser(str(uuid4()), "fixture-user")
        assert await store.history(user) == [{"report": None}]
        with pytest.raises(CatalogueError):
            await store.saved(user)


def test_account_repr_does_not_include_bearer_or_email():
    user = AuthUser(str(uuid4()), "private-token", "private@example.test")
    assert "private-token" not in repr(user)
    assert "private@example.test" not in repr(user)


@pytest.mark.parametrize("status, expected, message", [
    (None, 503, "could not reach"), (429, 429, "Too many session checks"),
    (502, 503, "Supabase Auth"), (400, 503, "Unexpected"), (403, 401, "expired"),
])
async def test_session_lookup_failure_is_specific_and_private(status, expected, message, caplog):
    def lookup(request):
        if status is None:
            raise httpx.ConnectError("sensitive-fixture")
        return httpx.Response(status, text="sensitive-fixture")

    async with httpx.AsyncClient(transport=httpx.MockTransport(lookup)) as client:
        services = SimpleNamespace(settings=settings(), auth_client=client)
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(services=services)))
        with pytest.raises(HTTPException) as failure:
            await current_user(request, HTTPAuthorizationCredentials(scheme="Bearer", credentials="sensitive-fixture"))
        assert failure.value.status_code == expected
        assert message in failure.value.detail
        assert "sensitive-fixture" not in failure.value.detail + caplog.text
