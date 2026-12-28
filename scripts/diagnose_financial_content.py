"""Local PDF diagnostic; no network, catalogue or provider mutations."""
import json
import sys
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.verifier import PdfVerifier


def main():
    class Offline:
        settings = Settings()
        async def fetch(self, *args, **kwargs):
            raise AssertionError('No network')
    verifier = PdfVerifier(Offline())
    rows = []
    for suite in ('accuracy', 'additional', 'unseen', 'holdout'):
        for path in sorted(Path('.local').glob(f'{suite}-cold-[0-9].json')):
            task = json.loads(path.read_text(encoding='utf-8'))
            if not task.get('report'):
                continue
            row = {'query': task['query']}
            def trace(frame, event, arg):
                if frame.f_code.co_name == 'financial_sections' and event == 'return':
                    row['candidates'] = frame.f_locals.get('candidates')
                return trace
            sys.settrace(trace)
            try:
                row['evidence'] = verifier._verify_content(path.with_suffix('.pdf').read_bytes(),
                    Company.model_validate(task['company']), ReportRequest.model_validate(task['interpreted_request']),
                    task['report']['evidence'].get('official_provenance', {}).get('link_context'))
            except Exception as exc:
                row['error'] = str(exc)
            finally:
                sys.settrace(None)
            rows.append(row)
            print(json.dumps({'query': row['query'], 'error': row.get('error'), 'scope': row.get('evidence', {}).get('financial_statement_scope'),
                'candidates': {k: [(v['page'],v.get('scope')) for v in vs] for k,vs in row.get('candidates',{}).items()}}), flush=True)
    Path('.local/financial-content-diagnosis.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
