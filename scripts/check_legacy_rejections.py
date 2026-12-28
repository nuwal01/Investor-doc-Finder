"""Re-fetch misclassified snapshot PDFs; never supply them to search discovery."""
import asyncio
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.document_identity import VERIFICATION_VERSION
from src.tools.errors import VerificationError
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


async def main():
    snapshot = json.loads(Path('.local/accuracy-catalogue-before.json').read_text(encoding='utf-8'))
    companies = {row['id']: row for row in snapshot['companies']}
    rows = [row for row in snapshot['reports'] if 'sustainability' in row['pdf_url'].lower()]
    results = []
    fetcher = SafeFetcher(Settings())
    try:
        for row in rows:
            company = Company.model_validate({key: value for key, value in companies[row['company_id']].items()
                                              if key in Company.model_fields})
            request = ReportRequest(company_query=company.name, period_end_year=row['evidence']['period_end_year'])
            result = {'url': row['pdf_url'], 'version': VERIFICATION_VERSION}
            try:
                await PdfVerifier(fetcher).verify(row['pdf_url'], company, request, row['source_page'])
            except VerificationError as exc:
                result.update(rejected=True, reason=str(exc))
                assert 'Wrong document type' in str(exc)
            else:
                raise AssertionError('Standalone sustainability PDF passed annual-report verification')
            results.append(result)
            print(json.dumps(result), flush=True)
    finally:
        await fetcher.close()
    assert len(results) >= 2
    Path('.local/accuracy-final-legacy-rejections.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    asyncio.run(main())
