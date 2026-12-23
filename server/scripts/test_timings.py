"""Deterministic duration-balanced pytest partitions and coverage receipts."""

import hashlib
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "test-results" / "performance"
HISTORY = RESULTS / "history.json"

# These tests opt in to an exact database name. Local worker zero retains it.
PRIMARY = {
    "tests/data_quality/test_asset_quality_detail_postgresql.py",
    "tests/scripts/test_demo_domain_architecture_mysql.py",
    "tests/scripts/test_data_use_contract_odcs_seed_mysql.py",
}


def initial_seconds(node: str) -> float:
    """Cold-start estimates only. Replace with observed wall time after the first run."""
    file, _, test = node.partition("::")
    if file.endswith("/test_seed_bootstrap_mysql.py") and (
        "demo" in test or "test_empty_database_full_seed_and_rerun" in test
    ):
        return 1800
    if file.startswith("tests/scripts/") and file.endswith("_mysql.py"):
        return 75
    if file.startswith("tests/migrations/"):
        return 4
    return 2 if file.endswith(("_mysql.py", "_postgresql.py")) else 0.1


def group(node: str) -> str:
    file, _, test = node.partition("::")
    # Keep module fixtures together except independent, costly seed rehearsals.
    if file.endswith(
        ("/test_seed_bootstrap_mysql.py", "/test_reference_data_mysql.py")
    ):
        return file + "::" + test.split("[")[0]
    return file


def partition(
    nodes: list[str], count: int, history: dict[str, float]
) -> dict[str, int]:
    if count < 1:
        raise ValueError("Expected at least one worker")
    weights: dict[str, float] = {}
    for node in nodes:
        key = group(node)
        seconds = history.get(node, initial_seconds(node))
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError(f"Invalid timing for {node}")
        weights[key] = weights.get(key, 0) + max(0.001, seconds)
    loads = [0.0] * count
    owners = {}
    for key in sorted(weights, key=lambda k: (k not in PRIMARY, -weights[k], k)):
        index = 0 if key in PRIMARY else min(range(count), key=loads.__getitem__)
        owners[key] = index
        loads[index] += weights[key]
    return {node: owners[group(node)] for node in nodes}


def fingerprint(nodes: list[str]) -> str:
    return hashlib.sha256(json.dumps(sorted(nodes)).encode()).hexdigest()


def combine(directory: Path, count: int, history: Path | None = None) -> str:
    """Reject missing, overlapping or divergent collections before publishing timings."""
    reports = [
        json.loads((directory / f"worker-{i}.json").read_text()) for i in range(count)
    ]
    nodes = [n for report in reports for n in report["tests"]]
    if not nodes or len(set(nodes)) != len(nodes):
        raise ValueError("Empty or duplicated test selection")
    digest = fingerprint(nodes)
    for i, report in enumerate(reports):
        if (
            report["index"] != i
            or report["count"] != count
            or report["inventory"] != digest
            or report["exit"] != 0
        ):
            raise ValueError(f"Incomplete or inconsistent worker {i}")
        if sorted(report["completed"]) != sorted(report["tests"]):
            raise ValueError(f"Worker {i} did not finish its selection")
    durations = {n: t for r in reports for n, t in r["tests"].items()}
    previous = json.loads(history.read_text()) if history and history.exists() else {}
    skipped = {n for r in reports for n in r["skipped"]}
    measured = {
        n: round(sum(t.values()), 6) for n, t in durations.items() if n not in skipped
    }
    if history:
        history.parent.mkdir(parents=True, exist_ok=True)
        tmp = history.with_suffix(".tmp")
        tmp.write_text(json.dumps({**previous, **measured}, sort_keys=True))
        tmp.replace(history)
    times = [round(r["elapsed"], 2) for r in reports]
    modules: Counter[str] = Counter()
    for node, elapsed in measured.items():
        modules[node.split("::")[0]] += elapsed
    # Compare like cases only. These are diagnostics, never reasons to skip tests.
    regressions = [
        node
        for node, elapsed in measured.items()
        if node in previous and elapsed >= max(previous[node] * 2, previous[node] + 5)
    ]
    balance = sum(times) / (count * max(max(times), 0.01))
    lines = [
        "## PostgreSQL test performance",
        f"{len(nodes)} unique tests, {len(skipped)} skipped. Worker times in seconds {times}.",
        "",
        f"Mean worker duration as a share of the longest worker {balance:.1%}.",
        "",
        "| Slowest modules | Total seconds |",
        "|---|---:|",
        *[
            f"| `{module}` | {elapsed:.2f} |"
            for module, elapsed in modules.most_common(10)
        ],
        "",
        "| Slowest cases | Setup | Call | Teardown | Previous total |",
        "|---|---:|---:|---:|---:|",
    ]
    for node in sorted(measured, key=measured.__getitem__, reverse=True)[:15]:
        phases = " | ".join(
            f"{durations[node].get(k, 0):.2f}" for k in ("setup", "call", "teardown")
        )
        label = node.replace("|", "/").replace("`", "'")
        lines.append(f"| `{label}` | {phases} | {previous.get(node, '—')} |")
    if regressions:
        lines.extend(["", "### At least twice as slow and five seconds longer"])
        for node in sorted(
            regressions, key=lambda n: measured[n] - previous[n], reverse=True
        )[:10]:
            lines.append(
                f"- `{node}` grew from {previous[node]:.2f}s to {measured[node]:.2f}s"
            )
    text = "\n".join(lines) + "\n"
    (directory / "summary.md").write_text(text)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a") as summary:
            summary.write(text)
    return text


if __name__ == "__main__":
    print(combine(RESULTS / "backend", int(sys.argv[1]), HISTORY))
