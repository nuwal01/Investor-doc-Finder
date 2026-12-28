"""Download and check the public metadata embedding model (no provider/account keys)."""
import asyncio
import math

from src.config.settings import Settings
from src.models.embeddings import EmbeddingClient


async def main():
    # Explicit provisioning command; API searches always load offline in a worker.
    client = EmbeddingClient(Settings(embedding_local_files_only=False))
    vector = await asyncio.to_thread(client._embed, "Acme annual report FY 2021-2022 English")
    assert len(vector) == 384 and all(math.isfinite(value) for value in vector)
    print({"model": client.model_id, "dimensions": len(vector),
           "norm": round(math.sqrt(sum(value * value for value in vector)), 4)})


if __name__ == "__main__":
    asyncio.run(main())
