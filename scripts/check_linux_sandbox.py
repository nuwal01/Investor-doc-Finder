"""Require Chromium's own sandbox status, not just a successful launch flag."""
import asyncio
import json
import os

from src.runtime.limits import Capacity
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory


SCRIPT = r'''
const { chromium } = await import('file:///app/web/node_modules/@playwright/test/index.mjs');
const browser = await chromium.launch({ channel: 'chromium', headless: true, chromiumSandbox: true,
  args: ['--disable-background-networking', '--disable-quic', '--renderer-process-limit=2', '--js-flags=--max-old-space-size=128'] })
  .catch(error => {
    // Keep command lines, paths and raw browser stderr out of public artifacts.
    const message = String(error);
    const category = /No usable sandbox/i.test(message) ? 'no_usable_sandbox'
      : /Failed to move to new namespace/i.test(message) ? 'namespace_failure'
      : /Operation not permitted/i.test(message) ? 'operation_denied'
      : /error while loading shared libraries/i.test(message) ? 'missing_library'
      : 'unclassified_launch_failure';
    process.stdout.write(JSON.stringify({category}));
    throw error;
  });
let result;
try {
  const page = await browser.newPage();
  await page.goto('chrome://sandbox');
  const rows = await page.locator('#sandbox-status tr').evaluateAll(elements =>
    Object.fromEntries(elements.map(row => [...row.querySelectorAll('td')].map(cell => cell.textContent.trim()))));
  result = { layer1: ['Namespace', 'SUID'].includes(rows['Layer 1 Sandbox']),
    pid_namespace: rows['PID namespaces'] === 'Yes', network_namespace: rows['Network namespaces'] === 'Yes',
    seccomp_bpf: rows['Seccomp-BPF sandbox'] === 'Yes', version: browser.version() };
} finally { await browser.close(); }
console.log(JSON.stringify(result));
if (!result.layer1 || !result.pid_namespace || !result.network_namespace || !result.seccomp_bpf) process.exitCode = 1;
'''


async def main():
    assert os.getuid() == 10001
    gate = Capacity(1)
    async with gate.slot(), owned_directory('idf-sandbox-', gate) as directory:
        child = None
        try:
            async with asyncio.timeout(25):
                child = await OwnedProcess.start('node', '--max-old-space-size=256', '--input-type=module',
                    '-e', SCRIPT, capacity=gate, directory=directory, memory_mb=1024, cpu_seconds=30,
                    stdout=asyncio.subprocess.PIPE, limit=8192)
                output, _ = await child.process.communicate()
                if child.process.returncode:
                    print(json.dumps(dict(exit_code=child.process.returncode, limited=bool(child.limited),
                                          category=json.loads(output or b'{}').get('category', 'worker_failure'))))
                assert child.process.returncode == 0 and not child.limited
                result = json.loads(output)
                assert all(result[key] is True for key in ('layer1', 'pid_namespace', 'network_namespace', 'seccomp_bpf'))
                print(json.dumps(result))
        finally:
            if child is not None:
                await finish_cleanup(child.stop())


if __name__ == '__main__':
    asyncio.run(main())
