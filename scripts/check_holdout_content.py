import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier

task = json.loads(Path('.local/additional-cold-2.json').read_text(encoding='utf-8'))
candidate = next(c for c in task['candidates'] if 'Siemens-Annual-Report-2023' in c['url'])
try:
    evidence = PdfVerifier(SafeFetcher(Settings()))._verify_content(Path('.local/holdout-candidate.pdf').read_bytes(),
        Company.model_validate(task['company']), ReportRequest.model_validate(task['interpreted_request']), candidate['link_context'])
    Path('.local/holdout-content-evidence.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(json.dumps(evidence, ensure_ascii=True))
except Exception as exc:
    print(json.dumps({'error': str(exc)}))
