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
                    child = await OwnedProcess.start(sys.executable, '-m', 'src.runtime.probe_worker', directory,
                        capacity=gate, directory=directory, memory_mb=settings.parser_memory_mb,
                        cpu_seconds=settings.parser_cpu_seconds, stdout=asyncio.subprocess.DEVNULL, cwd=root)
                    child.process.stdin.write(b'1')
                    await child.process.stdin.drain()
                    child.process.stdin.close()
                    await child.process.wait()
                    if child.limited or child.process.returncode:
                        raise RuntimeError('OCR runtime probe failed.')
            finally:
                if child:
                    await finish_cleanup(child.stop())
        print('PDF, English OCR and Arabic engine passed')


if __name__ == '__main__':
    asyncio.run(main())
