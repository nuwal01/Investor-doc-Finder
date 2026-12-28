"""Offline capability checks using real parsers/browsers and synthetic input."""
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.runtime.limits import resources
from src.runtime.parser import verify_content
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory
from src.tools.errors import VerificationError
from src.tools.fetcher import FetchedDocument, SafeFetcher, validate_url
from src.tools.renderer import render_page


ARABIC_SHA256 = 'f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639'


def sample_pdf():
    import pymupdf
    prose = ('The company presents its annual financial statements to shareholders. '
             'Our board reviews the business performance and financial position during the year. '
             'Revenue increased as employees delivered reliable products to customers around the world. '
             'The independent auditors have reviewed the consolidated statements and the accompanying notes. ')
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 50), 'Acme Industries\nAnnual report 2022')
        page.insert_textbox(pymupdf.Rect(50, 120, 550, 750), prose * 6)
        for _ in range(20):
            page = pdf.new_page()
            page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), prose * 4)
        for title in ['Consolidated balance sheet', 'Consolidated income statement', 'Consolidated cash flow statement',
                      'Notes to the financial statements', 'Independent auditors report', 'Corporate governance']:
            page = pdf.new_page()
            text = title + '\n'
            if 'auditors' in title:
                text += ('We audited the consolidated financial statements of Acme Industries for 2022. '
                         'In our opinion they give a true and fair view.\n')
            text += '\n'.join(f'Assets liabilities receivables revenue profit tax operating investing financing cash {i} 2022 2021'
                              for i in range(15))
            if title.startswith('Notes'):
                text += '\n' + prose
            page.insert_textbox(pymupdf.Rect(40, 40, 570, 800), text, fontsize=9)
        return pdf.tobytes()


class BrowserProbe:
    def __init__(self, settings):
        self.settings = settings
        self.blocked_private = False
        self.rejected_write = True

    async def fetch(self, url, max_bytes=None):
        if '127.0.0.1' in url:
            self.blocked_private = True
        validate_url(url)
        if url == 'https://example.com/runtime':
            return FetchedDocument(url, b'''<script>
            fetch('https://127.0.0.1/private').catch(()=>{});
            fetch('https://example.com/write',{method:'POST'}).catch(()=>{});
            document.addEventListener('DOMContentLoaded',()=>{
                document.body.innerHTML='<a href="/annual.pdf">Annual Report 2022</a>';
            });</script>''', 'text/html')
        if url.endswith('/write'):
            self.rejected_write = False
        raise RuntimeError('Unexpected runtime probe resource')


class RuntimeDiagnostics:
    """Fixed, bounded stage timings; never accepts exception text or settings."""
    stages = frozenset({'platform', 'arabic_asset', 'pdf_valid', 'pdf_invalid',
                        'browser', 'ocr_worker_and_cleanup', 'embedding'})

    def __init__(self):
        self.current_stage = None
        self.started = None
        self.elapsed_ms = {}

    def finish(self):
        if self.started is not None:
            self.elapsed_ms[self.current_stage] = round((time.monotonic() - self.started) * 1000, 3)
            self.started = None

    def enter(self, stage):
        if stage not in self.stages:
            raise ValueError('Unknown runtime diagnostic stage')
        self.finish()
        self.current_stage = stage
        self.started = time.monotonic()


async def check_runtime(settings, require_linux=False, *, diagnostics=None):
    trace = diagnostics if diagnostics is not None else RuntimeDiagnostics()
    try:
        return await _check_runtime(settings, require_linux, trace)
    finally:
        # Cancellation and original exceptions propagate without wrapping.
        trace.finish()


async def _check_runtime(settings, require_linux, trace):
    trace.enter('platform')
    if require_linux and (sys.platform != 'linux' or os.geteuid() == 0):
        raise RuntimeError('Production requires a non-root Linux runtime.')
    trace.enter('arabic_asset')
    root = Path(__file__).resolve().parents[2]
    data = root / '.local/ocr-data/ara.traineddata.gz'
    if not data.is_file() or hashlib.sha256(data.read_bytes()).hexdigest() != ARABIC_SHA256:
        raise RuntimeError('Packaged Arabic OCR data is missing or invalid.')
    fetcher = SafeFetcher(settings)
    company = Company(name='Acme Industries')
    request = ReportRequest(company_query=company.name, period_end_year=2022)
    async with asyncio.timeout(150):
        trace.enter('pdf_valid')
        checked = await verify_content(fetcher, sample_pdf(), company, request, None)
        if not checked['complete_financial_statements'] or len(checked['navigation']) != 5:
            raise RuntimeError('PDF runtime probe failed.')
        trace.enter('pdf_invalid')
        try:
            await verify_content(fetcher, b'%PDF-invalid runtime sample', company, request, None)
        except VerificationError:
            pass
        else:
            raise RuntimeError('Malformed PDF runtime probe failed.')
        trace.enter('browser')
        broker = BrowserProbe(settings)
        html, _ = await render_page('https://example.com/runtime', broker)
        if b'/annual.pdf' not in html or not broker.blocked_private or not broker.rejected_write:
            raise RuntimeError('Browser broker runtime probe failed.')
        trace.enter('ocr_worker_and_cleanup')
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
        if settings.enable_embeddings:
            trace.enter('embedding')
            from src.models.embeddings import EmbeddingClient
            await EmbeddingClient(settings).embed('Acme annual report 2022 English')
    return {'platform': sys.platform, 'non_root_linux': sys.platform == 'linux' and os.geteuid() != 0,
        'synthetic_pdf_and_navigation': True, 'malformed_pdf_rejected': True,
        'real_chromium_fixture_broker': True, 'english_ocr': True, 'arabic_engine': True,
        'offline_embedding': bool(settings.enable_embeddings), 'live_provider_acceptance': False}
