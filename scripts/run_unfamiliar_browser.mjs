// Final sequential acceptance. Frozen queries only; no reference URLs go to IDF.
import { spawn } from 'node:child_process';
import { writeFile } from 'node:fs/promises';
const runs = [];
for (const [suite, fixture] of [['unfamiliar-v9', 'docs/evaluations/unfamiliar-2026-10-17.json'],
                              ['existing-v9', 'docs/evaluations/existing-regressions.json']]) {
  for (const mode of ['cold', 'warm']) {
    const started = new Date().toISOString();
    const code = await new Promise(resolve => {
      const child = spawn(process.execPath, ['scripts/check_accuracy_browser.mjs', mode, suite], {
        env: { ...process.env, IDF_EVALUATION_FILE: fixture }, stdio: 'inherit', windowsHide: true,
      });
      child.on('exit', resolve);
    });
    runs.push({ suite, mode, started, completed: new Date().toISOString(), code });
    await writeFile('.local/unfamiliar-final-browser-runs.json', JSON.stringify(runs, null, 2));
    if (code !== 0) throw new Error(`Browser harness failed: ${suite} ${mode}`);
  }
}
