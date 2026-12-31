"""Bounded in-process execution. Durable history remains in Supabase."""
import asyncio
import time
from dataclasses import dataclass

from fastapi import HTTPException

from src.agent.state import Task, TaskStatus, SearchFilters
from src.memory.catalogue import CatalogueError
from src.tools import diagnostics
from src.runtime.limits import SearchAdmission


@dataclass
class TaskEntry:
    owner: str
    task: Task
    touched: float
    runner: asyncio.Task | None = None
    latest_user: object | None = None


class TaskManager:
    def __init__(self, services):
        self.services = services
        settings = services.settings
        self.capacity = getattr(settings, "max_tasks", 200)
        self.ttl = getattr(settings, "task_ttl_seconds", 3600)
        self.semaphore = asyncio.Semaphore(getattr(settings, "max_concurrent_tasks", 4))
        self.entries: dict[str, TaskEntry] = {}
        self.work_capacity = getattr(settings, 'max_concurrent_tasks', 4) + getattr(settings, 'max_queued_tasks', 8)
        self.admission = SearchAdmission(settings)
        self.closing = False

    def prune(self):
        now = time.monotonic()
        for key, entry in list(self.entries.items()):
            if entry.runner and entry.runner.done() and now - entry.touched > self.ttl:
                self.entries.pop(key, None)

    async def submit(self, user, query: str, bypass_report_cache: bool = False, filters: SearchFilters | None = None) -> Task:
        self.prune()
        if self.closing:
            raise HTTPException(503, 'The server is stopping. Please retry shortly.', headers={'Retry-After': '5'})
        active = sum(entry.owner == user.id and (entry.runner is None or not entry.runner.done()) for entry in self.entries.values())
        unfinished = sum(entry.runner is None or not entry.runner.done() for entry in self.entries.values())
        if unfinished >= self.capacity or active >= 5 or unfinished >= self.work_capacity:
            raise HTTPException(429, "Too many active searches. Please wait for a search to finish.", headers={'Retry-After': '10'})
        if not self.admission.admit(user.id):
            raise HTTPException(429, 'The search allowance has been reached. Please try later.', headers={'Retry-After': '3600'})
        # Reads (including another user's failed lookup) and rejected submissions
        # must not evict a completed result when the store is exactly full.
        if len(self.entries) >= self.capacity:
            oldest = min((e for e in self.entries.values() if e.runner and e.runner.done()),
                         key=lambda e: e.touched)
            self.entries.pop(oldest.task.id)
        task = Task(query=query, bypass_report_cache=bypass_report_cache, filters=filters or SearchFilters())
        task.note("Your search is queued.")
        entry = TaskEntry(user.id, task, time.monotonic())
        self.entries[task.id] = entry
        trace_token = diagnostics.bind(task.diagnostics, task._started)
        started = time.perf_counter()
        try:
            async with asyncio.timeout(getattr(self.services.settings, 'history_timeout_seconds', 5)):
                await self.services.personal.begin(user, task)
        except TimeoutError:
            self.entries.pop(task.id, None)
            raise HTTPException(503, 'Search history is temporarily unavailable.', headers={'Retry-After': '5'}) from None
        except BaseException:
            self.entries.pop(task.id, None)
            raise
        finally:
            diagnostics.record('history_start', started)
            diagnostics.reset(trace_token)
        # Shutdown or owner deletion can remove the reservation during the
        # history write. Never start an untracked runner after that await.
        if self.closing:
            self.entries.pop(task.id, None)
            raise HTTPException(503, 'The server is stopping. Please retry shortly.')
        if self.entries.get(task.id) is not entry:
            raise HTTPException(404, 'Search no longer available.')
        entry.runner = asyncio.create_task(self.execute(user, entry), name=f"idf-search-{task.id}")
        return task

    async def execute(self, user, entry):
        entry.task.stage_summary = diagnostics.summary(entry.task.diagnostics)
        trace_token = diagnostics.bind(entry.task.diagnostics, entry.task._started, entry.task.stage_summary)
        queued = time.perf_counter()
        acquired = False
        try:
            # History admission and semaphore wait share the finite queue budget.
            remaining = getattr(self.services.settings, 'queue_wait_seconds', 10) - (time.monotonic() - entry.touched)
            async with asyncio.timeout(max(0, remaining)):
                await self.semaphore.acquire()
                acquired = True
            diagnostics.record('task_queue_wait', queued)
            async with asyncio.timeout(self.services.settings.max_elapsed_seconds + 10):
                await self.services.agent.run(entry.task.query, task=entry.task)
        except asyncio.CancelledError:
            entry.task.finish(TaskStatus.FAILED, "The local server stopped this search. Please retry.")
            raise
        except TimeoutError:
            message = ('The search reached its time limit. Please try a more specific request.' if acquired else
                       'The search queue is busy and its waiting limit was reached. Please retry shortly.')
            entry.task.finish(TaskStatus.LIMIT_REACHED, message)
        except Exception:
            # Never send provider error bodies, keys, or internal exceptions to the browser.
            entry.task.finish(TaskStatus.FAILED, "The search could not finish. Please try again.")
        finally:
            if acquired:
                self.semaphore.release()
            entry.touched = time.monotonic()
            try:
                started = time.perf_counter()
                async with asyncio.timeout(getattr(self.services.settings, 'history_timeout_seconds', 5)):
                    await self.services.personal.finish(entry.latest_user or user, entry.task)
            except (CatalogueError, TimeoutError):
                entry.task.note("Search history could not be updated. Your result is still available here.")
            finally:
                entry.latest_user = None
                diagnostics.record('history_finish', started)
                diagnostics.record('execution_total', entry.task._started)
                entry.task.stage_summary = diagnostics.summary(entry.task.diagnostics)
                entry.task.diagnostics_complete = True
                diagnostics.reset(trace_token)

    def poll(self, user, task_id: str) -> Task:
        task = self.get(user.id, task_id)
        # A search may outlive a Clerk JWT. Only the verified owner may refresh it.
        entry = self.entries[task_id]
        if entry.runner and not entry.runner.done():
            entry.latest_user = user
        return task

    def get(self, owner: str, task_id: str) -> Task:
        self.prune()
        entry = self.entries.get(task_id)
        if entry is None or entry.owner != owner:
            raise HTTPException(404, "Search not found or expired. Check your history.")
        return entry.task

    async def discard(self, owner: str, task_id: str):
        entry = self.entries.get(task_id)
        if entry and entry.owner == owner:
            if entry.runner and not entry.runner.done():
                entry.runner.cancel()
                await asyncio.gather(entry.runner, return_exceptions=True)
            self.entries.pop(task_id, None)

    async def close(self):
        self.closing = True
        pending = [entry.runner for entry in self.entries.values() if entry.runner and not entry.runner.done()]
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        self.entries.clear()
