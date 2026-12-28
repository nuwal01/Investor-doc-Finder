"""Isolated live-source evaluation API. No hosted catalogue/history writes.

Run with python -m scripts.serve_retrieval_evaluation. Uses real configured Auth,
Exa, Groq and the unchanged verifier; only catalogue and personal storage are
injected in-memory test stores. This is not hosted-database acceptance evidence.
"""
import httpx
import uvicorn

from src.agent.factory import build_agent
from src.api.main import create_app
from src.api.services import Services
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue
from src.memory.personal import FixturePersonalStore


def application():
    settings = Settings(cors_origins=['http://127.0.0.1:5174'])
    catalogue = MemoryCatalogue()
    agent = build_agent(settings, catalogue)
    auth = httpx.AsyncClient(timeout=10, follow_redirects=False, trust_env=False)
    services = Services(settings, catalogue, FixturePersonalStore(catalogue), agent,
                        agent.verifier.fetcher, auth, mode='isolated_live_sources',
                        resources=[auth, agent.verifier, agent.search, agent.groq])
    return create_app(settings, services)


if __name__ == '__main__':
    uvicorn.run(application(), host='127.0.0.1', port=8001)
