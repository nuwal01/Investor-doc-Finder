"""Bounded, optional local OCR for damaged text layers; no external service receives PDFs."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pymupdf


def text_quality(text: str) -> float:
    words = re.findall(r"[a-z]+", text.casefold())
    common = {"the", "of", "and", "to", "in", "for", "as", "on", "at", "by", "is", "are", "we", "our", "with", "a", "an"}
    return sum(w in common for w in words) / max(1, len(words))


def improved_text(original: str, recovered: str) -> bool:
    # Sparse image covers are legitimately short. Recovery is still only text
    # extraction: issuer, period, type and all financial checks run afterwards.
    if (len(original.strip()) < 30 and len(recovered) >= 15
            and re.search(r"\b(?:annual|sustainability|integrated)\s+report\b", recovered, re.I)
            and re.search(r"\b(?:19|20)\d{2}\b", recovered)):
        return True
    if len(recovered) < 300:
        return False
    quality = text_quality(recovered)
    headings = r"balance\s+sheet|statement\s+of\s+(?:profit|income|cash)|cash\s+flow\s+statement"
    restored_heading = re.search(headings, recovered, re.I) and not re.search(headings, original, re.I)
    return quality >= max(0.09, text_quality(original)) or bool(restored_heading and quality >= 0.07)


def damaged_pages(pdf, texts, maximum=8):
    damaged = []
    for index, text in enumerate(texts):
        if len(text) > 300 and text_quality(text) < 0.09 and pdf[index].get_images():
            damaged.append(index)
    # Prioritize boundaries of damaged runs: audit opinions and statement headings tend to begin sections.
    runs = []
    for index in damaged:
        if not runs or index != runs[-1][-1] + 1:
            runs.append([])
        runs[-1].append(index)
    runs.sort(key=len, reverse=True)
    order = [index for index in range(min(2, len(texts)))
             if len(texts[index].strip()) < 30 and pdf[index].get_images()]
    # The first financial statement often follows a scanned auditor section.
    # Include that boundary even if a partially legible text layer scored higher.
    for run in runs:
        if len(run) >= 3:
            for index in [run[0], run[-1] + 1, run[-1]]:
                if index < len(texts) and pdf[index].get_images() and index not in order:
                    order.append(index)
    for rank in [0, -1, 1, -2, 2, -3]:
        for run in runs:
            if len(run) > abs(rank):
                index = run[rank]
                if index not in order:
                    order.append(index)
    return order[:maximum]


def recover_pdf_text(pdf, texts, max_pages=8, timeout_seconds=22, *, executable='', data_dir=''):
    candidates = damaged_pages(pdf, texts, max_pages)
    if not candidates:
        return {}, {"method": "not_needed", "pages": []}
    windows = os.name == "nt"
    tesseract = executable or shutil.which("tesseract")
    if windows and tesseract and Path(tesseract).suffix.casefold() != '.exe':
        # Windows can implicitly execute batch wrappers through a shell even
        # with shell=False. Only a native executable is eligible for this path.
        tesseract = None
    required_pages = [i + 1 for i in candidates]
    unavailable = {"method": "unavailable", "pages": [], "required_pages": required_pages,
                   "attempted_pages": [], "reason": "Local OCR is unavailable or produced incomplete output."}
    # Explicit configuration is operator-owned, never document-supplied. A bad
    # configured path must fail closed instead of selecting a different engine.
    if executable:
        target = Path(executable)
        if (not target.is_absolute() or str(executable).startswith(('\\\\', '//'))
                or not target.is_file() or not os.access(target, os.X_OK) or not tesseract):
            return {}, {**unavailable, 'failure_code': 'engine_missing',
                        'reason': 'Configured native OCR executable is missing or invalid.'}
        target = target.resolve()
        if windows and target.suffix.casefold() != '.exe':
            return {}, {**unavailable, 'failure_code': 'engine_missing',
                        'reason': 'Configured native OCR executable is missing or invalid.'}
        tesseract = str(target)
    if data_dir:
        folder = Path(data_dir)
        language = folder / 'eng.traineddata'
        if (not folder.is_absolute() or str(data_dir).startswith(('\\\\', '//'))
                or not language.is_file() or language.stat().st_size == 0):
            return {}, {**unavailable, 'failure_code': 'english_data_missing',
                        'reason': 'Configured English OCR language data is missing or invalid.'}
        if not tesseract:
            return {}, {**unavailable, 'failure_code': 'engine_missing',
                        'reason': 'Native OCR executable is unavailable for the configured language data.'}
    if not windows and not tesseract:
        return {}, unavailable
    with tempfile.TemporaryDirectory(prefix="idf-ocr-") as directory:
        entries = []
        for index in candidates:
            page = pdf[index]
            scale = min(2.1, 2400 / max(page.rect.width, page.rect.height))
            path = Path(directory) / f"page-{index}.png"
            page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).save(path)
            entries.append({"page": index, "path": str(path)})
        try:
            # Native OCR stays inside the owning parser's process tree. Prefer it
            # on Windows too; no shell, script-policy change or network fallback.
            if not tesseract:
                input_path, output_path = Path(directory) / "input.json", Path(directory) / "output.json"
                input_path.write_text(json.dumps(entries), encoding="utf-8")
                script = Path(__file__).resolve().parents[2] / "scripts/ocr_windows.ps1"
                unavailable['attempted_pages'] = required_pages
                subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(script),
                    "-InputFile", str(input_path), "-OutputFile", str(output_path)], timeout=timeout_seconds,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if output_path.stat().st_size > max_pages * 120_000:
                    raise ValueError('OCR output exceeds its limit')
                results = json.loads(output_path.read_text(encoding="utf-8-sig"))
            else:
                results = []
                deadline = time.monotonic() + timeout_seconds
                for entry in entries:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired('tesseract', timeout_seconds)
                    unavailable['attempted_pages'].append(entry['page'] + 1)
                    command = [tesseract, entry["path"], "stdout", "-l", "eng", "--oem", "1"]
                    if data_dir:
                        command.extend(['--tessdata-dir', str(Path(data_dir).resolve())])
                    output = subprocess.run(command,
                        timeout=min(remaining, max(1, timeout_seconds / len(entries))),
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    if len(output.stdout) > 120_000:
                        raise ValueError('OCR output exceeds its limit')
                    results.append({"page": entry["page"], "text": output.stdout.decode("utf-8")})
            # Do not confuse a partial/malformed response with an assessed page.
            if (not isinstance(results, list) or len(results) != len(candidates)
                    or any(not isinstance(row, dict) or type(row.get('page')) is not int
                           or not isinstance(row.get('text'), str) or not row['text'].strip()
                           or len(row['text']) > 30_000 for row in results)
                    or {row['page'] for row in results} != set(candidates)):
                raise ValueError('Incomplete OCR response')
        except (OSError, ValueError, subprocess.SubprocessError):
            return {}, unavailable
        replacements = {row["page"]: row["text"] for row in results
                        if improved_text(texts[row["page"]], row["text"])}
        return replacements, {"method": "Tesseract" if tesseract else "Windows.Media.Ocr",
                              "pages": [i + 1 for i in replacements], "required_pages": required_pages,
                              "unresolved_pages": [i + 1 for i in candidates if i not in replacements],
                              "attempted_pages": required_pages, "max_pages": max_pages}
