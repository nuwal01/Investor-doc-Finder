"""Read-only live transport probe; no catalogue or provider writes."""
import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path

from src.config.settings import Settings
from src.tools import diagnostics
from src.tools.fetcher import SafeFetcher, begin_page_reads, end_page_reads


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('--output', required=True)
    parser.add_argument('--samples', type=int, default=3)
    args = parser.parse_args()
    fetcher = SafeFetcher(Settings())
    results = []
    for index in range(args.samples):
        events = []
        trace = diagnostics.bind(events)
        scope = begin_page_reads()
        started = time.perf_counter()
        row = {'sample': index + 1, 'condition': 'new task scope, sequential direct retrieval'}
        try:
            document = await fetcher.fetch(args.url)
            row.update(status='completed', bytes=len(document.content),
                       sha256=hashlib.sha256(document.content).hexdigest(),
                       redirects=[diagnostics.safe_url(url) for url in document.redirect_chain])
            row['first_fetch_ms'] = round((time.perf_counter() - started) * 1000, 2)
            reuse_started = time.perf_counter()
            repeated = await fetcher.fetch(args.url)
            row.update(repeated_fetch_ms=round((time.perf_counter() - reuse_started) * 1000, 2),
                       repeat_bytes_equal=repeated.content == document.content)
        except Exception as exc:
            row.update(status=getattr(exc, 'code', 'failed'), reason=getattr(exc, 'reason_code', type(exc).__name__))
        finally:
            row.update(elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
                       events=events, stages=diagnostics.summary(events))
            end_page_reads(scope)
            diagnostics.reset(trace)
        results.append(row)
        Path(args.output).write_text(json.dumps(results, indent=2), encoding='utf-8')
        print(json.dumps({k: v for k, v in row.items() if k not in {'events', 'stages'}}), flush=True)
    await fetcher.close()


if __name__ == '__main__':
    asyncio.run(main())
