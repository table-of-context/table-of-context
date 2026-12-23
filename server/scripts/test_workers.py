"""Launch local test workers. Each extra worker owns a disposable PostgreSQL clone."""

import os
import signal
import subprocess
import sys
import time
from contextlib import ExitStack
from uuid import uuid4

from scripts.test_timings import HISTORY, RESULTS, ROOT, combine


def admin(sql: str) -> None:
    # Only the test container's postgres role can create databases. Application
    # credentials stay unprivileged, even on an already provisioned volume.
    subprocess.run(
        [
            "docker",
            "compose",
            "-p",
            "toc-test",
            "-f",
            str(ROOT / "compose.yaml"),
            "-f",
            str(ROOT / "scripts/local-db.yaml"),
            "exec",
            "-T",
            "db",
            "psql",
            "-X",
            "-U",
            "postgres",
            "-d",
            "postgres",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            sql,
        ],
        check=True,
    )


def provision(stack: ExitStack, count: int) -> list[dict[str, str]]:
    # Keep catalog_test for exact-name integration checks, including explicit opt-ins.
    workers: list[dict[str, str]] = [{}]
    if count == 1:
        return workers
    token = uuid4().hex
    schema = f"table_of_context_fixture_{token}"
    template = f"toc_{token}_template_test"
    admin(f"CREATE DATABASE {template} OWNER catalog TEMPLATE template0")
    stack.callback(admin, f"DROP DATABASE {template} WITH (FORCE)")
    env = dict(os.environ, DB_NAME=template)
    subprocess.run(
        [sys.executable, "-m", "scripts.test_workers", "prepare"], env=env, check=True
    )
    for i in range(1, count):
        name = f"toc_{token}_{i}_test"
        admin(f"CREATE DATABASE {name} OWNER catalog TEMPLATE {template}")
        stack.callback(admin, f"DROP DATABASE {name} WITH (FORCE)")
        workers.append({"DB_NAME": name, "TOC_TEMPLATE_SCHEMA": schema})
    return workers


def prepare() -> None:
    import re

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from app.core.database.session import engine

    match = re.fullmatch(r"toc_([0-9a-f]{32})_template_test", engine.url.database or "")
    if not match:
        raise ValueError("Expected a disposable template")
    schema = "table_of_context_fixture_" + match[1]
    with engine.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
        conn.execute(text(f"SET LOCAL search_path TO {schema}"))
        config = Config("alembic.ini")
        config.attributes.update(connection=conn, fixture_schema=schema)
        command.upgrade(config, "head")
    engine.dispose()


def stop(child: subprocess.Popen) -> None:
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def run(suite: str, selectors: list[str]) -> int:
    if suite not in {"unit", "integration", "seeds", "slow", "full", "changed", "fast"}:
        raise ValueError("Unknown test suite")
    if (
        os.getenv("ENV") != "test"
        or os.getenv("DB_NAME") != "catalog_test"
        or os.getenv("DB_HOST") != "127.0.0.1"
    ):
        raise RuntimeError(
            "Run through scripts/local.sh against the local test service"
        )
    count = int(
        os.getenv(
            "TOC_WORKERS", "1" if selectors or suite in {"fast", "changed"} else "2"
        )
    )
    if not 1 <= count <= 16:
        raise ValueError("TOC_WORKERS must be between 1 and 16")
    start = time.monotonic()
    directory = RESULTS / suite / uuid4().hex
    directory.mkdir(parents=True)
    print(f"Test logs and timings in {directory}", flush=True)
    with ExitStack() as stack:
        workers = provision(stack, count)
        processes = []
        for i, overrides in enumerate(workers):
            args = [
                sys.executable,
                "-m",
                "pytest",
                "-c",
                "pyproject.toml",
                "-p",
                "scripts.test_plan",
                "--durations=20",
                "--toc-workers",
                str(count),
                "--toc-index",
                str(i),
                "--toc-output",
                str(directory),
                "--toc-suite",
                "full" if suite in {"fast", "changed"} else suite,
                *selectors,
            ]
            log = (
                stack.enter_context((directory / f"worker-{i}.log").open("w"))
                if count > 1
                else None
            )
            child = subprocess.Popen(
                args,
                env={**os.environ, **overrides},
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            stack.callback(stop, child)
            processes.append(child)
        results = [child.wait() for child in processes]
        if any(results):
            for i, result in enumerate(results):
                if result and count > 1:
                    print((directory / f"worker-{i}.log").read_text()[-4000:])
            return 1
        print(
            combine(
                directory, count, HISTORY if suite == "full" and not selectors else None
            )
        )
    print(
        f"Total elapsed including provisioning and cleanup: {time.monotonic() - start:.1f}s"
    )
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    else:
        signal.signal(signal.SIGTERM, signal.default_int_handler)
        sys.exit(run(sys.argv[1], sys.argv[2:]))
