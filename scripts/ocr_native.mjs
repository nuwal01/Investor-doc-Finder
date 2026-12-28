// Local, preinstalled data only: no URL input, model download or PDF upload.
import { createWorker } from '../web/node_modules/tesseract.js/src/index.js';
import { readFile, writeFile, stat } from 'node:fs/promises';
import path from 'node:path';
const [inputPath, outputPath, dataDir] = process.argv.slice(2);
const entries = JSON.parse(await readFile(inputPath, 'utf8'));
if (!Array.isArray(entries) || entries.length > 10) throw new Error('OCR page limit');
await stat(path.join(dataDir, 'ara.traineddata.gz'));
const worker = await createWorker('ara', 1, { langPath: path.resolve(dataDir), cacheMethod: 'none', gzip: true });
const rows = [];
try {
  await worker.setParameters({ tessedit_pageseg_mode: '3' });
  for (const entry of entries) {
    if (!path.isAbsolute(entry.path) || !entry.path.endsWith('.png')) throw new Error('Local PNG required');
    const narrative = ['cover', 'audit_opinion'].includes(entry.kind);
    await worker.setParameters({ tessedit_pageseg_mode: narrative ? '3' : '6', preserve_interword_spaces: narrative ? '0' : '1' });
    const { data } = await worker.recognize(await readFile(entry.path));
    rows.push({ ...entry, text: data.text, confidence: data.confidence });
    await writeFile(outputPath, JSON.stringify(rows));
  }
} finally { await worker.terminate(); }
