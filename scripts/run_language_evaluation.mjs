// Frozen 18 queries only. No independent reference URL enters the application.
import { readFile, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
const cases = [];
for (const file of ['docs/evaluations/unfamiliar-2026-10-17.json', 'docs/evaluations/existing-regressions.json']) {
  cases.push(...JSON.parse(await readFile(file, 'utf8')).cases.map(({ query }) => ({ query })));
}
await writeFile('.local/language-eval-queries.json', JSON.stringify({ cases }, null, 2));
const runs = [];
for (let index = 0; index < cases.length; index++) {
  for (const mode of ['cold', 'warm']) {
    const suite = `language-final-${String(index).padStart(2, '0')}`;
    const started = new Date().toISOString();
    const code = await new Promise(resolve => {
      const child = spawn(process.execPath, ['scripts/check_accuracy_browser.mjs', mode, suite], {
        windowsHide: true, stdio: 'inherit', env: { ...process.env, IDF_QUERY_INDEX: String(index),
          IDF_EVALUATION_FILE: '.local/language-eval-queries.json' },
      });
      child.on('exit', resolve);
    });
    runs.push({ query: cases[index].query, suite, mode, started, ended: new Date().toISOString(), code });
    await writeFile('.local/language-final-runs.json', JSON.stringify(runs, null, 2));
    // Preserve interrupted cases and continue the other independent queries.
  }
}
