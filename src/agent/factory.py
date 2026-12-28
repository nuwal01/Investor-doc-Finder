"""Compose provider tools without coupling the controller to HTTP or persistence choices."""
from src.agent.controller import Agent


def build_agent(settings, catalogue):
    # Optional embedding runtime loads lazily inside EmbeddingClient, never on import.
    from src.models.embeddings import EmbeddingClient
    from src.models.groq import GroqClient
    from src.tools.exa import ExaClient
    from src.tools.fetcher import SafeFetcher
    from src.tools.inspector import OfficialInspector
    from src.tools.verifier import PdfVerifier
    from src.runtime.limits import ProviderBudget

    fetcher = SafeFetcher(settings)
    providers = ProviderBudget(settings)
    return Agent(settings, catalogue, ExaClient(settings, budget=providers), OfficialInspector(fetcher),
                 PdfVerifier(fetcher), GroqClient(settings, budget=providers),
                 EmbeddingClient(settings) if settings.enable_embeddings else None)
