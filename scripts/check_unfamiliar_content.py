"""Recheck independently obtained bytes; this does not seed live discovery."""
import json
from pathlib import Path

from src.agent.parsing import parse_request
from src.agent.state import Company
from src.config.settings import Settings
from src.tools.verifier import PdfVerifier


def main():
    class Offline:
        settings = Settings()
        async def fetch(self, *args, **kwargs):
            raise AssertionError('Offline content inspection must not fetch')
    verifier = PdfVerifier(Offline())
    rows = []
    cases = json.loads(Path('docs/evaluations/unfamiliar-2026-10-17.json').read_text(encoding='utf-8'))['cases']
    for index, case in enumerate(cases):
        request = parse_request(case['query']).request
        row = {'query': case['query'], 'request': request.model_dump()}
        try:
            row['evidence'] = verifier._verify_content(Path(f'.local/unfamiliar-reference-{index}.pdf').read_bytes(),
                Company(name=request.company_query), request)
        except Exception as exc:
            row['error'] = str(exc)
        rows.append(row)
        print(json.dumps({'index': index, 'error': row.get('error'), 'scope': row.get('evidence', {}).get('financial_statement_scope')}), flush=True)
    Path('.local/unfamiliar-content-current.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
