"""Optional local rendering with HTTP delegated to the existing safe fetcher."""
import asyncio
import base64
import json
from pathlib import Path
from contextlib import nullcontext

from src.tools.errors import ProviderError
from src.runtime.limits import resources
from src.runtime.processes import OwnedProcess, finish_cleanup, owned_directory


async def render_page(url, fetcher, *, diagnostics=None):
    with diagnostics.measure('render_total') if diagnostics else nullcontext():
        return await _owned_render(url, fetcher, diagnostics)


async def _owned_render(url, fetcher, diagnostics):
    gate = resources(fetcher).browser
    async with gate.slot():
        async with owned_directory('idf-browser-', gate) as directory:
            try:
                async with asyncio.timeout(getattr(fetcher.settings, 'browser_timeout_seconds', 25)):
                    return await _render_page(url, fetcher, gate, directory, diagnostics)
            except TimeoutError:
                raise ProviderError('source_unavailable', 'Dynamic listing reached its time limit.') from None


async def _render_page(url, fetcher, gate, directory, diagnostics=None):
    root = Path(__file__).resolve().parents[2]
    if not (root / "web/node_modules/@playwright/test").exists():
        raise ProviderError("source_unavailable", "Dynamic listing needs the local browser runtime.")
    with diagnostics.measure('python_worker_launch') if diagnostics else nullcontext():
        child = await OwnedProcess.start('node', '--max-old-space-size=256', str(root / 'scripts/render_official_page.mjs'),
            capacity=gate, directory=directory, memory_mb=getattr(fetcher.settings, 'browser_memory_mb', 1024),
            cpu_seconds=getattr(fetcher.settings, 'browser_cpu_seconds', 30), stdout=asyncio.subprocess.PIPE,
            limit=fetcher.settings.max_page_bytes * 2, cwd=root)
    process = child.process
    jobs = []
    count = 0
    total = 0
    reserved = 0
    resource_slots = asyncio.Semaphore(4)
    errors = []

    async def reply(message, allowed):
        nonlocal total, reserved
        answer = {"id": message["id"]}
        try:
            async with resource_slots:
                allowance = min(fetcher.settings.max_page_bytes, 8 * 1024 * 1024 - total - reserved)
                if not allowed or allowance <= 0:
                    raise ProviderError("source_unavailable", "Dynamic page resource budget reached.")
                reserved += allowance
                try:
                    document = await fetcher.fetch(message["url"], max_bytes=allowance)
                    total += len(document.content)
                finally:
                    reserved -= allowance
            answer.update(mime=document.content_type, body=base64.b64encode(document.content).decode())
        except Exception:
            errors.append({"url": message["url"], "reason": "dynamic resource unavailable"})
            answer["error"] = True
        if process.returncode is None:
            process.stdin.write((json.dumps(answer) + "\n").encode())
            await process.stdin.drain()

    try:
        process.stdin.write((json.dumps({'kind': 'config', 'url': url,
            'maxBytes': fetcher.settings.max_page_bytes, 'diagnostics': diagnostics is not None}) + '\n').encode())
        await process.stdin.drain()
        while line := await process.stdout.readline():
            message = json.loads(line)
            if message.get('kind') == 'diagnostic':
                if diagnostics is not None:
                    diagnostics.accept_node(message, process.pid)
            elif message.get("kind") == "fetch":
                count += 1
                if diagnostics is not None and count == 1:
                    diagnostics.record('first_broker_request', 'ok')
                if count > 40:
                    raise ProviderError('source_unavailable', 'Dynamic page request budget reached.')
                jobs.append(asyncio.create_task(reply(message, True)))
            elif message.get("kind") == "result":
                html = message["html"].encode()
                if diagnostics is not None:
                    diagnostics.record('renderer_response', 'ok', response_bytes=len(html),
                                       resource_errors=len(errors))
                if len(html) > fetcher.settings.max_page_bytes or child.limited:
                    raise ProviderError("source_unavailable", "Rendered page exceeded its resource limit.")
                # Node emits results only after closing context/browser. Also
                # join the worker before returning, rather than killing its exit.
                with diagnostics.measure('node_exit') if diagnostics else nullcontext():
                    await process.wait()
                if process.returncode or child.limited:
                    raise ProviderError('source_unavailable', 'Dynamic listing could not be rendered.')
                return html, errors
        raise ProviderError("source_unavailable", "Dynamic listing could not be rendered.")
    finally:
        async def cleanup():
            for job in jobs:
                if not job.done():
                    job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)
            async def close_browser():
                process.stdin.write(b'{"kind":"close"}\n')
                await process.stdin.drain()
                if diagnostics is not None:
                    # The request reader has unwound. Drain bounded diagnostic
                    # messages during the existing one-second graceful budget.
                    while line := await process.stdout.readline():
                        message = json.loads(line)
                        if message.get('kind') == 'diagnostic':
                            diagnostics.accept_node(message, process.pid)
                await process.wait()
            await child.stop(graceful_close=close_browser, diagnostics=diagnostics)
        with diagnostics.measure('python_cleanup') if diagnostics else nullcontext():
            await finish_cleanup(cleanup())
