// Public registry advisories only; never reads application configuration.
import { readFile, writeFile } from 'node:fs/promises';
for (const directory of ['web', 'tests/db']) {
  const lock = JSON.parse(await readFile(`${directory}/package-lock.json`, 'utf8'));
  const packages = {};
  for (const [path, item] of Object.entries(lock.packages)) {
    if (!path || !item.version) continue;
    const name = item.name || path.split('node_modules/').at(-1);
    packages[name] = [...new Set([...(packages[name] || []), item.version])];
  }
  const response = await fetch('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(packages), signal: AbortSignal.timeout(30000),
  });
  if (!response.ok) throw new Error(`Public advisory service status ${response.status}`);
  const advisories = await response.json();
  await writeFile(`.local/readiness-2026-11-12/npm-${directory.replace('/', '-')}.json`, JSON.stringify({ packages, advisories }, null, 2));
  console.log(JSON.stringify({ directory, packageNames: Object.keys(packages).length, flaggedNames: Object.keys(advisories).length }));
}
