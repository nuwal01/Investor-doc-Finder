"""Live providers with empty, process-local catalogue; never writes hosted data."""
import argparse
import asyncio
import json
import re
import time
from pathlib import Path

from src.agent.factory import build_agent
from src.agent.state import Task
from src.config.settings import Settings
from src.memory.catalogue import MemoryCatalogue


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query')
    parser.add_argument('--prefix', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9-]+', args.prefix):
        parser.error('Use a lowercase artifact prefix')
    catalogue = MemoryCatalogue()
    agent = build_agent(Settings(), catalogue)
    try:
        for mode in ['empty_catalogue', 'identical_retry', 'subsequent_lookup', 'fresh_sources']:
            task = Task(query=args.query, bypass_report_cache=mode == 'fresh_sources')
            initial = {'companies': len(catalogue.companies), 'reports': len(catalogue.reports)}
            started = time.perf_counter()
            result = await agent.run(args.query, task)
            elapsed = round((time.perf_counter() - started) * 1000)
            artifact = {'mode': mode, 'catalogue': 'isolated_process_memory', 'initial_counts': initial,
                        'elapsed_ms': elapsed, 'task': result.model_dump(mode='json')}
            Path(f'.local/{args.prefix}-{mode}.json').write_text(json.dumps(artifact, indent=2), encoding='utf-8')
            print(json.dumps({'mode': mode, 'id': task.id, 'elapsed_ms': elapsed,
                              'status': task.status, 'cache_hit': task.cache_hit,
                              'provider_usage': task.provider_usage}), flush=True)
    finally:
        for resource in [agent.verifier, agent.search, agent.groq]:
            if resource:
                await resource.close()


if __name__ == '__main__':
    asyncio.run(main())
