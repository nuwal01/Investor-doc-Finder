"""Render actual downloaded PDF pages for human inspection; no network or acceptance seeding."""
import sys
from pathlib import Path
import pymupdf

path = Path(sys.argv[1])
with pymupdf.open(path) as pdf:
    for number in map(int, sys.argv[2:]):
        pdf[number - 1].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False).save(
            str(path.with_suffix('')) + f'-page-{number}.png')
        print(f'Page {number}: ' + ascii(pdf[number - 1].get_text()[:1500]))
