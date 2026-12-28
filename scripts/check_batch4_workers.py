"""Three bounded concurrent retained-PDF/browser cohorts with owned-file metrics."""
import asyncio
import argparse
import json
from pathlib import Path
import time
from unittest.mock import patch

from scripts.check_batch4_load import job_accounting, memory
from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.runtime.parser import verify_content
from src.runtime.processes import OwnedProcess
from src.runtime.limits import resources
from src.tools.fetcher import FetchedDocument
from src.tools.renderer import render_page
from tests.test_runtime_controls import process_alive


async def main(output=Path('.local/batch4-workers.json')):
    class Broker:
        settings = Settings(_env_file=None, exa_api_key='', groq_api_key='', supabase_url='',
                            supabase_publishable_key='', supabase_secret_key='')
        async def fetch(self, url, max_bytes=None):
            return FetchedDocument(url, b'<html><body>Controlled worker cohort</body></html>', 'text/html')
    broker = Broker()
    content = Path('.local/source-0-0.pdf').read_bytes()
    original = OwnedProcess.start
    owned, samples, rounds = [], [], []
    children, jobs = [], {}
    async def start(*args, **kwargs):
        child = await original(*args, **kwargs)
        owned.append((child.process.pid, Path(kwargs['directory'])))
        children.append(child)
        return child
    async def sample():
        while True:
            live = [(pid, folder) for pid, folder in owned if process_alive(pid)]
            rss = []
            for pid, _ in live:
                try:
                    rss.append(memory(pid)['rss'])
                except OSError:
                    pass  # Worker may exit between liveness and memory query.
            disk = 0
            for _, folder in owned:
                if folder.exists():
                    for file in folder.rglob('*'):
                        try:
                            if file.is_file():
                                disk += file.stat().st_size
                        except FileNotFoundError:
                            pass
            samples.append({'owned_leaders': len(live), 'leader_rss_sum': sum(rss), 'owned_temp_bytes': disk,
                            'api_harness_rss': memory()['rss'],
                            'owned_job_active_processes': sum(
                                entry['active_processes'] for child in children
                                if (entry := job_accounting(child)) is not None)})
            for index, child in enumerate(children):
                entry = job_accounting(child)
                if entry is not None:
                    jobs[index] = entry
            await asyncio.sleep(0.2)
    sampling = asyncio.create_task(sample())
    try:
        with patch.object(OwnedProcess, 'start', start):
            for index in range(3):
                started = time.monotonic()
                outputs = await asyncio.gather(
                    verify_content(broker, content, Company(name='Tullow Oil'),
                                   ReportRequest(company_query='Tullow Oil', period_end_year=2024), None),
                    verify_content(broker, content, Company(name='Tullow Oil'),
                                   ReportRequest(company_query='Tullow Oil', period_end_year=2024), None),
                    render_page('https://fixture.example/cohort', broker))
                assert all(output['complete_financial_statements'] for output in outputs[:2])
                assert all(not process_alive(pid) and not folder.exists() for pid, folder in owned)
                assert resources(broker).healthy
                rounds.append({'round': index + 1, 'seconds': time.monotonic() - started,
                               'remaining_owned_leaders': 0, 'remaining_owned_directories': 0})
    finally:
        sampling.cancel()
        try:
            await sampling
        except asyncio.CancelledError:
            pass
    result = {'rounds': rounds, 'samples': samples, 'pdf_bytes_per_parser': len(content),
              'last_sampled_jobs': jobs,
              'sampled_job_cpu_seconds': sum(row['cpu_seconds'] for row in jobs.values()),
              'max_single_job_peak_committed_bytes': max((row['peak_committed_bytes'] for row in jobs.values()), default=0),
              'boundary': 'Job CPU/process/committed-memory samples include descendants, but may miss final exit accounting. '
                          'RSS includes leaders only; committed memory is not RSS. No hosted capacity claim.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2))
    print(json.dumps({'rounds': rounds, 'samples': len(samples),
                      'peak_leader_rss_sum': max(s['leader_rss_sum'] for s in samples),
                      'peak_owned_temp_bytes': max(s['owned_temp_bytes'] for s in samples),
                      'peak_owned_job_active_processes': max(s['owned_job_active_processes'] for s in samples),
                      'sampled_job_cpu_seconds': result['sampled_job_cpu_seconds'],
                      'max_single_job_peak_committed_bytes': result['max_single_job_peak_committed_bytes']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('.local/batch4-workers.json'))
    asyncio.run(main(parser.parse_args().output))
