"""One bounded offline metadata vector, with no long-lived native threads."""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace


def main():
    if sys.stdin.buffer.read(1) != b'1':
        return 1
    directory = Path(sys.argv[1])
    payload = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
    if os.name == 'posix':
        import resource
        memory = payload['embedding_memory_mb'] * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (payload['embedding_cpu_seconds'], payload['embedding_cpu_seconds']))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    # The async application entry always supplies True. Provision separately.
    payload['embedding_local_files_only'] = True
    from src.models.embeddings import EmbeddingClient
    try:
        vector = EmbeddingClient(SimpleNamespace(**payload))._embed(payload['text'])
        (directory / 'result.json').write_text(json.dumps(vector), encoding='utf-8')
        return 0
    except Exception:
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
