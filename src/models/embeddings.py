"""Lazy CPU metadata embeddings; never used as factual verification evidence."""
import asyncio
import math
import threading
import json
import sys
from pathlib import Path

from src.tools.errors import ProviderError
from src.runtime.limits import Capacity
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory


class EmbeddingClient:
    model_id = "BAAI/bge-small-en-v1.5"
    dimensions = 384
    implementation_version = "fastembed-0.9.1"

    def __init__(self, settings):
        self.settings = settings
        self._model = None
        self._lock = threading.Lock()
        self.capacity = Capacity(1)

    async def embed(self, text: str) -> list[float]:
        if not text.strip() or len(text) > 8000:
            raise ValueError("Metadata must be nonempty and bounded")
        async with self.capacity.slot():
            async with owned_directory('idf-embedding-', self.capacity) as directory:
                folder = Path(directory)
                payload = {'text': text, 'embedding_cache_dir': str(Path(self.settings.embedding_cache_dir).resolve()),
                    'embedding_threads': self.settings.embedding_threads,
                    'embedding_memory_mb': self.settings.embedding_memory_mb,
                    'embedding_cpu_seconds': self.settings.embedding_cpu_seconds,
                    'embedding_local_files_only': True}
                (folder / 'request.json').write_text(json.dumps(payload), encoding='utf-8')
                child = None
                try:
                    async with asyncio.timeout(self.settings.embedding_timeout_seconds):
                        child = await OwnedProcess.start(sys.executable, '-m', 'src.runtime.embedding_worker', directory,
                            capacity=self.capacity, directory=directory, memory_mb=self.settings.embedding_memory_mb,
                            cpu_seconds=self.settings.embedding_cpu_seconds, stdout=asyncio.subprocess.DEVNULL,
                            cwd=Path(__file__).resolve().parents[2])
                        child.process.stdin.write(b'1')
                        await child.process.stdin.drain()
                        child.process.stdin.close()
                        await child.process.wait()
                        output = folder / 'result.json'
                        if child.limited or child.process.returncode or not output.is_file() or output.stat().st_size > 32768:
                            raise ProviderError('source_unavailable', 'The local metadata embedding model is unavailable.')
                        vector = json.loads(output.read_text(encoding='utf-8'))
                        if len(vector) != self.dimensions or any(not math.isfinite(value) for value in vector):
                            raise ValueError('Invalid vector')
                        return vector
                except TimeoutError:
                    raise ProviderError('source_unavailable', 'Metadata embedding reached its time limit.') from None
                finally:
                    if child:
                        await finish_cleanup(child.stop())

    def _embed(self, text: str) -> list[float]:
        try:
            with self._lock:
                if self._model is None:
                    from fastembed import TextEmbedding
                    self._model = TextEmbedding(
                        model_name=self.model_id, cache_dir=self.settings.embedding_cache_dir,
                        threads=self.settings.embedding_threads, providers=["CPUExecutionProvider"],
                        local_files_only=getattr(self.settings, 'embedding_local_files_only', True),
                    )
                vector = [float(value) for value in next(iter(self._model.embed([text], batch_size=1)))]
            if len(vector) != self.dimensions or any(not math.isfinite(value) for value in vector):
                raise ValueError("Invalid vector")
            return vector
        except ImportError as exc:
            raise ProviderError("configuration_error", "Install the embeddings extra before enabling metadata vectors.") from exc
        except (ValueError, RuntimeError, OSError) as exc:
            raise ProviderError("source_unavailable", "The local metadata embedding model is unavailable.") from exc


Embedder = EmbeddingClient
