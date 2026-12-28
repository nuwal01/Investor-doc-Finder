import json
from pathlib import Path
import pymupdf
from src.tools.ocr import damaged_pages, recover_pdf_text, text_quality

with pymupdf.open(".local/krishana-discovered.pdf") as pdf:
    texts = [p.get_text() for p in pdf]
    print("selected", [i + 1 for i in damaged_pages(pdf, texts)], flush=True)
    replacements, evidence = recover_pdf_text(pdf, texts)
    Path(".local/accuracy-ocr.json").write_text(json.dumps({"evidence": evidence, "text": replacements}, indent=2), encoding="utf-8")
    print(json.dumps(evidence), flush=True)
    for i, text in replacements.items():
        print(i + 1, ascii(text[:250]), flush=True)
    for i in range(108, 130):
        print(i + 1, round(text_quality(texts[i]), 3), ascii(texts[i][:200]))
