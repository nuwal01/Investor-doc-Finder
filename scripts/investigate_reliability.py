"""Live diagnostics only: retain observed provider/page/PDF evidence, never seed discovery."""
import asyncio
import json
import re
from dataclasses import asdict
from pathlib import Path

import pymupdf

from src.config.settings import Settings
from src.tools.exa import ExaClient
from src.tools.fetcher import SafeFetcher


async def main():
    settings = Settings()
    fetcher, search = SafeFetcher(settings), ExaClient(settings)
    slots = asyncio.Semaphore(3)
    rows = []

    async def fetch(name, url):
        async with slots:
            row = {'name': name, 'url': url}
            try:
                document = await fetcher.fetch(url)
                row.update(final_url=document.url, mime=document.content_type, bytes=len(document.content),
                           signature=document.content[:12].hex(), redirects=document.redirect_chain)
                if document.content.startswith(b'%PDF-'):
                    Path(f'.local/reliability-{name}.pdf').write_bytes(document.content)
                    with pymupdf.open(stream=document.content, filetype='pdf') as pdf:
                        row['pages'] = len(pdf)
                        text = '\n'.join(f'=== PAGE {i+1} ===\n{p.get_text()}' for i, p in enumerate(pdf))
                        Path(f'.local/reliability-{name}.txt').write_text(text, encoding='utf-8')
                        row['headings'] = [{'page': i+1, 'text': p.get_text()[:2000]} for i, p in enumerate(pdf)
                                           if re.search(r'(?im)^(?:consolidated |group )?(?:balance sheet|cash.?flow statement|statement of cash)', p.get_text())][:10]
                else:
                    Path(f'.local/reliability-{name}.body').write_bytes(document.content)
            except Exception as exc:
                row['error'] = str(exc)
            rows.append(row)
            print(json.dumps({k: v for k, v in row.items() if k != 'headings'}), flush=True)

    tasks = {name: json.loads(Path(file).read_text(encoding='utf-8')) for name, file in {
        'sage': '.local/additional-cold-1.json', 'next': '.local/unseen-cold-2.json',
        'tesco': '.local/unseen-cold-1.json', 'unilever': '.local/holdout-cold-0.json',
        'infosys': '.local/holdout-cold-1.json', 'microsoft': '.local/holdout-cold-2.json'}.items()}
    calls = []
    for name, task in tasks.items():
        if name in {'sage', 'next'}:
            url = next(row['url'] for row in task['verification_outcomes'] if 'annual-report' in row['url'])
        else:
            url = next(row['argument'] for row in task['completed_actions'] if row['kind'] == 'inspect')
        calls.append(fetch(name, url))
    await asyncio.gather(*calls)
    for name, query in [('siemens', 'Siemens annual report 2023 financial publications PDF official'),
                        ('tesco', 'Tesco annual report 2024 official PDF'),
                        ('unilever', 'Unilever annual report 2023 official PDF'),
                        ('infosys', 'Infosys annual report 2023 2024 official PDF'),
                        ('microsoft', 'Microsoft annual report 2023 official PDF download')]:
        hits = await search.search(query)
        row = {'name': name, 'query': query, 'hits': [asdict(hit) for hit in hits]}
        rows.append(row)
        print(json.dumps({'name': name, 'hits': [{'url': hit.url, 'title': hit.title} for hit in hits]}), flush=True)
    Path('.local/reliability-diagnosis.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    await search.close()
    await fetcher.close()


if __name__ == '__main__':
    asyncio.run(main())
