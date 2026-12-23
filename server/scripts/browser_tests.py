"""Run Playwright against an owned Vite instance and disposable API."""

import os
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from scripts.test_timings import RESULTS, ROOT
from scripts.test_workers import admin, stop


def start(
    stack: ExitStack,
    directory: Path,
    name: str,
    command: list[str],
    cwd: Path,
    env: dict[str, str],
) -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log = stack.enter_context((directory / f"{name}.log").open("w"))
    child = subprocess.Popen(
        [*command, "--host", "127.0.0.1", "--port", str(port)],
        cwd=cwd,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    stack.callback(stop, child)
    for _ in range(600):
        if child.poll() is not None:
            break
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return f"http://127.0.0.1:{port}"
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"{name} failed to start, see {log.name}")


def run(task: str, args: list[str]) -> int:
    if (
        task not in ("test:e2e", "test:visual")
        or os.getenv("ENV") != "test"
        or os.getenv("DB_HOST") != "127.0.0.1"
    ):
        raise RuntimeError("Expected the local test profile or a disposable CI service")
    client = ROOT / "client"
    directory = RESULTS / "browser" / uuid4().hex
    directory.mkdir(parents=True)
    env = dict(
        os.environ,
        E2E_ARTIFACT_DIR=str(directory / "evidence"),
        PLAYWRIGHT_JSON_OUTPUT_FILE=str(directory / "results.json"),
    )
    with ExitStack() as stack:
        if env.get("DB_NAME") == "catalog_test":
            database = f"toc_browser_{uuid4().hex}_test"
            admin(f"CREATE DATABASE {database} OWNER catalog TEMPLATE template0")
            stack.callback(admin, f"DROP DATABASE {database} WITH (FORCE)")
            env["DB_NAME"] = database
        elif (
            env.get("DB_NAME") != "catalog_browser_test"
            or env.get("GITHUB_ACTIONS") != "true"
        ):
            raise ValueError("Unexpected browser database")
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True
        )
        env["TABLE_OF_CONTEXT_API_TARGET"] = start(
            stack,
            directory,
            "api",
            [sys.executable, "-m", "uvicorn", "app.main:app", "--lifespan", "off"],
            ROOT / "server",
            env,
        )
        env["E2E_BASE_URL"] = start(
            stack,
            directory,
            "vite",
            ["node_modules/.bin/vite", "--strictPort", "--bypass-lock"],
            client,
            env,
        )
        print(f"Browser results in {directory}", flush=True)
        return subprocess.call(
            [
                "npm",
                "run",
                task,
                "--",
                "--workers",
                env.get("TOC_BROWSER_WORKERS", "2"),
                "--update-snapshots=none",
                "--reporter=line,json",
                "--output",
                str(directory / "artifacts"),
                *args,
            ],
            cwd=client,
            env=env,
        )


if __name__ == "__main__":
    sys.exit(run(sys.argv[1], sys.argv[2:]))
