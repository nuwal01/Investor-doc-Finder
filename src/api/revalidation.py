"""Serial durable revalidation with no discovery, embedding, or model calls."""
import asyncio
import logging
from uuid import uuid4

from src.agent.state import ReportRequest, utcnow
from src.memory.feedback import fingerprint
from src.tools.errors import ProviderError, VerificationError
from src.tools.document_identity import current_verification

logger = logging.getLogger(__name__)


class RevalidationWorker:
    def __init__(self, store, catalogue, verifier):
        self.store, self.catalogue, self.verifier = store, catalogue, verifier
        self.owner = str(uuid4())
        self.task = None
        self.wake = asyncio.Event()

    def start(self):
        self.task = asyncio.create_task(self._loop())

    async def close(self):
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)

    async def _loop(self):
        while True:
            try:
                worked = await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.warning('Report revalidation queue is temporarily unavailable.')
                worked = False
            if not worked:
                self.wake.clear()
                try:
                    await asyncio.wait_for(self.wake.wait(), timeout=30)
                except TimeoutError:
                    pass

    async def run_once(self):
        job = await self.store.claim(self.owner)
        if not job:
            return False
        outcome, detail = 'needs_review', 'Trusted revalidation could not finish.'
        try:
            async with asyncio.timeout(120):
                outcome, detail = await self._verify(job)
        except (ProviderError, TimeoutError):
            outcome = 'queued' if job['attempts'] < 3 else 'source_unavailable'
            detail = 'The source is unavailable; no verification decision was changed.'
        except VerificationError as exc:
            fetch = getattr(exc, 'fetch_response', {})
            if fetch.get('pdf_signature') is True:
                original = await self.catalogue.get_report(job['report_id'])
                if original and fingerprint(original) == job['fingerprint']:
                    changed = await self.store.replace_evidence(original, {
                        'evidence': {**original.evidence, 'quarantined': True,
                            'quarantine_reason': str(exc)[:800]},
                        'verified_at': '1970-01-01T00:00:00+00:00'})
                    outcome = 'quarantined' if changed else 'needs_review'
                    detail = 'Fetched PDF failed trusted content verification: ' + str(exc)[:800]
            else:
                outcome = 'source_unavailable'
                detail = 'The original PDF or its official provenance could not be re-established.'
        except asyncio.CancelledError:
            raise
        except Exception:
            detail = 'Revalidation needs operator review; no catalogue decision was changed.'
        await self.store.finish(job, self.owner, outcome, detail)
        return True

    async def _verify(self, job):
        report = await self.catalogue.get_report(job['report_id'])
        if not report or fingerprint(report) != job['fingerprint']:
            return 'needs_review', 'The report changed after this request was queued.'
        company = await self.store.company(report.company_id)
        if not company:
            return 'needs_review', 'Canonical issuer identity is unavailable.'
        scope = report.evidence.get('financial_statement_scope')
        request = ReportRequest(company_query=company.name, period_end_year=report.period_end_year,
            period_start_year=report.evidence.get('period_start_year'), language=report.language,
            financial_scope=scope if scope in {'consolidated', 'standalone'} else 'prefer_consolidated')
        checked = await self.verifier.verify(report.pdf_url, company, request, source_page=report.source_page)
        if not current_verification(checked.evidence):
            return 'needs_review', 'The verifier did not establish a complete annual report.'
        if checked.period != report.period:
            return 'needs_review', 'Actual period label changed; operator review is required.'
        updated = {'pdf_url': checked.url, 'evidence': checked.evidence,
                   'sha256': checked.sha256, 'verified_at': utcnow().isoformat()}
        if not await self.store.replace_evidence(report, updated):
            return 'needs_review', 'Another verification updated this report concurrently.'
        corrected = checked.sha256 != report.sha256 or checked.url != report.pdf_url or report.evidence.get('quarantined')
        return ('corrected' if corrected else 'verified',
                'Issuer, period, language, complete financial statements, substantive notes and audit reverified.')
