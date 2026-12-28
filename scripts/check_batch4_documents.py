"""Recheck retained PDFs with the current bounded parser; zero source/provider calls."""
import asyncio
import hashlib
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.runtime.parser import verify_content
from src.tools.fetcher import SafeFetcher
from src.tools.errors import VerificationError


async def main():
    settings = Settings(_env_file=None, exa_api_key='', groq_api_key='', supabase_url='',
                        supabase_secret_key='', supabase_publishable_key='', enable_embeddings=False)
    fetcher = SafeFetcher(settings)
    cases = [(f'source-{i}-0.pdf', Company(name=name), ReportRequest(company_query=name, period_end_year=year))
             for i, name, year in [(0, 'Tullow Oil', 2024), (1, 'Hermès International', 2022), (2, 'Hikma', 2022)]]
    cases += [('krishana-discovered.pdf', Company(name='Krishana Phoschem Limited'),
               ReportRequest(company_query='Krishana Phoschem Limited', period_end_year=2024)),
              ('international-limak-connection-probe.pdf', Company(name='Limak Çimento'),
               ReportRequest(company_query='Limak Çimento', period_end_year=2024))]
    for suite, index in [('international-warm-final', 0), ('international-warm-final', 1),
                         ('international-turkcell-delivery-retry', 5), ('international-warm-final', 7)]:
        path = Path(f'.local/{suite}-warm-{index}.json')
        if path.exists():
            task = json.loads(path.read_text(encoding='utf-8'))
            cases.append((f'{suite}-warm-{index}.pdf', Company.model_validate(task['company']),
                          ReportRequest.model_validate(task['interpreted_request'])))
    results = []
    try:
        for name, company, request in cases:
            path = Path('.local') / name
            row = {'file': name, 'company': company.name, 'requested_year': request.period_end_year}
            if not path.exists():
                row['status'] = 'BLOCKED: retained PDF missing'
            else:
                data = path.read_bytes()
                row['sha256'] = hashlib.sha256(data).hexdigest()
                try:
                    evidence = await verify_content(fetcher, data, company, request, None)
                    row.update(status='verified_content', language=evidence['language'],
                               period=evidence['period'], complete=evidence['complete_financial_statements'])
                except VerificationError:
                    row['status'] = 'rejected_content'
                except Exception as exc:
                    row.update(status='failed', error_type=type(exc).__name__)
            results.append(row)
            Path('.local/batch4-documents-progress.json').write_text(json.dumps(results, indent=2, ensure_ascii=True))
    finally:
        await fetcher.close()
    Path('.local/batch4-documents.json').write_text(json.dumps(results, indent=2, ensure_ascii=True))
    print(json.dumps(results, ensure_ascii=True))


if __name__ == '__main__':
    asyncio.run(main())
