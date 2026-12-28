import json
from pathlib import Path
from src.tools.financial_content import normalized, heading

for index in [2, 4]:
    pages = json.loads(Path(f'.local/unfamiliar-reference-{index}.pages.json').read_text(encoding='utf-8'))
    rows = []
    for number, raw in enumerate(pages, 1):
        text = normalized(raw)
        if any(term in text[:1800] for term in ['المركز', 'التدفقات', 'المراجع', 'ايضاحات', '財政状態計算書', '貸借対照表', '損益計算書', 'キャッシュ', '独立監査人']):
            rows.append({'page': number, 'opening': text[:1400], 'headings': {key: bool(heading(text, key)) for key in ['balance_sheet', 'income_statement', 'cash_flows', 'notes']}})
    Path(f'.local/native-{index}-headings.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(index, 'headings', [(r['page'], r['headings']) for r in rows[:20]])
