"""Verify every application operation and the seeded catalogue on both public mounts."""

import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from tests.external_applications.http_contract.coverage_receipts import matrix
from tests.http_catalogue import catalogue


def run() -> None:
    # Each invocation writes independent evidence. Never reuse an earlier passing report.
    server = Path(__file__).resolve().parents[2]
    output = server.parent / "test-results" / "application-acceptance" / uuid4().hex
    output.mkdir(parents=True)
    print(output, flush=True)
    for label, prefix in (("canonical", ""), ("proxy", "/api")):
        for suite, seed in (("http_contract", False), ("demo_http.py", True)):
            # Reset both the lifecycle fixtures and the seeded reads between mounts.
            name = label + ("-demo" if seed else "")
            with catalogue(seed=seed) as database:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "-ra",
                        "--tb=short",
                        f"--junitxml={output / name}.xml",
                        f"--basetemp={output / name}",
                        "-o",
                        f"cache_dir={output / 'cache'}",
                        f"tests/external_applications/{suite}",
                    ],
                    cwd=server,
                    check=True,
                    env={
                        **os.environ,
                        "DB_NAME": database,
                        "TOC_HTTP_API_PREFIX": prefix,
                    },
                )
    report = matrix(output / "canonical.xml", output / "proxy.xml")
    (output / "operation-matrix.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    run()
