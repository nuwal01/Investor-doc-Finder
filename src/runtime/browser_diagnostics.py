"""Opt-in bounded browser timings; never retain URLs, content or exception text."""
from contextlib import contextmanager
import asyncio
import math
import os
from time import perf_counter, time_ns
from uuid import uuid4


NODE_STAGES = frozenset(('node_bootstrap', 'playwright_import', 'executable_discovery',
    'chromium_spawn_attempt', 'chromium_child_error',
    'chromium_launch', 'chromium_spawn', 'chromium_exit', 'context_create', 'broker_initialize', 'page_create',
    'first_operation', 'context_close', 'browser_close'))
STATUSES = frozenset(('started', 'ok', 'failed', 'timeout', 'cancelled'))


class BrowserDiagnostics:
    def __init__(self):
        self.correlation = uuid4().hex
        self.events = []
        self.started = perf_counter()

    def record(self, stage, status, elapsed_ms=0, pid=None, **process_info):
        if len(self.events) < 64:
            self.events.append(dict(correlation=self.correlation, stage=stage, status=status,
                elapsed_ms=round(elapsed_ms, 3), observed_ms=round((perf_counter()-self.started)*1000, 3),
                observed_unix_ms=time_ns() // 1_000_000,
                pid=os.getpid() if pid is None else pid, **process_info))

    def accept_node(self, message, pid):
        duration = message.get('elapsed_ms')
        if (message.get('stage') in NODE_STAGES and message.get('status') in STATUSES
                and type(duration) in (int, float) and math.isfinite(duration) and 0 <= duration <= 300_000
                and message.get('pid') == pid):
            info = {}
            if message['stage'] in ('chromium_spawn', 'chromium_exit'):
                browser_pid = message.get('browser_pid')
                if type(browser_pid) is not int or not 0 < browser_pid <= 0xffffffff:
                    return
                info['browser_pid'] = browser_pid
                code = message.get('exit_code')
                if message['stage'] == 'chromium_exit' and type(code) is int and -(2**31) <= code < 2**32:
                    info['exit_code'] = code
            self.record(message['stage'], message['status'], duration, pid, **info)

    @contextmanager
    def measure(self, stage):
        start = perf_counter()
        self.record(stage, 'started')
        status = 'ok'
        try:
            yield
        except BaseException as error:
            status = ('cancelled' if isinstance(error, asyncio.CancelledError) else
                      'timeout' if isinstance(error, TimeoutError) else 'failed')
            raise
        finally:
            self.record(stage, status, (perf_counter()-start)*1000)
