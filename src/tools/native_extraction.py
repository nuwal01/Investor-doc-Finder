"""Bounded local Arabic OCR for selected cover, financial and audit regions."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf

from src.tools.financial_content import AUDIT, AUDIT_ACTION, TITLES, normalized


def select_regions(pdf, maximum=10):
    candidates = {key: [] for key in ['cover', 'audit_opinion', *TITLES]}
    for number, page in enumerate(pdf):
        rect = page.rect
        clips = [rect]
        if rect.width > rect.height * 1.25:
            middle = (rect.x0 + rect.x1) / 2
            clips = [pymupdf.Rect(rect.x0, rect.y0, middle, rect.y1), pymupdf.Rect(middle, rect.y0, rect.x1, rect.y1)]
        for half, clip in enumerate(clips):
            text = normalized(page.get_text())
            entry = {'page': number, 'half': half, 'clip': list(clip)}
            if number == 0:
                candidates['cover'].append((0, entry))
                continue
            if number < 4 or len(text) < 600:
                continue
            if re.search(AUDIT, text) and re.search(AUDIT_ACTION, text):
                candidates['audit_opinion'].append((number, entry))
            for key, pattern in TITLES.items():
                match = re.search(r'(?m)^\s*(?:' + pattern + r')[^\n]{0,40}$', text)
                if match:
                    # Heading placement can be damaged; count numeric content,
                    # but do not certify anything until recovered full checks pass.
                    if 'ملخص' in text[max(0, match.start()-150):match.end()]:
                        continue
                    score = number
                    candidates[key].append((score, entry))
    chosen = []
    note_page = min((entry['page'] for _, entry in candidates['notes']), default=None)
    for key, options in candidates.items():
        if note_page is not None and key in {'balance_sheet', 'income_statement', 'cash_flows'}:
            options = [(abs(entry['page'] - note_page), entry) for _, entry in options]
        for _, entry in sorted(options, key=lambda pair: pair[0])[:2]:
            if not any((item['page'], item['half']) == (entry['page'], entry['half']) for item in chosen):
                chosen.append({**entry, 'kind': key})
    return chosen[:maximum]


def recover_arabic_regions(pdf, timeout_seconds=60):
    root = Path(__file__).resolve().parents[2]
    data = root / '.local' / 'ocr-data'
    candidates = select_regions(pdf)
    evidence = {'method': 'Tesseract.js local Arabic', 'attempted_regions': candidates, 'max_regions': 10,
                'timeout_seconds': timeout_seconds, 'pages': []}
    node = shutil.which('node')
    if not node or not (data / 'ara.traineddata.gz').is_file():
        return {}, {**evidence, 'reason': 'Local Arabic OCR runtime/language data unavailable.'}
    with tempfile.TemporaryDirectory(prefix='idf-native-ocr-') as directory:
        entries = []
        for index, entry in enumerate(candidates):
            clip = pymupdf.Rect(entry['clip'])
            scale = min(3.0, 2400 / max(clip.width, clip.height))
            target = Path(directory) / f'{index}.png'
            pdf[entry['page']].get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False).save(target)
            entries.append({**entry, 'path': str(target)})
        input_file, output = Path(directory) / 'input.json', Path(directory) / 'output.json'
        input_file.write_text(json.dumps(entries), encoding='utf-8')
        try:
            subprocess.run([node, str(root / 'scripts/ocr_native.mjs'), str(input_file), str(output), str(data)],
                timeout=timeout_seconds, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.SubprocessError):
            evidence['reason'] = 'Arabic OCR stopped at its bounded runtime or failed; completed regions only.'
        try:
            rows = json.loads(output.read_text(encoding='utf-8')) if output.exists() else []
        except (OSError, ValueError):
            rows = []
            evidence['reason'] = 'Arabic OCR output was incomplete; no recovered text was accepted.'
        replacements = {(row['page'], row['half']): row['text'] for row in rows if row.get('confidence', 0) >= (60 if row['page'] == 0 else 65) and len(row['text']) >= 15}
        evidence['pages'] = sorted({page + 1 for page, _ in replacements})
        evidence['regions'] = [{'page': row['page'] + 1, 'half': row['half'], 'confidence': row['confidence']} for row in rows]
        return replacements, evidence
