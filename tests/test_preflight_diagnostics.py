"""Offline injected failures: evidence attribution, not runtime acceptance."""
import asyncio
import hashlib
import json

import pytest

from src.config.settings import Settings
from src.runtime import preflight
from src.tools.errors import ProviderError, VerificationError


@pytest.fixture
def probe(monkeypatch, tmp_path):
    monkeypatch.setattr(preflight, '__file__', str(tmp_path / 'src/runtime/preflight.py'))
    asset = tmp_path / '.local/ocr-data/ara.traineddata.gz'
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b'fixture')
    monkeypatch.setattr(preflight, 'ARABIC_SHA256', hashlib.sha256(b'fixture').hexdigest())
    monkeypatch.setattr(preflight, 'sample_pdf', lambda: b'valid-fixture')

    async def verify(fetcher, content, *args):
        if content != b'valid-fixture':
            raise VerificationError('fixture rejected')
        return {'complete_financial_statements': True, 'navigation': list(range(5))}

    monkeypatch.setattr(preflight, 'verify_content', verify)
    return Settings(_env_file=None, exa_api_key='', groq_api_key='', supabase_url='',
                    supabase_publishable_key='', supabase_secret_key=''), asset


@pytest.mark.parametrize('stage', ['pdf_valid', 'browser'])
async def test_failure_identifies_stage_and_preserves_original_exception(probe, monkeypatch, stage):
    settings, _ = probe
    error = ProviderError('source_unavailable', 'private fixture detail must not be recorded')

    async def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(preflight, 'verify_content' if stage == 'pdf_valid' else 'render_page', fail)
    trace = preflight.RuntimeDiagnostics()
    with pytest.raises(ProviderError) as caught:
        await preflight.check_runtime(settings, diagnostics=trace)
    assert caught.value is error
    assert trace.current_stage == stage and trace.started is None
    assert trace.elapsed_ms[stage] >= 0
    assert set(trace.elapsed_ms) <= trace.stages
    assert 'private fixture detail' not in json.dumps(trace.elapsed_ms)
    assert 'ocr_worker_and_cleanup' not in trace.elapsed_ms


async def test_cancellation_propagates_and_finishes_stage(probe, monkeypatch):
    settings, _ = probe
    entered = asyncio.Event()

    async def blocked(*args):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(preflight, 'verify_content', blocked)
    trace = preflight.RuntimeDiagnostics()
    task = asyncio.create_task(preflight.check_runtime(settings, diagnostics=trace))
    await asyncio.wait_for(entered.wait(), 1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert trace.current_stage == 'pdf_valid' and trace.started is None
    assert trace.elapsed_ms['pdf_valid'] >= 0


@pytest.mark.parametrize('stage', ['platform', 'arabic_asset'])
async def test_early_prerequisite_failure_is_attributed(probe, monkeypatch, stage):
    settings, asset = probe
    monkeypatch.setattr(preflight.sys, 'platform', 'win32')
    if stage == 'arabic_asset':
        asset.unlink()
    trace = preflight.RuntimeDiagnostics()
    with pytest.raises(RuntimeError):
        await preflight.check_runtime(settings, require_linux=stage == 'platform', diagnostics=trace)
    assert trace.current_stage == stage and trace.started is None
    assert 'pdf_valid' not in trace.elapsed_ms


async def test_cli_failure_reports_stage_without_raw_exception(probe, monkeypatch, capsys):
    from scripts import check_production_runtime as cli
    settings, _ = probe
    monkeypatch.setattr(cli, 'Settings', lambda **kwargs: settings)
    monkeypatch.setattr(cli.sys, 'argv', ['check_production_runtime'])

    async def fail(*args, **kwargs):
        raise ProviderError('source_unavailable', 'private-token-fixture')

    monkeypatch.setattr(preflight, 'render_page', fail)
    assert await cli.main() == 1
    output = capsys.readouterr().out
    data = json.loads(output)
    assert data['failure_stage'] == 'browser'
    assert data['failure_type'] == 'ProviderError'
    assert data['stage_elapsed_ms']['browser'] >= 0
    assert 'private-token-fixture' not in output
