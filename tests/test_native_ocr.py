"""Native OCR dispatch/failure contracts; mocked recognition is not engine accuracy."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pymupdf
import pytest

from src.tools import ocr


@pytest.fixture
def scan():
    with pymupdf.open() as source:
        page = source.new_page(width=700, height=250)
        page.insert_text((40, 90), 'Acme Annual Report 2022', fontsize=32)
        image = page.get_pixmap().tobytes('png')
    with pymupdf.open() as document:
        for _ in range(2):
            page = document.new_page(width=700, height=250)
            page.insert_image(page.rect, stream=image)
        yield document


def native(monkeypatch):
    monkeypatch.setattr(ocr.shutil, 'which', lambda name: 'approved-tesseract.exe')


def test_native_preferred_without_powershell_and_physical_pages_preserved(monkeypatch, scan):
    native(monkeypatch)
    seen = []
    def run(command, **kwargs):
        assert command[0] == 'approved-tesseract.exe'
        assert command[2:] == ['stdout', '-l', 'eng', '--oem', '1']
        assert 0 < kwargs['timeout'] <= 11 and not kwargs.get('shell')
        with pymupdf.open(command[1]) as rendered:
            assert max(rendered[0].rect.width, rendered[0].rect.height) <= 2400
        seen.append(Path(command[1]).parent)
        return SimpleNamespace(stdout='Acme Annual Report 2022 — Café; £1,234.50!'.encode())
    monkeypatch.setattr(ocr.subprocess, 'run', run)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert 'Café; £1,234.50!' in recovered[0]
    assert evidence['method'] == 'Tesseract'
    assert evidence['pages'] == [1, 2] and not evidence['unresolved_pages']
    assert all(not folder.exists() for folder in seen)


@pytest.mark.parametrize('failure', ['missing_executable', 'missing_language', 'corrupt_language',
                                    'startup', 'timeout', 'empty', 'invalid_utf8', 'oversized'])
def test_native_failure_is_unavailable_and_cleans_images(monkeypatch, scan, failure):
    native(monkeypatch)
    folders = []
    def run(command, **kwargs):
        folders.append(Path(command[1]).parent)
        if failure == 'missing_executable':
            raise FileNotFoundError('fixture')
        if failure in {'missing_language', 'corrupt_language', 'startup'}:
            raise subprocess.CalledProcessError(1, command)
        if failure == 'timeout':
            raise subprocess.TimeoutExpired(command, kwargs['timeout'])
        return SimpleNamespace(stdout={'empty': b'', 'invalid_utf8': b'\xff',
                                       'oversized': b'a' * 120_001}[failure])
    monkeypatch.setattr(ocr.subprocess, 'run', run)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert recovered == {} and evidence['method'] == 'unavailable'
    assert evidence['required_pages'] == [1, 2]
    assert all(not folder.exists() for folder in folders)


def test_partial_native_output_is_discarded(monkeypatch, scan):
    native(monkeypatch)
    results = iter([b'Acme Annual Report 2022', b''])
    monkeypatch.setattr(ocr.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=next(results)))
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert recovered == {} and evidence['method'] == 'unavailable'
    assert evidence['attempted_pages'] == [1, 2]


def test_garbled_output_is_unresolved_not_content_evidence(monkeypatch, scan):
    native(monkeypatch)
    monkeypatch.setattr(ocr.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=b'xyz' * 110))
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert recovered == {} and evidence['method'] == 'Tesseract'
    assert evidence['unresolved_pages'] == [1, 2]


def test_native_aggregate_deadline_stops_next_page(monkeypatch, scan):
    native(monkeypatch)
    ticks = iter([0, 0, 23])
    monkeypatch.setattr(ocr.time, 'monotonic', lambda: next(ticks))
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(stdout=b'Acme Annual Report 2022')
    monkeypatch.setattr(ocr.subprocess, 'run', run)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert len(calls) == 1 and not recovered and evidence['method'] == 'unavailable'


@pytest.mark.parametrize('response', ['blocked', 'partial', 'invalid', 'duplicate'])
def test_legacy_powershell_failure_stays_unavailable(monkeypatch, scan, response):
    monkeypatch.setattr(ocr.shutil, 'which', lambda name: None)
    # Replace module's os reference, not global os.name (Path depends on it).
    monkeypatch.setattr(ocr, 'os', SimpleNamespace(name='nt'))
    def run(command, **kwargs):
        assert command[0] == 'powershell.exe' and '-ExecutionPolicy' not in command
        assert '-File' in command and '-Command' not in command
        if response == 'blocked':
            raise subprocess.CalledProcessError(1, command)
        row = {'page': 0, 'text': 'Acme Annual Report 2022'}
        result = [row] if response == 'partial' else [row, row] if response == 'duplicate' else {'bad': []}
        Path(command[-1]).write_text(json.dumps(result), encoding='utf-8')
    monkeypatch.setattr(ocr.subprocess, 'run', run)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert not recovered and evidence['method'] == 'unavailable'


def test_missing_engine_on_nonwindows_records_required_pages(monkeypatch, scan):
    monkeypatch.setattr(ocr.shutil, 'which', lambda name: None)
    monkeypatch.setattr(ocr, 'os', SimpleNamespace(name='posix'))
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert not recovered and evidence['method'] == 'unavailable'
    assert evidence['required_pages'] == [1, 2] and evidence['attempted_pages'] == []


def test_windows_batch_wrapper_is_never_used_as_native_ocr(monkeypatch, scan):
    monkeypatch.setattr(ocr.shutil, 'which', lambda name: 'unapproved-tesseract.cmd')
    monkeypatch.setattr(ocr, 'os', SimpleNamespace(name='nt'))
    def blocked_helper(command, **kwargs):
        assert command[0] == 'powershell.exe' and '-ExecutionPolicy' not in command
        raise subprocess.CalledProcessError(1, command)
    monkeypatch.setattr(ocr.subprocess, 'run', blocked_helper)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''])
    assert not recovered and evidence['method'] == 'unavailable'


@pytest.mark.parametrize('path', ['relative.exe', '//server/share/engine.exe', 'missing.exe'])
def test_invalid_explicit_engine_never_falls_back(monkeypatch, scan, tmp_path, path):
    if path == 'missing.exe':
        path = str(tmp_path / path)
    monkeypatch.setattr(ocr.subprocess, 'run', lambda *a, **k: pytest.fail('Must not launch a fallback'))
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''], executable=path)
    assert not recovered and evidence['failure_code'] == 'engine_missing'


def test_explicit_engine_and_language_directory(monkeypatch, scan, tmp_path):
    # Use a known executable for the path check. Recognition is mocked below.
    engine = Path(sys.executable)
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'eng.traineddata').write_bytes(b'fixture language')
    def run(command, **kwargs):
        assert command[0] == str(engine.resolve())
        assert command[-2:] == ['--tessdata-dir', str(data.resolve())]
        return SimpleNamespace(stdout=b'Acme Annual Report 2022')
    monkeypatch.setattr(ocr.subprocess, 'run', run)
    recovered, evidence = ocr.recover_pdf_text(scan, ['', ''], executable=str(engine), data_dir=str(data))
    assert len(recovered) == 2 and evidence['method'] == 'Tesseract'
    (data / 'eng.traineddata').unlink()
    monkeypatch.setattr(ocr.subprocess, 'run', lambda *a, **k: pytest.fail('Missing data must not launch'))
    _, evidence = ocr.recover_pdf_text(scan, ['', ''], executable=str(engine), data_dir=str(data))
    assert evidence['failure_code'] == 'english_data_missing'


def test_resolved_windows_wrapper_is_rejected(monkeypatch, scan, tmp_path):
    engine = tmp_path / 'tesseract.exe'
    engine.write_bytes(b'fixture')
    engine.chmod(0o700)
    monkeypatch.setattr(ocr.Path, 'resolve', lambda self: tmp_path / 'wrapper.cmd')
    monkeypatch.setattr(ocr, 'os', SimpleNamespace(name='nt', access=lambda *a: True, X_OK=1))
    monkeypatch.setattr(ocr.subprocess, 'run', lambda *a, **k: pytest.fail('Must not launch a wrapper'))
    _, evidence = ocr.recover_pdf_text(scan, ['', ''], executable=str(engine))
    assert evidence['failure_code'] == 'engine_missing'
