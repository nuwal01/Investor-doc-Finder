"""Owned lifecycle fixture: a sleeping executable stands in for native OCR, not recognition."""
import json
from pathlib import Path
import subprocess
import sys


def main():
    if sys.stdin.buffer.read(1) != b'1':
        return 1
    folder = Path(sys.argv[1])
    from src.tools import ocr
    import pymupdf
    original_run = subprocess.run
    ocr.shutil.which = lambda name: sys.executable

    def sleeping_engine(command, **kwargs):
        # Preserve the real subprocess timeout/kill/wait behavior.
        code = ('import os,sys,time; from pathlib import Path; '
                'Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(120)')
        return original_run([sys.executable, '-c', code, str(folder / 'ocr-child.pid')], **kwargs)

    ocr.subprocess.run = sleeping_engine
    with pymupdf.open() as source:
        page = source.new_page(width=700, height=250)
        page.insert_text((40, 90), 'Acme Annual Report 2022', fontsize=32)
        image = page.get_pixmap().tobytes('png')
    with pymupdf.open() as scan:
        page = scan.new_page(width=700, height=250)
        page.insert_image(page.rect, stream=image)
        recovered, evidence = ocr.recover_pdf_text(scan, [''], timeout_seconds=2)
    (folder / 'ocr-result.json').write_text(json.dumps({'recovered': recovered, 'evidence': evidence}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
