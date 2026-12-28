"""Small JSON inputs only. Log fixed route templates, never raw request data."""
import asyncio
import json
import time

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

from src.tools.diagnostics import logger


class RequestBodyLimit:
    # Largest input is a 2,000-character issue, including escaped surrogate pairs.
    limit = 32 * 1024

    def __init__(self, app, timeout=10):
        self.app = app
        self.timeout = timeout

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)

        async def reject(status, detail):
            await JSONResponse({"detail": detail}, status_code=status)(scope, receive, send)

        for key, raw in scope["headers"]:
            if key == b"content-length":
                if not raw.isdigit() or len(raw) > 20:
                    return await reject(400, "Invalid request length.")
                if int(raw) > self.limit:
                    return await reject(413, "Request body is too large.")

        data = bytearray()
        try:
            async with asyncio.timeout(self.timeout):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(chunk) > self.limit - len(data):
                        return await reject(413, "Request body is too large.")
                    data.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            return await reject(408, "Request body timed out.")

        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        await self.app(scope, replay, send)


class ApiResponsePolicy:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        start = time.perf_counter()
        status = None

        async def respond(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers.setdefault("Cache-Control", "private, no-store")
                headers.setdefault("X-Content-Type-Options", "nosniff")
            await send(message)

        try:
            await self.app(scope, receive, respond)
        except Exception:
            status = 500
            raise
        finally:
            if status and status >= 400:
                route = getattr(scope.get("route"), "path", "unmatched")
                logger.warning(json.dumps({"event": "http_failure", "route": route, "status": status,
                                           "elapsed_ms": round((time.perf_counter() - start) * 1000, 2)}))
