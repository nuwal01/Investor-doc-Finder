"""Verify Clerk browser sessions using only the configured instance's signing keys."""
import asyncio
import re
import time

import httpx
import jwt
from fastapi import HTTPException


class ClerkVerifier:
    def __init__(self, settings, client):
        self.issuer = settings.clerk_issuer
        if not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+", self.issuer):
            raise ValueError("CLERK_ISSUER must be an exact HTTPS origin")
        self.origins = frozenset(settings.cors_origins)
        self.audience = settings.clerk_audience or None
        self.client = client
        self.keys = {}
        self.updated = float("-inf")
        self.lock = asyncio.Lock()

    async def key(self, kid):
        async with self.lock:
            age = time.monotonic() - self.updated
            if age >= 300 or (kid not in self.keys and age >= 10):
                try:
                    response = await self.client.get(self.issuer + "/.well-known/jwks.json")
                    response.raise_for_status()
                    keys = {item["kid"]: jwt.PyJWK.from_dict(item, algorithm="RS256").key
                            for item in response.json()["keys"] if item.get("kty") == "RSA"
                            and item.get("use", "sig") == "sig" and item.get("alg", "RS256") == "RS256"}
                    if not keys:
                        raise ValueError()
                except (httpx.HTTPError, jwt.PyJWTError, ValueError, TypeError, KeyError, AttributeError):
                    raise HTTPException(503, "Session verification temporarily unavailable.") from None
                self.keys = keys
                self.updated = time.monotonic()
            if kid not in self.keys:
                raise jwt.InvalidTokenError()
            return self.keys[kid]

    async def verify(self, token):
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
                raise jwt.InvalidTokenError()
            claims = jwt.decode(token, await self.key(kid), algorithms=["RS256"],
                                issuer=self.issuer, audience=self.audience,
                                options={"require": ["exp", "iat", "nbf", "iss", "sub", "sid", "azp"]})
            if (claims["azp"] not in self.origins or claims.get("role") != "authenticated"
                    or claims.get("sts") == "pending" or not re.fullmatch(r"user_[A-Za-z0-9]+", claims["sub"])
                    or not re.fullmatch(r"sess_[A-Za-z0-9]+", claims["sid"])):
                raise jwt.InvalidTokenError()
            return claims["sub"]
        except (jwt.PyJWTError, TypeError, ValueError, OverflowError):
            raise HTTPException(401, "Invalid or expired session.", headers={"WWW-Authenticate": "Bearer"}) from None
