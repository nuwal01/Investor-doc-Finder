"""Finite real-browser cohort with fixture-only HTTP and no automatic retries."""
import argparse
import asyncio
import json
from pathlib import Path
import platform
import sys
from time import monotonic

from src.config.settings import Settings
from src.runtime.browser_diagnostics import BrowserDiagnostics
from src.runtime.limits import resources
from src.tools.fetcher import FetchedDocument
from src.tools.renderer import render_page


class Broker:
    def __init__(self):
        self.settings = Settings(_env_file=None)

    async def fetch(self, url, max_bytes=None):
        return FetchedDocument(url, b'<a href="/annual.pdf">Annual report 2022</a>', 'text/html')


def linux_browser_processes():
    """Read-only census for a disposable Linux container; never kill by name."""
    result = set()
    if sys.platform == 'linux':
        for folder in Path('/proc').iterdir():
            if not folder.name.isdigit():
                continue
            try:
                name = (folder / 'comm').read_text().strip()
                stat = (folder / 'stat').read_text().rsplit(')', 1)[1].split()
                if name.startswith(('chrome', 'chromium')):
                    result.add((folder.name, stat[19]))
            except (FileNotFoundError, ProcessLookupError):
                pass
    return result


async def run(count, output):
    report = dict(platform=platform.system(), architecture=platform.machine(),
                  fixture_http=True, os_cache_flushed=False, attempts=[])
    output.parent.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        diagnostics, broker = BrowserDiagnostics(), Broker()
        started = monotonic()
        before = linux_browser_processes()
        status = 'passed'
        failure_type = None
        try:
            html, errors = await render_page('https://example.com/reports', broker, diagnostics=diagnostics)
            assert b'annual.pdf' in html and not errors
            assert resources(broker).browser.active == 0 and resources(broker).browser.healthy
        except Exception as error:
            status = 'failed'
            failure_type = type(error).__name__
        surviving = linux_browser_processes() - before
        cleanup_confirmed = (resources(broker).browser.healthy and
                             any(e['stage'] == 'python_cleanup' and e['status'] == 'ok'
                                 for e in diagnostics.events))
        if surviving or not cleanup_confirmed:
            status = 'failed'
        report['attempts'].append(dict(attempt=index+1, status=status, events=diagnostics.events,
                                       failure_type=failure_type,
                                       duration_ms=round((monotonic()-started)*1000, 3),
                                       cleanup_confirmed=cleanup_confirmed,
                                       new_linux_browser_processes_after_cleanup=(
                                           len(surviving) if sys.platform == 'linux' else None)))
        output.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(dict(attempt=index+1, status=status)), flush=True)
        if surviving or not cleanup_confirmed:
            # Avoid accumulating processes if containment has failed. The
            # disposable container runner owns teardown, not a host PID sweep.
            report['stopped_early'] = 'browser processes survived cleanup' if surviving else 'cleanup unconfirmed'
            output.write_text(json.dumps(report, indent=2), encoding='utf-8')
            break
    return int(any(attempt['status'] != 'passed' for attempt in report['attempts']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, choices=range(1, 41), default=20)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run(args.count, args.output)))
