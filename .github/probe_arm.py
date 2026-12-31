"""Offline dependency checks independent of Chromium. Never certifies readiness."""
import asyncio
import json
import os
import platform
import sys
from pathlib import Path

from check_linux_runtime import check_limits, snapshot
from src.config.settings import Settings
from src.models.embeddings import EmbeddingClient
from src.runtime.limits import resources
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory
from src.tools.fetcher import SafeFetcher


# Keep the real worker limits and inputs. Only emit fixed categories and exit
# codes for synthetic child processes, never their command lines or raw stderr.
DIAGNOSE = """
import subprocess, sys
from src.runtime import probe_worker
run = subprocess.run
def observe(args, **kwargs):
    node = args[0] == 'node'
    label = 'Arabic Node' if node else 'native child'
    print(label, 'started', flush=True)
    if node:
        kwargs['stderr'] = subprocess.PIPE
    result = run(args, **kwargs)
    print(label, 'exit', result.returncode, flush=True)
    if node:
        for marker in (b'Cannot allocate memory', b'out of memory', b'WebAssembly',
                       b'failed to map', b'virtual memory', b'Fatal process'):
            if marker.lower() in result.stderr.lower():
                print('diagnostic', marker.decode(), flush=True)
    return result
subprocess.run = observe
try:
    sys.exit(probe_worker.main())
except Exception as exc:
    print('worker exception', type(exc).__name__, flush=True)
    raise
"""


async def main():
    assert platform.machine() == 'aarch64' and os.getuid() == 10001
    check_limits(snapshot(), sorted(p.name for p in Path('/sys/class/net').iterdir()))
    settings = Settings(_env_file=None, enable_embeddings=True, embedding_local_files_only=True)
    root = Path('/app')
    fetcher = SafeFetcher(settings)
    async with asyncio.timeout(150):
        await EmbeddingClient(settings).embed('Acme annual report 2022 English')
        print('Offline embedding passed', flush=True)
        gate = resources(fetcher).parser
        async with gate.slot(), owned_directory('idf-probe-', gate) as directory:
            folder = Path(directory)
            (folder / 'request.json').write_text(json.dumps({'memory_mb': settings.parser_memory_mb,
                'cpu_seconds': settings.parser_cpu_seconds,
                'tesseract_executable': getattr(settings, 'tesseract_executable', ''),
                'tesseract_data_dir': getattr(settings, 'tesseract_data_dir', '')}), encoding='utf-8')
            child = None
            try:
                async with asyncio.timeout(settings.parser_timeout_seconds):
                    child = await OwnedProcess.start(sys.executable, '-c', DIAGNOSE, directory,
                        capacity=gate, directory=directory, memory_mb=settings.parser_memory_mb,
                        cpu_seconds=settings.parser_cpu_seconds, stdout=None, cwd=root)
                    child.process.stdin.write(b'1')
                    await child.process.stdin.drain()
                    child.process.stdin.close()
                    await child.process.wait()
                    print('OCR exit', child.process.returncode, 'limited', child.limited, flush=True)
                    if child.limited or child.process.returncode:
                        raise RuntimeError('OCR runtime probe failed.')
            finally:
                if child:
                    await finish_cleanup(child.stop())
        print('PDF, English OCR and Arabic engine passed')


if __name__ == '__main__':
    asyncio.run(main())
