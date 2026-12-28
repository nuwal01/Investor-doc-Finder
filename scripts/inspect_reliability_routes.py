import asyncio
import json
from pathlib import Path
from urllib.parse import urljoin
import zipfile
import io

from bs4 import BeautifulSoup
import pymupdf
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher


async def main():
    for name, numbers in [('sage', [184, 186, 189]), ('next', [184, 186])]:
        with pymupdf.open(f'.local/reliability-{name}.pdf') as pdf:
            for number in numbers:
                page = pdf[number-1]
                print(json.dumps({'name': name, 'page': number, 'raw': page.get_text()[:500],
                                  'sorted': page.get_text(sort=True)[:1800]}), flush=True)
                page.get_pixmap(matrix=pymupdf.Matrix(1, 1)).save(f'.local/reliability-{name}-{number}.png')
    evidence = json.loads(Path('.local/reliability-diagnosis.json').read_text(encoding='utf-8'))
    fetcher = SafeFetcher(Settings())
    rows = []
    for name in ['tesco', 'unilever', 'infosys', 'microsoft']:
        search = next(row for row in evidence if row['name'] == name and 'hits' in row)
        url = next(hit['url'] for hit in search['hits'] if '.pdf' in hit['url'] or 'static-files' in hit['url'])
        try:
            doc = await fetcher.fetch(url)
            row = {'name': name, 'url': url, 'mime': doc.content_type, 'bytes': len(doc.content), 'signature': doc.content[:12].hex()}
            if doc.content.startswith(b'%PDF-'):
                Path(f'.local/reliability-{name}-direct.pdf').write_bytes(doc.content)
                with pymupdf.open(stream=doc.content, filetype='pdf') as pdf:
                    row.update(pages=len(pdf), cover=pdf[0].get_text())
        except Exception as exc:
            row = {'name': name, 'url': url, 'error': str(exc)}
        rows.append(row)
        print(json.dumps(row), flush=True)
    soup = BeautifulSoup(Path('.local/reliability-microsoft.body').read_bytes(), 'html.parser')
    links = [{'text': a.get_text(' ', strip=True), 'url': urljoin('https://www.microsoft.com/investor/reports/ar23/index.html', a['href'])}
             for a in soup.select('a[href]') if any(word in a['href'].lower() for word in ['download', 'report', 'static-files', 'gcs-web', '.doc', '.pdf'])]
    print(json.dumps({'microsoft_links': links}), flush=True)
    center = next(link['url'] for link in links if 'download-center' in link['url'])
    center_doc = await fetcher.fetch(center)
    center_soup = BeautifulSoup(center_doc.content, 'html.parser')
    links = [{'text': a.get_text(' ', strip=True), 'url': urljoin(center, a['href'])} for a in center_soup.select('a[href]')]
    print(json.dumps({'download_center': center, 'links': links}), flush=True)
    for link in links:
        if '2023_Annual_Report' not in link['url'] or link['text'].strip().lower() != 'download':
            continue
        doc = await fetcher.fetch(link['url'])
        row = {'name': 'microsoft-official-download', 'url': doc.url, 'mime': doc.content_type,
               'bytes': len(doc.content), 'signature': doc.content[:12].hex()}
        if doc.content.startswith(b'PK'):
            with zipfile.ZipFile(io.BytesIO(doc.content)) as archive:
                row['word_document'] = 'word/document.xml' in archive.namelist()
        rows.append(row)
        print(json.dumps(row), flush=True)
        break
    Path('.local/reliability-routes.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')


if __name__ == '__main__':
    asyncio.run(main())
