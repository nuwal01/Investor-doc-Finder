"""Inspect the actual files downloaded by browser controls, independently of result-card text."""
import hashlib
import json
import sys
from pathlib import Path

import pymupdf

suite, mode = (sys.argv[1:] + ['accuracy', 'cold'])[:2] if len(sys.argv) > 1 else ('accuracy', 'cold')
rows = []
for task_path in sorted(Path('.local').glob(f'{suite}-{mode}-[0-9].json')):
    task = json.loads(task_path.read_text(encoding='utf-8'))
    if not task.get('report'):
        continue
    report = task['report']
    path = task_path.with_suffix('.pdf')
    if not path.exists():
        continue
    content = path.read_bytes()
    assert hashlib.sha256(content).hexdigest() == report['sha256']
    with pymupdf.open(stream=content, filetype='pdf') as pdf:
        row = {'query': task['query'], 'url': report['pdf_url'], 'sha256': report['sha256'],
               'page_count': len(pdf), 'cover_text': pdf[0].get_text(), 'sections': {}}
        for name, section in report['evidence']['financial_sections'].items():
            index = section['page'] - 1
            row['sections'][name] = {'page': index + 1, 'text': pdf[index].get_text()[:2500]}
        for name, number in [('cover', 1), ('audit', report['evidence']['financial_sections']['audit_opinion']['page']),
                             ('balance', report['evidence']['financial_sections']['balance_sheet']['page'])]:
            pdf[number - 1].get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2), alpha=False).save(str(path.with_suffix('')) + f'-{name}.png')
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'sections'}, ensure_ascii=True), flush=True)
Path(f'.local/{suite}-{mode}-pdf-inspection.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
