"""Audit Playwright shard membership against a separate unfiltered collection."""

import json
import os
import sys
from pathlib import Path


def inventory(report):
    def visit(suite):
        for spec in suite.get("specs", []):
            for test in spec["tests"]:
                yield (spec["id"], test["projectId"]), test
        for child in suite.get("suites", []):
            yield from visit(child)

    return list(visit(report))


def verify(expected, partitions):
    wanted = sorted(key for key, _ in inventory(expected))
    actual = [pair for part in partitions for pair in inventory(part)]
    if not wanted or sorted(key for key, _ in actual) != wanted:
        raise ValueError("Browser partitions differ from the unfiltered inventory")
    if not any(test.get("results") for _, test in actual):
        raise ValueError("The browser run contains no executed cases")
    if any(part["errors"] or part["stats"]["unexpected"] for part in partitions):
        raise ValueError("A browser partition reported errors")
    counts = [len(inventory(part)) for part in partitions]
    times = [round(part["stats"]["duration"] / 1000, 1) for part in partitions]
    skipped = sum(part["stats"]["skipped"] for part in partitions)
    flaky = sum(part["stats"]["flaky"] for part in partitions)
    return (
        f"### Playwright coverage\n{len(wanted)} cases across {counts}. "
        f"{skipped} skipped, {flaky} flaky. Shard durations in seconds {times}.\n"
    )


if __name__ == "__main__":
    root = Path("test-results/performance")
    result = verify(
        json.loads((root / "inventory.json").read_text()),
        [
            json.loads((root / f"browser-{i}.json").read_text())
            for i in range(1, int(sys.argv[1]) + 1)
        ],
    )
    print(result)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a") as summary:
            summary.write(result)
