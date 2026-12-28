"""Independent evaluation evidence only; references never enter discovery or the catalogue."""
import asyncio
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import pymupdf

from src.config.settings import Settings
from src.tools.exa import ExaClient
from src.tools.fetcher import SafeFetcher


async def main():
    fixture = Path('docs/evaluations/unfamiliar-2026-10-17.json')
    evaluation = json.loads(fixture.read_text(encoding='utf-8'))
    rows = []
    fetcher, search = SafeFetcher(Settings()), ExaClient(Settings())
    references = [(str(i), item['reference']) for i, item in enumerate(evaluation['cases'])]
    references.append(('stale', 'https://www.mbapl.com/wp-content/uploads/2024/08/MBAPL-Annual-Report-23-24-min.pdf'))
    for name, url in references:
        row = {'id': name, 'requested_url': url}
        try:
            doc = await fetcher.fetch(url)
            row.update(final_url=doc.url, mime=doc.content_type, bytes=len(doc.content), redirects=doc.redirect_chain,
                       sha256=hashlib.sha256(doc.content).hexdigest(), signature=doc.content[:12].hex())
            if doc.content.startswith(b'%PDF-'):
                Path(f'.local/unfamiliar-reference-{name}.pdf').write_bytes(doc.content)
                with pymupdf.open(stream=doc.content, filetype='pdf') as pdf:
                    row.update(pages=len(pdf), metadata=pdf.metadata)
                    pages = ['\n'.join(b[4] for b in p.get_text('blocks', sort=True) if b[6] == 0) for p in pdf]
                    Path(f'.local/unfamiliar-reference-{name}.pages.json').write_text(json.dumps(pages, ensure_ascii=False), encoding='utf-8')
                    row['opening'] = pages[:3]
            else:
                Path(f'.local/unfamiliar-reference-{name}.html').write_bytes(doc.content)
        except Exception as exc:
            row.update(error=str(exc))
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'opening'}, ensure_ascii=True), flush=True)
    baseline = json.loads(Path('.local/unfamiliar-v7-cold-0.json').read_text(encoding='utf-8'))
    for action in baseline['completed_actions']:
        if action['kind'] == 'search':
            hits = await search.search(action['argument'])
            rows.append({'query': action['argument'], 'hits': [asdict(hit) for hit in hits]})
    Path('.local/unfamiliar-independent-baseline.json').write_text(json.dumps({
        'fixture_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
        'diagnostic_exa_calls': search.calls, 'rows': rows}, indent=2, ensure_ascii=False), encoding='utf-8')
    await fetcher.close()
    await search.close()


if __name__ == '__main__':
    asyncio.run(main())
