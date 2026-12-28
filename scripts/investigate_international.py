"""Probe an already discovered candidate; never seed it into discovery or the catalogue."""
import argparse
import asyncio
import json
import re
from pathlib import Path

import pymupdf

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools import diagnostics
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier
from src.tools.errors import ProviderError, VerificationError


async def main(args):
    task = json.loads(Path(args.task).read_text(encoding='utf-8'))
    task = task.get('task', task)
    request = ReportRequest.model_validate(task['interpreted_request'])
    candidate = next(row for row in task['candidates'] if re.search(args.match, row['url'], re.I))
    company = Company.model_validate(task['company']) if task['company'] else Company(name=request.company_query)
    documents = {}

    class ProbeFetcher(SafeFetcher):
        async def fetch(self, url, max_bytes=None):
            document = await super().fetch(url, max_bytes)
            if document.content.startswith(b'%PDF-'):
                documents[document.url] = document
            return document

    fetcher = ProbeFetcher(Settings())
    events = []
    token = diagnostics.bind(events)
    result = {'kind': 'live candidate probe, not discovery or catalogue write', 'query': task['query'],
              'url': candidate['url'], 'provider_calls': 0, 'diagnostics': events}
    try:
        checked = await PdfVerifier(fetcher).verify(candidate['url'], company, request,
            source_page=(candidate.get('link_context') or {}).get('source_page'))
        result.update(verified=True, evidence=checked.evidence, sha256=checked.sha256)
    except (ProviderError, VerificationError) as exc:
        result.update(verified=False, reason=str(exc), reason_code=getattr(exc, 'reason_code', exc.code),
                      transport_error=type(exc.__cause__).__name__ if exc.__cause__ else None)
    finally:
        diagnostics.reset(token)
        await fetcher.close()
    for document in documents.values():
        Path(f'.local/{args.label}.pdf').write_bytes(document.content)
        with pymupdf.open(stream=document.content, filetype='pdf') as pdf:
            pages = [page.get_text(sort=True) for page in pdf]
            Path(f'.local/{args.label}.pages.json').write_text(json.dumps(pages, ensure_ascii=False), encoding='utf-8')
            result.update(pages=len(pdf), cover=pages[:2])
    Path(f'.local/{args.label}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in {'diagnostics', 'evidence', 'cover'}}, ensure_ascii=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task')
    parser.add_argument('--match', required=True)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9-]+', args.label):
        parser.error('Use a simple local evidence label.')
    asyncio.run(main(args))
