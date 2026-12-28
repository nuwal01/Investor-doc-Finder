import json
import re
from pathlib import Path
import pymupdf

for name in ['tesco-direct', 'infosys-direct']:
    rows = []
    with pymupdf.open(f'.local/reliability-{name}.pdf') as pdf:
        Path(f'.local/reliability-{name}.txt').write_text('\n'.join(f'=== PAGE {i+1} ===\n{page.get_text()}' for i, page in enumerate(pdf)), encoding='utf-8')
        for i, page in enumerate(pdf):
            text = '\n'.join(block[4] for block in page.get_text('blocks', sort=True) if block[6] == 0)
            if re.search(r'(?im)^(?:consolidated\s+)?(?:balance sheet|notes |independent.*auditor)', text):
                rows.append({'page': i+1, 'text': text[:2500]})
        Path(f'.local/reliability-{name}-layouts.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        print(json.dumps({'name': name, 'matches': rows[:7]}), flush=True)
