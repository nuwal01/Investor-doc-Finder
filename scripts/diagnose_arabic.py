"""Independent local content diagnosis; never seeds application discovery."""
import json
from pathlib import Path

import pymupdf

from src.agent.parsing import parse_request
from src.agent.state import Company
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools import native_extraction
from src.tools.verifier import PdfVerifier

data = Path('.local/unfamiliar-reference-2.pdf').read_bytes()
with pymupdf.open(stream=data, filetype='pdf') as pdf:
    recovered, evidence = native_extraction.recover_arabic_regions(pdf)
native_extraction.recover_arabic_regions = lambda pdf: (recovered, evidence)
case = json.loads(Path('docs/evaluations/unfamiliar-2026-10-17.json').read_text(encoding='utf-8'))['cases'][2]
request = parse_request(case['query']).request
result = {'ocr': evidence, 'regions': [{'page': p+1, 'half': h, 'text': t} for (p, h), t in recovered.items()]}
try:
    result['verification'] = PdfVerifier(SafeFetcher(Settings()))._verify_content(data, Company(name=request.company_query), request)
except Exception as exc:
    result['error'] = str(exc)
Path('.local/arabic-final-diagnosis.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps({'error': result.get('error'), 'ocr': evidence}), flush=True)
