// Sequential live acceptance avoids competing large official downloads on this machine.
// No mocks, report URL seeds, or cache mutations; each cold task explicitly bypasses reports.
import { spawn } from 'node:child_process';
import { copyFile, mkdir, readdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const archive = `.local/reliability-concurrent-${Date.now()}`;
await mkdir(archive, { recursive: true });
for (const name of await readdir('.local')) {
  if (/^(accuracy|additional|unseen|holdout)-(cold|warm|browser).*\.json$/.test(name)) {
    await copyFile(`.local/${name}`, `${archive}/${name}`);
  }
}
const outcomes = [];
for (const suite of ['holdout', 'additional', 'unseen', 'accuracy']) {
  for (const mode of ['cold', 'warm']) {
    const start = new Date().toISOString();
    const output = [];
    const code = await new Promise((resolve, reject) => {
      const child = spawn(process.execPath, ['scripts/check_accuracy_browser.mjs', mode, suite], { windowsHide: true });
      child.stdout.on('data', data => { process.stdout.write(data); output.push(data); });
      child.stderr.on('data', data => { process.stderr.write(data); output.push(data); });
      child.on('error', reject);
      child.on('exit', resolve);
    });
    await writeFile(`.local/reliability-${suite}-${mode}.log`, Buffer.concat(output));
    outcomes.push({ suite, mode, start, end: new Date().toISOString(), exit_code: code,
      output_sha256: createHash('sha256').update(Buffer.concat(output)).digest('hex') });
    await writeFile('.local/reliability-sequential-runs.json', JSON.stringify(outcomes, null, 2));
    if (code !== 0) process.exitCode = 1;
  }
}
