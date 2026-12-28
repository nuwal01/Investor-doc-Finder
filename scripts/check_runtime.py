"""Probe the actual local ASGI server and protected route; creates no accounts/data."""
import subprocess
import sys
import time

import httpx


def main():
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.api.app:app", "--host", "127.0.0.1", "--port", "8019"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        with httpx.Client(base_url="http://127.0.0.1:8019", timeout=1, trust_env=False) as client:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    raise RuntimeError("The local API exited before startup completed.")
                try:
                    response = client.get("/api/health")
                    break
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    time.sleep(0.25)
            else:
                raise RuntimeError("The local API did not start within fifteen seconds.")
            assert response.status_code == 200
            assert client.get("/api/history").status_code == 401
            print({"health_status": response.status_code, "health": response.json(), "protected_history_status": 401})
    finally:
        server.terminate()
        try:
            server.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.communicate()


if __name__ == "__main__":
    main()
