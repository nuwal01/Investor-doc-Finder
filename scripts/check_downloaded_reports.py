"""Reclassify browser downloads after policy changes, without bypassing discovery."""
import hashlib
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier

results = []
for suite in ('accuracy', 'additional', 'unseen', 'holdout'):
    for path in sorted(Path('.local').glob(f'{suite}-cold-[0-9].json')):
        task = json.loads(path.read_text(encoding='utf-8'))
        if not task.get('report'):
            continue
        report = task['report']
        data = path.with_suffix('.pdf').read_bytes()
        assert hashlib.sha256(data).hexdigest() == report['sha256']
        context = report['evidence'].get('official_provenance', {}).get('link_context')
        evidence = PdfVerifier(SafeFetcher(Settings()))._verify_content(data, Company.model_validate(task['company']),
            ReportRequest.model_validate(task['interpreted_request']), context)
        row = {'query': task['query'], 'sections': {key: value['page'] for key, value in evidence['financial_sections'].items()},
               'period': evidence['period'], 'title': evidence['detected_document_title']}
        results.append(row)
        print(json.dumps(row), flush=True)
Path('.local/accuracy-final-downloaded-content.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
