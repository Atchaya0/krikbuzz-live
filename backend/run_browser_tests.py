"""Start isolated backend and frontend preview, run Playwright, then stop both."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def wait_for(url, process):
    deadline = time.monotonic()+30
    while time.monotonic()<deadline:
        if process.poll() is not None:
            raise RuntimeError("Test server stopped before becoming ready")
        try:
            with urllib.request.urlopen(url,timeout=2):
                return
        except OSError:
            time.sleep(.2)
    raise RuntimeError(f"Test server not ready: {url}")


def unused_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    env = os.environ.copy()
    env.setdefault("JWT_SECRET",secrets.token_urlsafe(48))
    # Always isolate local browser fixtures from user data.
    local = ROOT / ".local"
    local.mkdir(exist_ok=True)
    env["DATABASE_URL"] = "sqlite+aiosqlite:///"+(local / f"browser-{uuid4().hex}.db").as_posix()
    backend_port, frontend_port = unused_port(), unused_port()
    env["CORS_ORIGINS"] = f"http://localhost:{frontend_port}"
    env["EXTERNAL_TEST_SERVERS"] = "1"
    env["TEST_FRONTEND_URL"] = f"http://localhost:{frontend_port}"
    env["VITE_API_URL"] = f"http://127.0.0.1:{backend_port}"
    env["REDIS_URL"]=""
    env["VAPID_PUBLIC_KEY"]=""
    if env.get("RUN_LIVE_AI") != "1":
        env["AI_API_KEY"]=""
    subprocess.run(["npm.cmd" if os.name == "nt" else "npm", "run", "build"], cwd=FRONTEND, env=env, check=True)
    subprocess.run([sys.executable,"-m","alembic","upgrade","head"],cwd=BACKEND,env=env,check=True)
    processes=[]
    try:
        backend=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:factory","--factory","--host","127.0.0.1","--port",str(backend_port)],cwd=BACKEND,env=env)
        processes.append(backend)
        wait_for(f"http://127.0.0.1:{backend_port}/api/health",backend)
        frontend=subprocess.Popen(["node","node_modules/vite/bin/vite.js","preview","--host","localhost","--port",str(frontend_port),"--strictPort"],cwd=FRONTEND,env=env)
        processes.append(frontend)
        wait_for(f"http://localhost:{frontend_port}",frontend)
        return subprocess.run(["node","node_modules/@playwright/test/cli.js","test"],cwd=FRONTEND,env=env).returncode
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__=="__main__":
    raise SystemExit(main())
