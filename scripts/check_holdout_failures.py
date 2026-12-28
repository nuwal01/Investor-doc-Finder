"""Diagnose URLs observed in browser holdout tasks; never feed answers into discovery."""
import asyncio
import json
from pathlib import Path

from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher


async def main():
    fetcher = SafeFetcher(Settings())
    results = []
    try:
        for path in sorted(Path('.local').glob('holdout-cold-*.json')):
            task = json.loads(path.read_text(encoding='utf-8'))
            for action in [a for a in task['completed_actions'] if a['kind'] == 'inspect' and a['status'] == 'source_unavailable'][:2]:
                row = {'query': task['query'], 'url': action['argument']}
                try:
                    document = await fetcher.fetch(action['argument'], max_bytes=fetcher.settings.max_page_bytes)
                    row.update(mime=document.content_type, bytes=len(document.content))
                except Exception as exc:
                    row['reason'] = str(exc)
                results.append(row)
                print(json.dumps(row), flush=True)
    finally:
        await fetcher.close()
    Path('.local/holdout-source-failures.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    asyncio.run(main())
