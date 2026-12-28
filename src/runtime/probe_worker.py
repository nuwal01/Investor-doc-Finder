"""Run actual local OCR engines on a synthetic image under worker limits."""
import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    if sys.stdin.buffer.read(1) != b'1':
        return 1
    folder = Path(sys.argv[1])
    limits = json.loads((folder / 'request.json').read_text(encoding='utf-8'))
    if os.name == 'posix':
        import resource
        memory = limits['memory_mb'] * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (limits['cpu_seconds'], limits['cpu_seconds']))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    import pymupdf
    from src.tools.ocr import recover_pdf_text

    root = Path(__file__).resolve().parents[2]
    with pymupdf.open() as sample:
        page = sample.new_page(width=700, height=250)
        page.insert_text((40, 90), 'Acme Annual Report 2022', fontsize=32)
        image = page.get_pixmap().tobytes('png')
    with pymupdf.open() as scanned:
        page = scanned.new_page(width=700, height=250)
        page.insert_image(page.rect, stream=image)
        recovered, _ = recover_pdf_text(scanned, [''], executable=limits.get('tesseract_executable', ''),
                                        data_dir=limits.get('tesseract_data_dir', ''))
        if 'annual' not in recovered.get(0, '').lower():
            return 1
    image_path = folder / 'sample.png'
    image_path.write_bytes(image)
    entries, output = folder / 'ocr-input.json', folder / 'ocr-output.json'
    entries.write_text(json.dumps([{'page': 0, 'half': 0, 'kind': 'cover', 'path': str(image_path)}]), encoding='utf-8')
    result = subprocess.run(['node', str(root / 'scripts/ocr_native.mjs'), str(entries), str(output),
                             str(root / '.local/ocr-data')], timeout=60,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode or not output.is_file() or len(json.loads(output.read_text(encoding='utf-8'))) != 1:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
