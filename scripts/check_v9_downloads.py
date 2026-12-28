"""Re-read actual acceptance downloads and compare independent reference bytes."""
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


def main():
    verifier = PdfVerifier(SafeFetcher(Settings()))
    independent = json.loads(Path('.local/unfamiliar-independent-baseline.json').read_text(encoding='utf-8'))
    references = {unquote(row['final_url']): row['sha256'] for row in independent['rows'] if row.get('sha256')}
    rows = []
    for suite in ['unfamiliar-v9', 'existing-v9', 'microsoft-v9-cover']:
        for path in sorted(Path('.local').glob(f'{suite}-cold-*.json')):
            task = json.loads(path.read_text(encoding='utf-8'))
            report = task.get('report')
            if not report:
                continue
            data = path.with_suffix('.pdf').read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            assert digest == report['sha256'], path
            context = report['evidence'].get('official_provenance', {}).get('link_context')
            evidence = verifier._verify_content(data, Company.model_validate(task['company']),
                ReportRequest.model_validate(task['interpreted_request']), context)
            expected = references.get(unquote(report['pdf_url']))
            if expected:
                assert expected == digest, path
            row = {'query': task['query'], 'sha256': digest, 'independent_reference_bytes_match': expected == digest if expected else None,
                'period': evidence['period'], 'scope': evidence['financial_statement_scope'],
                'sections': {key: value['page'] for key, value in evidence['financial_sections'].items()}}
            rows.append(row)
            print(json.dumps(row), flush=True)
    Path('.local/v9-downloaded-content.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
