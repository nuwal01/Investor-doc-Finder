"""Re-read the final live browser downloads; never seed discovery."""
import hashlib
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


def main():
    verifier = PdfVerifier(SafeFetcher(Settings()))
    rows = []
    for path in sorted(Path('.local').glob('language-final-*-cold-*.json')):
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
        row = {'query': task['query'], 'sha256': digest, 'period': evidence['period'],
            'scope': evidence['financial_statement_scope'],
            'sections': {key: value['page'] for key, value in evidence['financial_sections'].items()}}
        rows.append(row)
        print(json.dumps(row), flush=True)
    Path('.local/language-downloaded-content.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
