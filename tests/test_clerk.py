"""Offline cryptographic and authorization checks with ephemeral RSA keys."""
import time
from types import SimpleNamespace
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from src.api.auth import current_user
from src.api.clerk import ClerkVerifier
from src.memory.catalogue import SupabaseREST
from src.memory.personal import PersonalStore


async def test_clerk_signed_session_and_owner_binding():
    issuer = "https://id.example.org"
    origin = "https://preview.example.org"
    settings = SimpleNamespace(clerk_issuer=issuer, clerk_audience="idf", cors_origins=[origin],
                               supabase_url="https://db.example.org", supabase_publishable_key="public")
    signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key = jwt.algorithms.RSAAlgorithm.to_jwk(signer.public_key(), as_dict=True)
    owner = str(uuid4())
    now = int(time.time())
    claims = dict(iss=issuer, sub="user_abc", sid="sess_abc", azp=origin, aud="idf",
                  role="authenticated", exp=now+60, iat=now, nbf=now)

    def sign(payload, private=signer):
        return jwt.encode(payload, private, algorithm="RS256", headers={"kid": "one"})

    token = sign(claims)
    calls = []

    def respond(request):
        calls.append(request.url.path)
        if str(request.url) == issuer + "/.well-known/jwks.json":
            assert "authorization" not in request.headers
            return httpx.Response(200, json={"keys": [dict(key, kid="one")]})
        assert request.url.path == "/rest/v1/rpc/idf_current_owner"
        assert request.headers["authorization"] == "Bearer " + token
        assert request.content == b"{}"
        return httpx.Response(200, json=owner)

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        verifier = ClerkVerifier(settings, client)
        services = SimpleNamespace(settings=settings, clerk=verifier,
                                   personal=PersonalStore(SupabaseREST(settings, client)))
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(services=services)))

        async def authenticate(value):
            return await current_user(request, HTTPAuthorizationCredentials(scheme="Bearer", credentials=value))

        assert await verifier.verify(token) == claims["sub"]
        assert (await authenticate(token)).id == owner
        invalid = [sign({**claims, **delta}) for delta in [
            {"iss": "https://other.example.org"}, {"azp": "https://other.example.org"},
            {"exp": now-1}, {"nbf": now+90}, {"aud": "other"}, {"role": "anon"},
            {"sts": "pending"}, {"sub": owner}, {"sid": ""}]]
        invalid.extend([sign(claims, rsa.generate_private_key(public_exponent=65537, key_size=2048)),
                        sign({k: v for k, v in claims.items() if k != "exp"}), "invalid"])
        for value in invalid:
            with pytest.raises(HTTPException) as caught:
                await authenticate(value)
            assert caught.value.status_code == 401
        assert calls == ["/.well-known/jwks.json", "/rest/v1/rpc/idf_current_owner"]


def test_preview_allows_individuals_only_when_optional_membership_is_confirmed():
    from scripts.check_clerk_personal import personal_accounts_enabled

    assert personal_accounts_enabled({'organization_settings': {'force_organization_selection': False}})
    assert not personal_accounts_enabled({'organization_settings': {'force_organization_selection': True}})
    assert not personal_accounts_enabled({})
