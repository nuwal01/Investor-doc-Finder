"""Bounded, cached dependency readiness; liveness never calls an external service."""
import asyncio
import json
import re
import time
from urllib.parse import urlsplit

from src.runtime.limits import resources
from src.tools.diagnostics import logger


def configuration_ready(settings):
    return all(getattr(settings, name, '').strip() for name in (
        'supabase_url', 'supabase_publishable_key', 'supabase_secret_key', 'exa_api_key'))


def validate_production(settings):
    def origin(value, *, cors=False):
        try:
            url = urlsplit(value)
            host = url.hostname or ''
            # Require an exact HTTPS DNS origin. Browser Origin headers never
            # include a path, trailing slash, uppercase DNS labels or default port.
            if (len(host) > 253 or '.' not in host or not host.rsplit('.', 1)[1].isalpha()
                    or host.endswith(('.local', '.localhost', '.internal', '.invalid', '.test'))
                    or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
                               for label in host.split('.'))):
                return False
            port = url.port
            if port == 0:
                return False
            expected = 'https://' + host + (f':{port}' if port not in (None, 443) else '')
            return value == expected or (not cors and value == expected + '/')
        except ValueError:
            return False
    if (not configuration_ready(settings) or not settings.groq_api_key.strip() or settings.mode != 'configured'
            or settings.supabase_publishable_key.strip().startswith('sb_secret_')
            or settings.supabase_secret_key.strip().startswith('sb_publishable_')
            or not origin(settings.supabase_url) or not settings.cors_origins
            or not all(origin(value, cors=True) for value in settings.cors_origins)):
        raise RuntimeError('Production configuration is incomplete or unsafe.')


class Readiness:
    def __init__(self, services, tasks):
        self.services, self.tasks = services, tasks
        self.expires = 0.0
        self.result = False
        self.probing = False
        self.runtime_ready = True
        self.last_state = None

    def _state(self, available, reason):
        if self.last_state != (available, reason):
            self.last_state = (available, reason)
            logger.info(json.dumps({"event": "readiness_changed", "state": "ready" if available else "not_ready",
                                    "reason": reason}))
        return available

    async def check(self):
        services = self.services
        if self.tasks.closing or not self.runtime_ready:
            return self._state(False, "lifecycle")
        if services.mode != 'fixture' and not configuration_ready(services.settings):
            return self._state(False, "configuration")
        if hasattr(services.fetcher, 'settings') and not resources(services.fetcher).healthy:
            return self._state(False, "worker_cleanup")
        embedder = getattr(services.agent, 'embedder', None)
        if embedder and hasattr(embedder, 'capacity') and not embedder.capacity.healthy:
            return self._state(False, "embedding_cleanup")
        if services.mode == 'fixture':
            return True
        if time.monotonic() < self.expires:
            return self._state(self.result, "ok" if self.result else "dependency")
        if self.probing:
            # No queue of readiness callers; fail closed while the first probe runs.
            return False
        self.probing = True
        try:
            async def auth():
                response = await services.auth_client.get(
                    services.settings.supabase_url.rstrip('/') + '/auth/v1/settings',
                    headers={'apikey': services.settings.supabase_publishable_key})
                return response.status_code == 200 and isinstance(response.json(), dict)

            async def catalogue():
                # Schema access, no user rows or report bodies returned or exposed.
                result = await services.catalogue.rest.request('GET', 'idf_reports',
                                                              params={'select': 'id', 'limit': '0'})
                return result == []

            async with asyncio.timeout(getattr(services.settings, 'readiness_timeout_seconds', 2)):
                # TaskGroup cancels and joins siblings on failure or deadline.
                async with asyncio.TaskGroup() as group:
                    auth_check = group.create_task(auth())
                    catalogue_check = group.create_task(catalogue())
                self.result = auth_check.result() and catalogue_check.result()
        except Exception:
            self.result = False
        finally:
            self.probing = False
        self.expires = time.monotonic() + getattr(services.settings, 'readiness_cache_seconds', 15)
        return self._state(self.result, "ok" if self.result else "dependency")
