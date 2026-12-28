"""Validate every protected request with Supabase Auth; never trust decoded JWT claims."""
from dataclasses import dataclass, field
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from src.memory.catalogue import valid_bearer_token
from src.tools.diagnostics import http_request

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthUser:
    id: str = field(repr=False)
    token: str = field(repr=False)
    email: str | None = field(default=None, repr=False)


async def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> AuthUser:
    if (credentials is None or credentials.scheme.lower() != "bearer"
            or not valid_bearer_token(credentials.credentials)):
        raise HTTPException(401, "Sign in to continue.", headers={"WWW-Authenticate": "Bearer"})
    services = request.app.state.services
    settings = services.settings
    if not settings.supabase_url or not settings.supabase_publishable_key:
        raise HTTPException(503, "Supabase authentication is not configured.")
    try:
        response = await http_request(services.auth_client.get,
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={"apikey": settings.supabase_publishable_key, "Authorization": f"Bearer {credentials.credentials}"},
        )
    except httpx.HTTPError:
        raise HTTPException(503, "Authentication is temporarily unavailable.") from None
    if response.status_code in (401, 403):
        raise HTTPException(401, "Your session has expired. Sign in again.", headers={"WWW-Authenticate": "Bearer"})
    if response.status_code != 200:
        raise HTTPException(503, "Authentication is temporarily unavailable.")
    try:
        payload = response.json()
        if (not isinstance(payload, dict) or not isinstance(payload.get("id"), str)
                or payload.get("is_anonymous", False) is not False):
            raise ValueError("A registered account is required")
        user_id = str(UUID(payload["id"]))
    except (KeyError, ValueError, TypeError):
        raise HTTPException(401, "A registered account is required.") from None
    return AuthUser(user_id, credentials.credentials, payload.get("email"))
