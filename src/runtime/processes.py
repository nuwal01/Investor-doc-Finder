"""Owned subprocess trees. Never pass server credentials to document workers."""
import asyncio
import os
import signal
import tempfile
from contextlib import asynccontextmanager, nullcontext
from pathlib import Path

from src.tools.errors import ProviderError


@asynccontextmanager
async def owned_directory(prefix, capacity):
    directory = tempfile.TemporaryDirectory(prefix=prefix)
    try:
        yield directory.name
    finally:
        async def cleanup():
            # Windows can retain filesystem locks briefly after a job reaches zero
            # active processes. Retry only this owned directory, for at most 2 s.
            for attempt in range(21):
                try:
                    directory.cleanup()
                    return
                except PermissionError:
                    if attempt == 20:
                        capacity.healthy = False
                        raise ProviderError('runtime_busy', 'Worker files could not be cleaned up.') from None
                    await asyncio.sleep(0.1)
        await finish_cleanup(cleanup())


def worker_environment(directory):
    allowed = {'PATH', 'SYSTEMROOT', 'WINDIR', 'HOME', 'USERPROFILE', 'LOCALAPPDATA',
               'APPDATA', 'LD_LIBRARY_PATH', 'PLAYWRIGHT_BROWSERS_PATH'}
    env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    # Tesseract requests explicit OpenMP teams; NUM_THREADS alone is not a cap.
    env.update(TMPDIR=str(directory), TEMP=str(directory), TMP=str(directory),
               PYTHONUTF8='1', OMP_NUM_THREADS='1', OMP_THREAD_LIMIT='1', OPENBLAS_NUM_THREADS='1')
    return env


class WindowsJob:
    """Kernel-owned descendants survive neither timeout nor parent exit."""
    def __init__(self, pid, memory_mb, cpu_seconds):
        import ctypes
        from ctypes import wintypes as w

        class Basic(ctypes.Structure):
            _fields_ = [('process_time', ctypes.c_int64), ('job_time', ctypes.c_int64),
                        ('flags', w.DWORD), ('minimum', ctypes.c_size_t), ('maximum', ctypes.c_size_t),
                        ('processes', w.DWORD), ('affinity', ctypes.c_size_t), ('priority', w.DWORD),
                        ('scheduling', w.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ('read', 'write', 'other', 'rb', 'wb', 'ob')]

        class Extended(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', IO), ('process_memory', ctypes.c_size_t),
                        ('job_memory', ctypes.c_size_t), ('peak_process', ctypes.c_size_t),
                        ('peak_job', ctypes.c_size_t)]

        self.api = ctypes.WinDLL('kernel32', use_last_error=True)
        self.api.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
        self.api.CreateJobObjectW.restype = w.HANDLE
        self.api.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        self.api.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        self.api.OpenProcess.restype = w.HANDLE
        self.api.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.api.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        self.api.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
        self.api.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        self.api.CloseHandle.argtypes = [w.HANDLE]
        self.process_handles = []
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError('Worker isolation could not be created')
        limits = Extended()
        # KILL_ON_JOB_CLOSE | JOB_MEMORY | JOB_TIME | ACTIVE_PROCESS |
        # DIE_ON_UNHANDLED_EXCEPTION (no interactive crash dialog in a worker).
        limits.basic.flags = 0x2000 | 0x200 | 0x4 | 0x8 | 0x400
        limits.basic.job_time = int(cpu_seconds * 10_000_000)
        limits.basic.processes = 64
        limits.job_memory = memory_mb * 1024 * 1024
        process = None
        try:
            if not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                raise OSError('Worker limits could not be set')
            process = self.api.OpenProcess(0x0100 | 0x0001, False, pid)
            if not process or not self.api.AssignProcessToJobObject(self.handle, process):
                raise OSError('Worker isolation could not be assigned')
        except BaseException:
            self.close()
            raise
        finally:
            if process:
                self.api.CloseHandle(process)

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None
        for handle in self.process_handles:
            self.api.CloseHandle(handle)
        self.process_handles.clear()

    def resume(self, pid):
        """Resume only after assignment, before a launcher can spawn descendants."""
        import ctypes
        from ctypes import wintypes as w

        class ThreadEntry(ctypes.Structure):
            _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('thread', w.DWORD),
                        ('owner', w.DWORD), ('priority', w.LONG), ('delta', w.LONG), ('flags', w.DWORD)]

        api = self.api
        api.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        api.CreateToolhelp32Snapshot.restype = w.HANDLE
        api.Thread32First.argtypes = [w.HANDLE, ctypes.POINTER(ThreadEntry)]
        api.Thread32Next.argtypes = [w.HANDLE, ctypes.POINTER(ThreadEntry)]
        api.OpenThread.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        api.OpenThread.restype = w.HANDLE
        api.ResumeThread.argtypes = [w.HANDLE]
        api.ResumeThread.restype = w.DWORD
        snapshot = api.CreateToolhelp32Snapshot(0x4, 0)  # TH32CS_SNAPTHREAD
        if snapshot == ctypes.c_void_p(-1).value:
            raise OSError('Worker startup could not be isolated')
        try:
            entry = ThreadEntry()
            entry.size = ctypes.sizeof(entry)
            present = api.Thread32First(snapshot, ctypes.byref(entry))
            for _ in range(65536):
                if not present:
                    break
                if entry.owner == pid:
                    thread = api.OpenThread(0x2, False, entry.thread)  # THREAD_SUSPEND_RESUME
                    if not thread:
                        raise OSError('Worker startup could not be resumed')
                    try:
                        if api.ResumeThread(thread) != 1:
                            raise OSError('Worker startup suspension was unexpected')
                        return
                    finally:
                        api.CloseHandle(thread)
                present = api.Thread32Next(snapshot, ctypes.byref(entry))
            raise OSError('Worker startup thread was unavailable')
        finally:
            api.CloseHandle(snapshot)

    def terminate(self):
        if not self.handle:
            return
        # ActiveProcesses may reach zero before asynchronous process teardown
        # releases Chromium's profile files. Retain synchronization handles
        # BEFORE termination makes those processes disappear from the job list.
        try:
            self._retain_processes()
        finally:
            if not self.api.TerminateJobObject(self.handle, 1):
                raise OSError('Worker termination failed')

    def _retain_processes(self):
        import ctypes
        from ctypes import wintypes as w

        class Pids(ctypes.Structure):
            _fields_ = [('assigned', w.DWORD), ('count', w.DWORD), ('ids', ctypes.c_size_t * 64)]

        info = Pids()
        if (not self.api.QueryInformationJobObject(self.handle, 3, ctypes.byref(info), ctypes.sizeof(info), None)
                or info.assigned != info.count or info.count > 64):
            raise OSError('Worker process ownership could not be confirmed')
        for pid in info.ids[:info.count]:
            handle = self.api.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE, never terminate by PID.
            if not handle:
                # It may have exited between enumeration and OpenProcess. Fail
                # closed on other errors rather than silently skip an owned child.
                if ctypes.get_last_error() == 87:  # ERROR_INVALID_PARAMETER: process no longer exists.
                    continue
                raise OSError('Worker process exit could not be observed')
            self.process_handles.append(handle)

    def empty(self):
        import ctypes
        from ctypes import wintypes as w

        class Accounting(ctypes.Structure):
            _fields_ = [(name, ctypes.c_int64) for name in ('user', 'kernel', 'period_user', 'period_kernel')] + [
                (name, w.DWORD) for name in ('faults', 'total', 'active', 'terminated')]

        info = Accounting()
        if not self.api.QueryInformationJobObject(self.handle, 1, ctypes.byref(info), ctypes.sizeof(info), None):
            raise OSError('Worker cleanup could not be confirmed')
        if info.active:
            return False
        for handle in self.process_handles:
            status = self.api.WaitForSingleObject(handle, 0)
            if status == 258:  # WAIT_TIMEOUT: teardown still in progress.
                return False
            if status != 0:  # WAIT_OBJECT_0 is the only confirmed exit.
                raise OSError('Worker process exit could not be confirmed')
        return True


async def finish_cleanup(awaitable):
    """Repeated caller cancellation cannot detach cleanup. Re-raise afterward."""
    task = asyncio.create_task(awaitable)
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled = True
    result = task.result()
    if cancelled:
        raise asyncio.CancelledError
    return result


class OwnedProcess:
    def __init__(self, process, capacity):
        self.process, self.capacity = process, capacity
        self.job = None
        self.monitor = None
        self.limited = False

    @classmethod
    async def start(cls, *command, capacity, directory, memory_mb, cpu_seconds, **kwargs):
        # A Windows venv launcher can spawn Python before the input handshake.
        # Suspend its first thread until Job assignment makes inheritance atomic.
        if os.name == 'nt':
            kwargs['creationflags'] = 0x4 | 0x08000000  # CREATE_SUSPENDED | CREATE_NO_WINDOW
        # Children also wait for input before processing untrusted work.
        launch = asyncio.create_task(asyncio.create_subprocess_exec(
            *command, env=worker_environment(directory), start_new_session=os.name != 'nt',
            stdin=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, **kwargs))
        try:
            process = await asyncio.shield(launch)
        except asyncio.CancelledError:
            async def stop_launch():
                child = cls(await launch, capacity)
                await child.stop()
            await finish_cleanup(stop_launch())
            raise
        child = cls(process, capacity)
        try:
            if os.name == 'nt':
                child.job = WindowsJob(process.pid, memory_mb, cpu_seconds)
                child.job.resume(process.pid)
            elif os.name == 'posix' and Path('/proc').is_dir():
                child.monitor = asyncio.create_task(child._monitor_linux(memory_mb, cpu_seconds))
            else:
                raise OSError('Unsupported worker isolation runtime')
        except BaseException:
            await finish_cleanup(child.stop())
            raise
        return child

    def _kill_tree(self):
        if self.job:
            self.job.terminate()
        elif os.name != 'nt':
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if self.process.returncode is None:
            try:
                self.process.kill()
            except ProcessLookupError:
                pass

    async def _monitor_linux(self, memory_mb, cpu_seconds):
        # Aggregate RSS/CPU across the owned session, including OCR/Chromium.
        # This is an enforcement backstop, not a replacement for container cgroups.
        ticks = os.sysconf('SC_CLK_TCK')
        page_size = os.sysconf('SC_PAGE_SIZE')
        cpu = {}
        try:
            while self.process.returncode is None:
                resident = count = scanned = 0
                for path in Path('/proc').iterdir():
                    if not path.name.isdecimal():
                        continue
                    scanned += 1
                    if scanned > 32768:
                        raise OSError('Process census limit')
                    try:
                        stat = (path / 'stat').read_text().rsplit(')', 1)[1].split()
                        if int(stat[3]) != self.process.pid:  # session ID
                            continue
                        count += 1
                        resident += int(stat[21]) * page_size
                        cpu[(path.name, stat[19])] = int(stat[11]) + int(stat[12])
                    except (FileNotFoundError, ProcessLookupError):
                        continue
                if (resident > memory_mb * 1024 * 1024 or sum(cpu.values()) > cpu_seconds * ticks
                        or count > 64 or len(cpu) > 256):
                    self.limited = True
                    self._kill_tree()
                    return
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            raise
        except Exception:
            self.capacity.healthy = False
            self.limited = True
            self._kill_tree()

    def _linux_session_active(self):
        # SIGKILL delivery is asynchronous. communicate() only waits for the
        # leader and its pipes, which an OCR grandchild need not inherit.
        for index, path in enumerate(Path('/proc').iterdir()):
            if index >= 32768:
                raise OSError('Process census limit')
            if not path.name.isdecimal():
                continue
            try:
                fields = (path / 'stat').read_bytes().rsplit(b')', 1)[-1].split()
            except (FileNotFoundError, ProcessLookupError):
                continue
            if len(fields) < 4:
                raise OSError('Incomplete process status')
            if fields[3] == str(self.process.pid).encode() and fields[0] != b'Z':
                return True
        return False

    async def stop(self, graceful_close=None, *, diagnostics=None):
        # Always kill the group/job, even when the direct child already exited.
        try:
            async with asyncio.timeout(5):
                # Browser protocol shutdown gets a slice of the existing cleanup
                # budget, with the resource monitor still enforcing its limits.
                if graceful_close and self.process.returncode is None:
                    try:
                        with diagnostics.measure('cleanup_graceful') if diagnostics else nullcontext():
                            async with asyncio.timeout(1):
                                await graceful_close()
                    except (TimeoutError, OSError):
                        pass
                with diagnostics.measure('cleanup_terminate') if diagnostics else nullcontext():
                    self._kill_tree()
                with diagnostics.measure('cleanup_communicate') if diagnostics else nullcontext():
                    await self.process.communicate()
                if self.job:
                    with diagnostics.measure('cleanup_job_wait') if diagnostics else nullcontext():
                        while not self.job.empty():
                            await asyncio.sleep(0.02)
                elif os.name == 'posix' and Path('/proc').is_dir():
                    while self._linux_session_active():
                        await asyncio.sleep(0.02)
        except (TimeoutError, OSError):
            self.capacity.healthy = False
            raise ProviderError('runtime_busy', 'Worker cleanup failed; the service needs a restart.') from None
        finally:
            if self.monitor:
                self.monitor.cancel()
                await asyncio.gather(self.monitor, return_exceptions=True)
            if self.job:
                self.job.close()
