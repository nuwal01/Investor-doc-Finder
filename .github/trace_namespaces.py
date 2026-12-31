"""Unprivileged namespace trace. Never substitutes for untraced sandbox attestation."""
import asyncio
import os
from pathlib import Path

from check_linux_runtime import check_limits, snapshot
from check_linux_sandbox import SCRIPT
from src.runtime.limits import Capacity
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory


async def main():
    assert os.getuid() == 10001
    check_limits(snapshot(), sorted(p.name for p in Path('/sys/class/net').iterdir()))
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(('CapEff:', 'Seccomp:', 'Seccomp_filters:')):
            print(line)
    for name in ('user/max_user_namespaces', 'kernel/unprivileged_userns_clone',
                 'kernel/apparmor_restrict_unprivileged_userns'):
        path = Path('/proc/sys') / name
        if path.exists():
            print(name, int(path.read_text()))
    gate = Capacity(1)
    async with gate.slot(), owned_directory('idf-trace-', gate) as directory:
        trace = Path(directory) / 'namespaces'
        child = await OwnedProcess.start(
            'strace', '-f', '-qq', '-o', str(trace), '-e', 'trace=clone,clone3,unshare,setns',
            'node', '--max-old-space-size=256', '--input-type=module', '-e', SCRIPT,
            capacity=gate, directory=directory, memory_mb=1024, cpu_seconds=30,
            stdout=asyncio.subprocess.PIPE, limit=8192)
        try:
            async with asyncio.timeout(25):
                await child.process.communicate()
        finally:
            await finish_cleanup(child.stop())
        print('traced exit', child.process.returncode, 'limited', child.limited)
        import re
        count = 0
        with trace.open() as stream:
            for line in stream:
                if 'CLONE_NEW' in line or 'unshare(' in line or 'setns(' in line:
                    print('namespace', re.findall(r'\b(?:clone3?|unshare|setns|CLONE_[A-Z0-9_]+|EPERM|EACCES|ENOSYS|EINVAL)\b', line))
                    count += 1
                    if count == 20:
                        break
        if not count:
            raise RuntimeError('No namespace syscall observed')


if __name__ == '__main__':
    asyncio.run(main())
