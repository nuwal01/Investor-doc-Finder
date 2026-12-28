"""Inspect only safe structured-response metadata for a public acceptance query."""
import asyncio
import json

import httpx

from src.config.settings import Settings
from src.models.groq import GroqClient


async def main():
    async def response_metadata(response):
        await response.aread()
        if response.status_code != 200:
            print({"groq_status": response.status_code})
            return
        payload = response.json()
        choice = payload["choices"][0]
        content = choice.get("message", {}).get("content") or ""
        metadata = {"groq_status": response.status_code, "finish_reason": choice.get("finish_reason"),
                    "content_characters": len(content), "usage": payload.get("usage")}
        try:
            structured = json.loads(content)
            metadata["json_keys"] = list(structured) if isinstance(structured, dict) else type(structured).__name__
            if isinstance(structured, dict):
                metadata["period_fields"] = {key: structured.get(key) for key in ("period_start_year", "period_end_year", "latest")}
        except ValueError:
            metadata["json_valid"] = False
        print(json.dumps(metadata))

    settings = Settings()
    async with httpx.AsyncClient(timeout=30, trust_env=False, event_hooks={"response": [response_metadata]}) as client:
        groq = GroqClient(settings, client)
        try:
            result = await groq.interpret("Find the 2022 annual report for the company called RR Kabel")
            print({"interpretation_valid": True, "company": result["company_query"], "year": result["period_end_year"]})
        except (ValueError, TypeError) as exc:
            print({"interpretation_valid": False, "validation_class": type(exc).__name__})
            if hasattr(exc, "errors"):
                print([{"location": error["loc"], "type": error["type"]} for error in exc.errors()])


if __name__ == "__main__":
    asyncio.run(main())
