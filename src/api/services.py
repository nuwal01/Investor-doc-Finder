"""Resource wiring is delayed until lifespan startup; no network calls at import time."""
from dataclasses import dataclass, field
from typing import Any

import httpx

from src.api.clerk import ClerkVerifier
from src.memory.catalogue import MemoryCatalogue, PostgresCatalogue, SupabaseREST
from src.memory.personal import PersonalStore


@dataclass
class Services:
    settings: Any
    catalogue: Any
    personal: Any
    agent: Any
    fetcher: Any
    auth_client: httpx.AsyncClient
    mode: str = "configured"
    resources: list[Any] = field(default_factory=list)
    feedback: Any = None
    revalidation: Any = None
    clerk: ClerkVerifier | None = None

    async def close(self):
        for resource in self.resources:
            close = getattr(resource, "close", None) or getattr(resource, "aclose", None)
            if close:
                await close()


def build_services(settings) -> Services:
    from src.agent.factory import build_agent

    configured = bool(settings.supabase_url and settings.supabase_publishable_key and settings.supabase_secret_key)
    catalogue = PostgresCatalogue(settings) if configured else MemoryCatalogue()
    personal_rest = SupabaseREST(settings)
    auth_client = httpx.AsyncClient(timeout=10, follow_redirects=False, trust_env=False)
    agent = build_agent(settings, catalogue)
    services = Services(settings, catalogue, PersonalStore(personal_rest), agent, agent.verifier.fetcher, auth_client,
                    "configured" if configured else "unconfigured",
                    [catalogue, personal_rest, auth_client, agent.verifier, agent.search, agent.groq])
    if getattr(settings, 'clerk_issuer', ''):
        services.clerk = ClerkVerifier(settings, auth_client)
    if configured:
        from src.memory.feedback import FeedbackStore
        from src.api.revalidation import RevalidationWorker
        services.feedback = FeedbackStore(personal_rest)
        services.revalidation = RevalidationWorker(services.feedback, catalogue, agent.verifier)
    return services
