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


ARABIC = """
import json, resource, sys
from pathlib import Path
folder = Path(sys.argv[1])
limits = json.loads((folder / 'request.json').read_text())
for key, value in ((resource.RLIMIT_AS, limits['memory_mb']*1024**2),
                   (resource.RLIMIT_CPU, limits['cpu_seconds']), (resource.RLIMIT_CORE, 0)):
    resource.setrlimit(key, (value, value))
assert sys.stdin.buffer.read(1) == b'1'
import pymupdf
from src.tools.arabic_runtime import recognize
image = folder / 'arabic.png'
with pymupdf.open() as doc:
    page = doc.new_page(width=600, height=200)
    page.insert_htmlbox(page.rect, '<div dir="rtl" style="font-size:36px">التقرير السنوي للشركة<br>القوائم المالية للشركة</div>')
    page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(image)
entries = [dict(page=i, half=0, kind=kind, path=str(image)) for i, kind in enumerate(('cover','balance'))]
output = folder / 'result.json'
recognize(entries, output, Path('/app'), 60)
rows = json.loads(output.read_text())
assert len(rows) == 2
for row in rows:
    print('Arabic synthetic region', row['kind'], row['confidence'], flush=True)
    assert 'السنوي' in row['text'] and 'المالية' in row['text'] and row['confidence'] >= 65
"""


async def main():
    assert platform.machine() in ('aarch64', 'x86_64') and os.getuid() == 10001
    check_limits(snapshot(), sorted(p.name for p in Path('/sys/class/net').iterdir()))
    settings = Settings(_env_file=None, enable_embeddings=True, embedding_local_files_only=True)
    root = Path('/app')
    fetcher = SafeFetcher(settings)
    async with asyncio.timeout(150):
        await EmbeddingClient(settings).embed('Acme annual report 2022 English')
        print('Offline embedding passed', flush=True)
        failures = []
        for variant in ('runtime', 'arabic'):
            print('variant', variant, flush=True)
            if not await run_worker(settings, root, fetcher, variant):
                failures.append(variant)
        if failures:
            raise RuntimeError(f'Failed OCR variants: {failures}')


async def run_worker(settings, root, fetcher, variant):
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
                args = ('-m', 'src.runtime.probe_worker') if variant == 'runtime' else ('-c', ARABIC)
                child = await OwnedProcess.start(sys.executable, *args, directory,
                    capacity=gate, directory=directory, memory_mb=settings.parser_memory_mb,
                    cpu_seconds=settings.parser_cpu_seconds, stdout=None, cwd=root)
                child.process.stdin.write(b'1')
                await child.process.stdin.drain()
                child.process.stdin.close()
                await child.process.wait()
                print('OCR exit', child.process.returncode, 'limited', child.limited, flush=True)
                if child.limited or child.process.returncode:
                    return False
        finally:
            if child:
                await finish_cleanup(child.stop())
    print('PDF, English OCR and Arabic engine passed')
    return True


if __name__ == '__main__':
    asyncio.run(main())
