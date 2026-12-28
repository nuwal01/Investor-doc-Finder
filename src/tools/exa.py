"""Exa discovery only: search snippets never constitute report evidence."""
from dataclasses import dataclass
import asyncio

import httpx

from src.config.settings import secret_value
from src.tools.errors import ProviderError
from src.tools.diagnostics import http_request
from src.runtime.limits import ProviderBudget


@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str = ""
    text: str = ""


class ExaClient:
    def __init__(self, settings, client: httpx.AsyncClient | None = None, budget=None):
        self.settings = settings
        self.client = client or httpx.AsyncClient(timeout=settings.http_timeout_seconds, trust_env=False, follow_redirects=False)
        self.calls = 0
        self.budget = budget or ProviderBudget(settings)

    async def close(self):
        await self.client.aclose()

    async def search(self, query: str) -> list[SearchHit]:
        key = secret_value(self.settings.exa_api_key)
        if not key:
            raise ProviderError("configuration_error", "EXA_API_KEY is required for live discovery.")
        if not query.strip() or len(query) > 2048:
            raise ValueError("Search query is empty or too long")
        try:
            async with self.budget.attempt(), asyncio.timeout(self.settings.http_timeout_seconds):
                self.calls += 1
                response = await http_request(self.client.post, "https://api.exa.ai/search", headers={"x-api-key": key}, json={
                    "query": query, "type": "auto", "numResults": self.settings.exa_num_results,
                    "contents": {"text": {"maxCharacters": 5000}},
                })
            if response.status_code in {402, 429}:
                raise ProviderError("provider_limit", "Exa's request limit was reached.")
            if response.status_code in {401, 403}:
                raise ProviderError("configuration_error", "Exa authentication or permissions failed.")
            response.raise_for_status()
            payload = response.json()
            results = payload.get("results")
            if not isinstance(results, list):
                raise ValueError("missing search results")
            return [SearchHit(str(item["url"]), str(item.get("title") or "")[:500], str(item.get("text") or "")[:5000])
                    for item in results[:self.settings.exa_num_results]
                    if isinstance(item, dict) and isinstance(item.get("url"), str)]
        except ProviderError:
            raise
        except (httpx.HTTPError, TimeoutError, ValueError, TypeError) as exc:
            raise ProviderError("source_unavailable", "Exa discovery is temporarily unavailable.") from exc


ExaSearch = ExaClient
