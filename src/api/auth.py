"""Validate every protected request with the selected provider; never trust decoded JWT claims."""
import logging
from dataclasses import dataclass, field
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from src.memory.catalogue import CatalogueError, valid_bearer_token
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
    if getattr(settings, "clerk_issuer", ""):
        if not getattr(services, "clerk", None):
            raise HTTPException(503, "Clerk verification is unavailable.")
        token = credentials.credentials
        await services.clerk.verify(token)
        # The RPC derives ownership independently from this same signed JWT.
        try:
            owner = await services.personal.rest.request("POST", "rpc/idf_current_owner", token=token, data={})
            return AuthUser(str(UUID(str(owner))), token)
        except (CatalogueError, ValueError):
            raise HTTPException(503, "Unable to verify database access.") from None
    try:
        response = await http_request(services.auth_client.get,
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={"apikey": settings.supabase_publishable_key, "Authorization": f"Bearer {credentials.credentials}"},
        )
    except httpx.HTTPError as exc:
        logging.getLogger(__name__).warning("Auth user lookup failed: %s", type(exc).__name__)
        raise HTTPException(503, "The backend could not reach Supabase Auth. Please retry shortly.") from None
    if response.status_code in (401, 403):
        raise HTTPException(401, "Your session has expired. Sign in again.", headers={"WWW-Authenticate": "Bearer"})
    if response.status_code != 200:
        status = response.status_code
        logging.getLogger(__name__).warning("Auth user lookup returned HTTP %d", status)
        if status == 429:
            raise HTTPException(429, "Too many session checks. Wait before trying again.")
        if status >= 500:
            raise HTTPException(503, "Supabase Auth could not verify your session. Please retry shortly.")
        raise HTTPException(503, "Unexpected session verification response. Contact support.")
    try:
        payload = response.json()
        if (not isinstance(payload, dict) or not isinstance(payload.get("id"), str)
                or payload.get("is_anonymous", False) is not False):
            raise ValueError("A registered account is required")
        user_id = str(UUID(payload["id"]))
    except (KeyError, ValueError, TypeError):
        raise HTTPException(401, "A registered account is required.") from None
    return AuthUser(user_id, credentials.credentials, payload.get("email"))
