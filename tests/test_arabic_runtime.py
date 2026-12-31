"""Linux Arabic OCR fails closed without relaxing the parser or region limits."""
import gzip
import hashlib
import json
import subprocess

import pytest

from src.tools import arabic_runtime as runtime


def test_conservative_word_confidence():
    assert runtime._confidence('header\n1\t0\n') == 0
    line = '5\t' + '0\t' * 9
    assert runtime._confidence(f'header\n{line}64.99\ta\n{line}65.7\tb') == 64
    for bad in ('nan', '-1', '101'):
        with pytest.raises(ValueError):
            runtime._confidence(f'header\n{line}{bad}\ta')


def test_linux_shared_deadline_and_model(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime.sys, 'platform', 'linux')
    monkeypatch.setattr(runtime.shutil, 'which', lambda _: '/usr/bin/tesseract')
    data = tmp_path / '.local/ocr-data'
    data.mkdir(parents=True)
    asset = gzip.compress(b'fixture')
    (data / 'ara.traineddata.gz').write_bytes(asset)
    entries = [dict(kind=k, path=str(tmp_path / 'scan.png')) for k in ('cover', 'balance')]
    output = tmp_path / 'out.json'
    with pytest.raises(ValueError, match='model'):
        runtime.recognize(entries, output, tmp_path, 60)
    with pytest.raises(ValueError, match='limit'):
        runtime.recognize(entries * 6, output, tmp_path, 60)
    monkeypatch.setattr(runtime, 'ARABIC_SHA256', hashlib.sha256(asset).hexdigest())
    from types import SimpleNamespace
    monkeypatch.setattr(runtime, 'time', SimpleNamespace(monotonic=iter([0, 1, 61]).__next__))

    def fake(command, **kwargs):
        assert kwargs['timeout'] == 59 and kwargs['check']
        assert command[command.index('--psm') + 1] == '3'
        assert command[command.index('-l') + 1] == 'ara'
        (tmp_path / 'result-0.txt').write_text('fixture')
        (tmp_path / 'result-0.tsv').write_text('header')

    monkeypatch.setattr(runtime.subprocess, 'run', fake)
    with pytest.raises(subprocess.TimeoutExpired):
        runtime.recognize(entries, output, tmp_path, 60)
    assert len(json.loads(output.read_text())) == 1
