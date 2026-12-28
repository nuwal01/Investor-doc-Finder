"""Run the same agent locally without the HTTP or React layers."""
import argparse
import asyncio
import json

from src.agent.factory import build_agent
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue, PostgresCatalogue


async def run(query: str, ephemeral: bool) -> int:
    settings = Settings()
    if not ephemeral and not (settings.supabase_url and settings.supabase_secret_key):
        print("Configure SUPABASE_URL and SUPABASE_SECRET_KEY, or use --ephemeral for local nonpersistent agent verification.")
        return 2
    catalogue = MemoryCatalogue() if ephemeral else PostgresCatalogue(settings)
    agent = build_agent(settings, catalogue)
    try:
        task = await agent.run(query)
        print(json.dumps(task.model_dump(mode="json"), ensure_ascii=False, indent=2))
        return 0 if task.status == "completed" else 1
    finally:
        resources = [catalogue, agent.search, agent.groq, getattr(agent.verifier, "fetcher", None)]
        closed = set()
        for resource in resources:
            if resource is None or id(resource) in closed:
                continue
            closed.add(id(resource))
            close = getattr(resource, "close", None) or getattr(resource, "aclose", None)
            if close:
                await close()


def main():
    parser = argparse.ArgumentParser(description="Find a verified official annual report using the IDF agent.")
    parser.add_argument("query", help="Natural-language request, such as 'RR Kabel 2022 annual report'")
    parser.add_argument("--ephemeral", action="store_true", help="Use empty in-memory catalogue; still requires real discovery credentials")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run(args.query, args.ephemeral)))


if __name__ == "__main__":
    main()
