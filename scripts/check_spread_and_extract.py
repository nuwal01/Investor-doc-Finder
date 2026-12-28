"""Inspect downloaded full/spread and extract artifacts; no discovery inputs are changed."""
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier

task = json.loads(Path('.local/additional-cold-0.json').read_text(encoding='utf-8'))
verifier = PdfVerifier(SafeFetcher(Settings()))
rows = []
for path in ['.local/diageo-full.pdf', '.local/diageo-extract-rejected.pdf']:
    try:
        evidence = verifier._verify_content(Path(path).read_bytes(), Company.model_validate(task['company']),
                                           ReportRequest.model_validate(task['interpreted_request']))
        rows.append({'file': path, 'accepted': True, 'evidence': evidence})
    except Exception as exc:
        rows.append({'file': path, 'accepted': False, 'reason': str(exc)})
Path('.local/accuracy-spread-extract.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
print(json.dumps([{k: v for k, v in r.items() if k != 'evidence'} for r in rows]))
