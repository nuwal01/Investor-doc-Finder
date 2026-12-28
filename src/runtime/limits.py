"""Finite admission without detached waiters; one instance per API process."""
import time
from collections import deque
from contextlib import asynccontextmanager

from src.tools.errors import ProviderError


class Capacity:
    def __init__(self, limit):
        self.limit = limit
        self.active = 0
        self.healthy = True

    @asynccontextmanager
    async def slot(self):
        # No await between checking and reserving: atomic on the owning event loop.
        if not self.healthy or self.active >= self.limit:
            raise ProviderError('runtime_busy', 'The service is busy. Please retry shortly.')
        self.active += 1
        try:
            yield
        finally:
            self.active -= 1


class Window:
    def __init__(self, limit, seconds, clock=time.monotonic):
        self.limit, self.seconds, self.clock = limit, seconds, clock
        self.events = deque()

    def available(self):
        now = self.clock()
        while self.events and self.events[0] <= now - self.seconds:
            self.events.popleft()
        return len(self.events) < self.limit

    def charge(self):
        self.events.append(self.clock())


class SearchAdmission:
    def __init__(self, settings, clock=time.monotonic):
        self.clock = clock
        self.user_limit = getattr(settings, 'searches_per_user_hour', 20)
        self.global_window = Window(getattr(settings, 'searches_per_hour', 120), 3600, clock)
        self.users = {}

    def admit(self, owner):
        # Each tracked identity has at least one charged event in the global window.
        # Expire inactive identities, never evict a live counter to bypass its limit.
        for key, window in list(self.users.items()):
            window.available()
            if not window.events:
                self.users.pop(key)
        window = self.users.get(owner)
        if not self.global_window.available() or (window and not window.available()):
            return False
        if window is None:
            window = self.users[owner] = Window(self.user_limit, 3600, self.clock)
        self.global_window.charge()
        window.charge()
        return True


class ProviderBudget:
    """Shared Exa/Groq attempt budget; failed/cancelled calls still consume quota."""
    def __init__(self, settings):
        self.capacity = Capacity(getattr(settings, 'max_concurrent_provider_calls', 4))
        self.minute = Window(getattr(settings, 'provider_calls_per_minute', 60), 60)
        self.hour = Window(getattr(settings, 'provider_calls_per_hour', 600), 3600)

    @asynccontextmanager
    async def attempt(self):
        async with self.capacity.slot():
            if not self.minute.available() or not self.hour.available():
                raise ProviderError('provider_limit', 'The shared discovery budget is exhausted. Please try later.')
            self.minute.charge()
            self.hour.charge()
            yield


class Resources:
    def __init__(self, settings):
        self.parser = Capacity(getattr(settings, 'max_concurrent_parsers', 2))
        self.browser = Capacity(getattr(settings, 'max_concurrent_browsers', 1))

    @property
    def healthy(self):
        return self.parser.healthy and self.browser.healthy


def resources(fetcher):
    if not hasattr(fetcher, 'runtime_resources'):
        fetcher.runtime_resources = Resources(fetcher.settings)
    return fetcher.runtime_resources
