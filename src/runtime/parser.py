"""Killable, bounded PDF verification preserving the existing content verifier."""
import asyncio
import json
import sys
from pathlib import Path

from src.runtime.limits import resources
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory
from src.tools.errors import ProviderError, VerificationError
from src.tools import diagnostics


async def verify_content(fetcher, content, company, request, link_context):
    settings = fetcher.settings
    if len(content) > settings.max_download_bytes:
        raise ProviderError('source_unavailable', 'The PDF exceeds the download size limit.')
    gate = resources(fetcher).parser
    async with gate.slot():
        async with owned_directory('idf-parser-', gate) as directory:
            folder = Path(directory)
            limits = {key: getattr(settings, key) for key in (
                'max_pdf_pages', 'max_pdf_text_chars', 'max_pdf_raw_text_chars',
                'parser_memory_mb', 'parser_cpu_seconds')}
            limits.update({key: getattr(settings, key, '') for key in
                           ('tesseract_executable', 'tesseract_data_dir')})
            (folder / 'document.pdf').write_bytes(content)
            (folder / 'request.json').write_text(json.dumps({'limits': limits,
                'company': company.model_dump(mode='json'), 'request': request.model_dump(mode='json'),
                'link_context': link_context}), encoding='utf-8')
            child = None
            try:
                async with asyncio.timeout(settings.parser_timeout_seconds):
                    child = await OwnedProcess.start(sys.executable, '-m', 'src.runtime.pdf_worker', directory,
                        capacity=gate, directory=directory, memory_mb=settings.parser_memory_mb,
                        cpu_seconds=settings.parser_cpu_seconds, stdout=asyncio.subprocess.DEVNULL,
                        cwd=Path(__file__).resolve().parents[2])
                    child.process.stdin.write(b'1')
                    await child.process.stdin.drain()
                    child.process.stdin.close()
                    await child.process.wait()
                    output = folder / 'result.json'
                    if child.limited or child.process.returncode or not output.is_file() or output.stat().st_size > 4 * 1024 * 1024:
                        raise ProviderError('source_unavailable', 'PDF processing failed or reached its resource limit.')
                    result = json.loads(output.read_text(encoding='utf-8'))
                    for event in result.get('timings', []):
                        if event['stage'] in {'pdf_parse_extract', 'financial_audit_verification'}:
                            diagnostics.record_duration(event['stage'], event['elapsed_ms'])
                    if 'verification_error' in result:
                        raise VerificationError(result['verification_error'])
                    if 'evidence' not in result:
                        raise ProviderError('source_unavailable', 'PDF processing failed or reached its resource limit.')
                    return result['evidence']
            except TimeoutError:
                raise ProviderError('source_unavailable', 'PDF processing reached its time limit.') from None
            finally:
                if child:
                    await finish_cleanup(child.stop())
