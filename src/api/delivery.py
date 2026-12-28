"""Bound PDF fetch AND response lifetime, including slow/disconnected consumers."""
import asyncio
import re

from starlette.responses import JSONResponse

from src.runtime.processes import finish_cleanup
from src.tools.errors import ProviderError


class DeliveryMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (scope['type'] != 'http' or scope['method'] != 'GET'
                or not re.fullmatch(r'/api/reports/[^/]+/pdf', scope['path'])):
            return await self.app(scope, receive, send)
        # Match the route segment, not one UUID spelling: FastAPI also accepts
        # compact hex, URNs and braces. Validation/authentication remain in-route.
        state = scope['app'].state
        started = False
        disconnected = asyncio.Event()
        initial = True

        async def response_send(message):
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
            await send(message)

        async def request_receive():
            nonlocal initial
            if initial:
                initial = False
                return {'type': 'http.request', 'body': b'', 'more_body': False}
            await disconnected.wait()
            return {'type': 'http.disconnect'}

        async def watch_disconnect():
            # This GET endpoint has no request body. Never buffer client input.
            while True:
                if (await receive())['type'] == 'http.disconnect':
                    disconnected.set()
                    return

        async def run():
            serving = asyncio.create_task(self.app(scope, request_receive, response_send))
            watching = asyncio.create_task(watch_disconnect())
            try:
                done, _ = await asyncio.wait((serving, watching), return_when=asyncio.FIRST_COMPLETED)
                if serving in done:
                    await serving
            finally:
                async def cleanup():
                    serving.cancel()
                    watching.cancel()
                    await asyncio.gather(serving, watching, return_exceptions=True)
                await finish_cleanup(cleanup())

        try:
            async with state.deliveries.slot():
                async with asyncio.timeout(getattr(state.services.settings, 'delivery_timeout_seconds', 40)):
                    await run()
        except (ProviderError, TimeoutError):
            if not started and not disconnected.is_set():
                await JSONResponse({'detail': 'PDF delivery is busy or timed out. Please retry shortly.'},
                    status_code=503, headers={'Retry-After': '5'})(scope, receive, send)
