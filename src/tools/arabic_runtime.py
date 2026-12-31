"""Linux Arabic recognition using the packaged LSTM model within the parser budget."""
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


ARABIC_SHA256 = 'f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639'


def _confidence(tsv):
    # Use Tesseract word-level confidences only. Round down before averaging.
    scores = []
    for line in tsv.splitlines()[1:]:
        fields = line.split('\t', 11)
        if fields[0] != '5':
            continue
        if len(fields) != 12:
            raise ValueError('Incomplete OCR word')
        score = float(fields[10])
        if not math.isfinite(score) or not 0 <= score <= 100:
            raise ValueError('Invalid OCR confidence')
        scores.append(int(score))
    return sum(scores) // len(scores) if scores else 0


def recognize(entries, output, root, timeout):
    if len(entries) > 10:
        raise ValueError('OCR page limit')
    deadline = time.monotonic() + timeout
    data = root / '.local/ocr-data'
    if not sys.platform.startswith('linux'):
        node = shutil.which('node')
        if not node:
            raise FileNotFoundError('Node unavailable')
        subprocess.run([node, str(root / 'scripts/ocr_native.mjs'), str(output.with_name('input.json')),
                        str(output), str(data)], timeout=timeout, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return

    executable = shutil.which('tesseract')
    if not executable:
        raise FileNotFoundError('Tesseract unavailable')
    asset = data / 'ara.traineddata.gz'
    if hashlib.sha256(asset.read_bytes()).hexdigest() != ARABIC_SHA256:
        raise ValueError('Invalid Arabic model')
    folder = output.parent
    with gzip.open(asset, 'rb') as source, (folder / 'ara.traineddata').open('xb') as target:
        shutil.copyfileobj(source, target)
    rows = []
    for index, entry in enumerate(entries):
        image = Path(entry['path'])
        if image.parent != folder or image.suffix != '.png':
            raise ValueError('Private PNG required')
        base = folder / f'result-{index}'
        narrative = entry['kind'] in ('cover', 'audit_opinion')
        command = [executable, str(image), str(base), '--tessdata-dir', str(folder),
                   '-l', 'ara', '--oem', '1', '--psm', '3' if narrative else '6',
                   '-c', f'preserve_interword_spaces={0 if narrative else 1}',
                   '-c', 'tessedit_create_txt=1', '-c', 'tessedit_create_tsv=1']
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired('tesseract', timeout)
        subprocess.run(command, check=True, timeout=remaining, env={**os.environ, 'OMP_THREAD_LIMIT': '1'},
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        text = base.with_suffix('.txt').read_text(encoding='utf-8')
        confidence = _confidence(base.with_suffix('.tsv').read_text(encoding='utf-8'))
        rows.append(dict(entry, text=text, confidence=confidence))
        output.write_text(json.dumps(rows), encoding='utf-8')
