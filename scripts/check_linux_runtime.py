"""Offline container evidence. Required probes fail closed; never changes limits."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


CGROUP = Path('/sys/fs/cgroup')


def check_limits(snapshot, interfaces):
    assert snapshot['memory.max'] == str(4*1024**3)
    assert snapshot['memory.swap.max'] == '0'
    assert interfaces == ['lo']
    quota, period = map(int, snapshot['cpu.max'].split())
    assert quota == 2*period and snapshot['pids.max'] == '128'


def snapshot():
    names = ('memory.max', 'memory.swap.max', 'memory.current', 'memory.peak', 'memory.events',
             'cpu.max', 'cpu.stat', 'pids.max', 'pids.current', 'pids.events')
    result = {name: (CGROUP / name).read_text().strip() for name in names}
    totals = dict(VmRSS=0, VmSize=0, Threads=0)
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            for line in (process / 'status').read_text().splitlines():
                key, _, value = line.partition(':')
                if key in totals:
                    totals[key] += int(value.split()[0])
        except (FileNotFoundError, ProcessLookupError):
            pass
    result['process_totals_rss_vms_kib_threads'] = totals
    disk = os.statvfs('/tmp')
    result['tmp_used_bytes'] = (disk.f_blocks-disk.f_bfree)*disk.f_frsize
    result['tmp_capacity_bytes'] = disk.f_blocks*disk.f_frsize
    return result


def inventory():
    artifacts = []
    for root in (Path('/opt/idf-models'), Path('/app/.local/ocr-data'), Path('/usr/share/tesseract-ocr')):
        for path in sorted(root.rglob('*')):
            if path.is_file():
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024*1024), b''):
                        digest.update(chunk)
                artifacts.append(dict(path=str(path), bytes=path.stat().st_size, sha256=digest.hexdigest()))
    return dict(artifacts=artifacts, packages=sorted(
        (dist.metadata['Name'], dist.version) for dist in importlib.metadata.distributions()))


def main(mode):
    output = Path('/evidence') / f'{mode}-metrics.json'
    report = dict(platform=platform.platform(), architecture=platform.machine(), uid=os.getuid(),
                  mode=mode, samples=[], status='failed', api_startup_and_readiness='not tested',
                  sandbox_attestation='pending; launch probe alone is insufficient')
    started = time.monotonic()
    try:
        assert sys.platform == 'linux' and os.getuid() == 10001
        report['before'] = snapshot()
        report['network_interfaces'] = sorted(p.name for p in Path('/sys/class/net').iterdir())
        check_limits(report['before'], report['network_interfaces'])
        report['inventory'] = inventory()
        report['python_version'] = platform.python_version()
        report['node_version'] = subprocess.check_output(['node', '--version'], text=True, timeout=10).strip()
        report['tesseract_version'] = subprocess.check_output(['tesseract', '--version'], text=True, timeout=10).splitlines()[0]
        if mode == 'smoke':
            command = [sys.executable, '-m', 'scripts.check_production_runtime', '--require-linux', '--embeddings']
        elif mode == 'sandbox':
            command = [sys.executable, '/validation/check_linux_sandbox.py']
        elif mode in ('cohort-a', 'cohort-b'):
            command = [sys.executable, '-m', 'scripts.check_browser_startup_cohort', '--count', '20',
                       '--output', f'/evidence/{mode}.json']
        elif mode == 'tests':
            command = [sys.executable, '-m', 'pytest', '-q', '-rs', '--tb=short', '-p', 'no:cacheprovider']
        else:
            raise ValueError('Unknown mode')
        with (Path('/evidence') / f'{mode}.log').open('w') as log:
            child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            while child.poll() is None:
                assert time.monotonic() - started < 840, 'Finite container test deadline'
                report['samples'].append(dict(seconds=round(time.monotonic()-started, 3), **snapshot()))
                output.write_text(json.dumps(report, indent=2))
                time.sleep(1)
        report['exit_code'] = child.returncode
        report['after'] = snapshot()
        report['status'] = 'passed' if child.returncode == 0 else 'failed'
        return child.returncode
    except Exception as error:
        report['failure_category'] = type(error).__name__
        return 1
    finally:
        report['duration_seconds'] = round(time.monotonic()-started, 3)
        output.write_text(json.dumps(report, indent=2))
        print(json.dumps(dict(mode=mode, status=report['status'])))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
