"""Groq JSON mode with local schema and approved-action validation.

There are no internal retries: the controller owns the aggregate request budget.
"""
import json
import asyncio

import httpx

from src.agent.state import Action, ReportRequest
from src.config.settings import secret_value
from src.prompts.agent import CHOOSE_ACTION, INTERPRET
from src.tools.errors import ProviderError
from src.tools.diagnostics import http_request
from src.runtime.limits import ProviderBudget


class GroqClient:
    def __init__(self, settings, client: httpx.AsyncClient | None = None, budget=None):
        self.settings = settings
        self.client = client or httpx.AsyncClient(timeout=settings.http_timeout_seconds, trust_env=False, follow_redirects=False)
        self.calls = 0
        self.budget = budget or ProviderBudget(settings)

    async def close(self):
        await self.client.aclose()

    async def interpret(self, query: str) -> dict:
        if not isinstance(query, str) or len(query) > 2000:
            raise ValueError("The interpretation request is too long")
        payload = await self._json(INTERPRET, {"schema": ReportRequest.model_json_schema(), "user_request": query})
        return ReportRequest.model_validate(payload).model_dump()

    async def choose_action(self, context: dict, allowed_actions: list[dict]) -> dict:
        approved = [Action.model_validate(action).model_dump() for action in allowed_actions[:8]]
        if not approved:
            raise ValueError("No approved action is available")
        payload = await self._json(CHOOSE_ACTION, {"context": context, "approved_actions": approved})
        result = Action.model_validate(payload).model_dump()
        if result not in approved:
            raise ValueError("The model selected an action outside the approved list")
        return result

    async def _json(self, instructions: str, data: dict) -> dict:
        key = secret_value(self.settings.groq_api_key)
        if not key:
            raise ProviderError("configuration_error", "GROQ_API_KEY is required for language interpretation.")
        body = {
            "model": self.settings.groq_model, "temperature": 0,
            "max_completion_tokens": 1200, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": instructions},
                         {"role": "user", "content": json.dumps(data, ensure_ascii=False)}],
        }
        if self.settings.groq_model.startswith("openai/gpt-oss"):
            body["reasoning_effort"] = "low"
        try:
            async with self.budget.attempt(), asyncio.timeout(self.settings.http_timeout_seconds):
                self.calls += 1
                response = await http_request(self.client.post, "https://api.groq.com/openai/v1/chat/completions",
                                                  headers={"Authorization": f"Bearer {key}"}, json=body)
            if response.status_code in {402, 429}:
                raise ProviderError("provider_limit", "Groq's request limit was reached.")
            if response.status_code in {400, 401, 403, 404}:
                raise ProviderError("configuration_error", "Groq credentials or model configuration were rejected.")
            response.raise_for_status()
            choice = response.json()["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise ValueError("The model response was incomplete")
            payload = json.loads(choice["message"]["content"])
            if not isinstance(payload, dict):
                raise ValueError("The model did not return a JSON object")
            return payload
        except ProviderError:
            raise
        except (httpx.HTTPError, TimeoutError) as exc:
            raise ProviderError("source_unavailable", "Groq is temporarily unavailable.") from exc
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("The model returned an invalid structured response") from exc
