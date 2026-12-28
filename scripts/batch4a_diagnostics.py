"""Opt-in pytest observation of unchanged fixture execution; no payloads/URLs."""
import json
import os
from pathlib import Path
import time

import pytest


@pytest.fixture(autouse=True)
def timing_observer(monkeypatch, request):
    from src.agent.controller import Agent
    from src.runtime.processes import OwnedProcess
    rows = []
    original_run, original_start, original_stop = Agent.run, OwnedProcess.start, OwnedProcess.stop

    async def run(self, *args, **kwargs):
        result = await original_run(self, *args, **kwargs)
        rows.append({'kind': 'agent', 'budget_seconds': self.settings.max_elapsed_seconds,
                     'status': result.status.value, 'stages': result.stage_summary,
                     'actions': [{'kind': row['kind'], 'elapsed_ms': row.get('elapsed_ms')}
                                 for row in result.completed_actions]})
        return result

    async def start(*args, **kwargs):
        begin = time.perf_counter()
        child = await original_start(*args, **kwargs)
        rows.append({'kind': 'worker_start', 'seconds': time.perf_counter()-begin})
        return child

    async def stop(self, *args, **kwargs):
        begin = time.perf_counter()
        try:
            return await original_stop(self, *args, **kwargs)
        finally:
            rows.append({'kind': 'worker_stop', 'seconds': time.perf_counter()-begin})

    monkeypatch.setattr(Agent, 'run', run)
    monkeypatch.setattr(OwnedProcess, 'start', start)
    monkeypatch.setattr(OwnedProcess, 'stop', stop)
    yield
    path = Path(os.environ['IDF_DIAGNOSTIC_OUTPUT'])
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps({'test': request.node.nodeid, 'observations': rows})+'\n')
