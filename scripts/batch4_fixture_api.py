"""Loopback-only acceptance app. No environment file, hosted stores or providers.

Run explicitly with uvicorn on 127.0.0.1; never use as the production entrypoint.
Auth transport and discovery/source bytes are fixtures; API routes are real.
"""
import asyncio
import hashlib

import httpx
import pymupdf

from src.agent.state import Company, Report, TaskStatus
from src.api.main import create_app
from src.api.services import Services
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue
from src.memory.personal import FixturePersonalStore

USER_A = '11111111-1111-4111-8111-111111111111'
USER_B = '22222222-2222-4222-8222-222222222222'


def create_fixture_app():
    settings = Settings(_env_file=None, mode='fixture', environment='development',
                        supabase_url='https://idf-fixture.supabase.co',
                        supabase_publishable_key='sb_publishable_browser_fixture',
                        supabase_secret_key='', exa_api_key='', groq_api_key='',
                        enable_embeddings=False, cors_origins=['http://127.0.0.1:4175'])
    with pymupdf.open() as document:
        for number in range(3):
            document.new_page().insert_text((72, 72), f'Acceptance fixture page {number + 1}')
        pdf = document.tobytes()
    company = Company(name='Acme Corporation')
    report = Report(company_id=company.id, company_name=company.name,
                    period='FY 2022', period_end_year=2022, language='en',
                    pdf_url='https://acme.example/annual.pdf', sha256=hashlib.sha256(pdf).hexdigest(),
                    evidence={'verification_version': 'idf-pdf-v9', 'detected_document_type': 'annual_report',
                              'full_report': True, 'complete_financial_statements': True,
                              'financial_statement_scope': 'consolidated', 'fixture': True,
                              'evidence_schema_version': 'idf-evidence-v1',
                              'navigation': {'balance_sheet': {'physical_page': 2, 'physical_pages': [2],
                                  'physical_range': [2, 2], 'printed_labels': {'2': 'i'},
                                  'basis': 'consolidated', 'title': 'Fixture balance sheet',
                                  'range_complete': False}}})
    catalogue = MemoryCatalogue([company], [report])

    class Agent:
        async def run(self, query, task):
            task.note('Checking controlled fixture source.')
            await asyncio.sleep(20 if 'slow' in query else 0.3)
            if 'unavailable' in query:
                task.finish(TaskStatus.SOURCE_UNAVAILABLE, 'The fixture source is unavailable.')
            else:
                task.report = report
                task.finish(TaskStatus.COMPLETED, 'Synthetic integration fixture; not financial verification.')
            return task

    class Fetcher:
        async def fetch(self, url):
            from types import SimpleNamespace
            return SimpleNamespace(content=pdf)

    def auth(request):
        # Explicit exact fixture tokens; never accept arbitrary JWT claims.
        token = request.headers.get('authorization', '').removeprefix('Bearer ')
        owner = {USER_A: USER_A, USER_B: USER_B}.get(token)
        return httpx.Response(200, json={'id': owner, 'is_anonymous': False}) if owner else httpx.Response(401)

    client = httpx.AsyncClient(transport=httpx.MockTransport(auth))
    class Feedback:
        async def own(self, user, report_id):
            return []

    services = Services(settings, catalogue, FixturePersonalStore(catalogue), Agent(), Fetcher(), client,
                        mode='fixture', resources=[client], feedback=Feedback())
    return create_app(settings, services)
