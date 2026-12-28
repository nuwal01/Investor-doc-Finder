"""Offline installed-runtime smoke check. Does not start API jobs or contact providers."""
import argparse
import asyncio
import json
import sys

from src.config.settings import Settings
from src.runtime.preflight import RuntimeDiagnostics, check_runtime


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-linux', action='store_true')
    parser.add_argument('--embeddings', action='store_true')
    args = parser.parse_args()
    settings = Settings(_env_file=None, enable_embeddings=args.embeddings)
    trace = RuntimeDiagnostics()
    try:
        result = await check_runtime(settings, require_linux=args.require_linux, diagnostics=trace)
    except Exception as exc:
        # Do not emit paths, provider values or native-library tracebacks.
        print(json.dumps({'runtime_check': 'failed', 'platform': sys.platform,
                          'failure_type': type(exc).__name__, 'failure_stage': trace.current_stage,
                          'stage_elapsed_ms': trace.elapsed_ms}))
        return 1
    print(json.dumps({'runtime_check': 'passed', **result, 'stage_elapsed_ms': trace.elapsed_ms}))
    return 0


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
