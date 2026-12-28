import re
from pathlib import Path
import pymupdf

for index in range(4):
    path = Path(f".local/source-{index}-{1 if index == 3 else 0}.pdf")
    if not path.exists():
        continue
    with pymupdf.open(path) as pdf:
        for i, page in enumerate(pdf):
            text = page.get_text(sort=True)
            if re.search(r"[il]n\s+our\s+opinion|cash\s*flow\s+statement|statement\s+of\s+cash|INDEPENDENT\s+AUDITOR", text, re.I):
                print(index, i + 1, ascii(text[:1800]))
