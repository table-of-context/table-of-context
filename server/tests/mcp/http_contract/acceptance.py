"""Run live acceptance on disposable PostgreSQL databases created from a local demo."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from tests.http_catalogue import catalogue
from tests.mcp.http_contract.coverage_receipts import reconcile

SERVER = Path(__file__).resolve().parents[3]


def run(baseline: str, *, allow_missing_embedding: bool):
    # Keep one run's evidence together without accepting receipts from earlier invocations.
    output = SERVER.parent / "test-results" / "mcp-acceptance" / baseline / uuid4().hex
    output.mkdir(parents=True)
    print(output, flush=True)
    reports = []
    suites = [
        (
            "contracts",
            ["tests/mcp/http_contract", "tests/external_applications/http_contract"],
        ),
        ("demo", ["tests/mcp/http_contract/demo_http.py"]),
        ("rest", ["tests/external_applications/demo_http.py"]),
    ]
    if not allow_missing_embedding:
        # The test collection must be provisioned from the template before cloning.
        suites.append(("semantic", ["tests/mcp/http_contract/semantic_demo_http.py"]))
    for label, paths in suites:
        # Each seeded workflow starts with the same demo and its own lifecycle records.
        report = output / f"{label}.xml"
        with catalogue(seed=label != "contracts") as database:
            print(f"Running {label}", flush=True)
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-ra",
                    "--tb=short",
                    f"--junitxml={report}",
                    f"--basetemp={output / label}",
                    "-o",
                    f"cache_dir={output / 'cache'}",
                    *paths,
                ],
                cwd=SERVER,
                check=True,
                env={
                    **os.environ,
                    "DB_NAME": database,
                    "TOC_MCP_TEST_BASELINE": baseline,
                },
            )
        reports.append(report)
    reconcile(reports, output, allow_missing_embedding=allow_missing_embedding)


if __name__ == "__main__":
    # Offline runs require an explicit acknowledgement of the human similarity gap.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", choices=["modern", "legacy"], required=True)
    parser.add_argument("--allow-missing-embedding", action="store_true")
    args = parser.parse_args()
    run(args.baseline, allow_missing_embedding=args.allow_missing_embedding)
