import asyncio
import json
import sys
from pathlib import Path

import pymupdf

from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher


async def main():
    task = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    rows = [r for r in task['verification_outcomes'] if sys.argv[2].casefold() in r['url'].casefold()]
    fetcher = SafeFetcher(Settings())
    try:
        document = await fetcher.fetch(rows[0]['url'])
        output = Path(sys.argv[3] if len(sys.argv) > 3 else '.local/holdout-candidate.pdf')
        output.write_bytes(document.content)
        with pymupdf.open(stream=document.content, filetype='pdf') as pdf:
            output.with_suffix('.txt').write_text('\n'.join(p.get_text() for p in pdf), encoding='utf-8')
            print(json.dumps({'url': document.url, 'pages': len(pdf), 'opening': [p.get_text()[:4500] for p in list(pdf)[:3]]}, ensure_ascii=True))
    finally:
        await fetcher.close()


if __name__ == '__main__':
    asyncio.run(main())
