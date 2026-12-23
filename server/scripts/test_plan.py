"""Opt-in pytest plugin. Plain pytest remains an unfiltered reference run."""

import json
import time
from pathlib import Path

import pytest

from scripts.test_timings import HISTORY, RESULTS, fingerprint, partition


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--toc-workers", type=int, default=1)
    parser.addoption("--toc-index", type=int, default=0)
    parser.addoption(
        "--toc-suite",
        choices=("full", "unit", "integration", "seeds", "slow"),
        default="full",
    )
    parser.addoption("--toc-output", type=Path, default=RESULTS / "backend")


def is_unit(item: pytest.Item) -> bool:
    """Conservative split for feedback. Both sides still run against PostgreSQL."""
    file = item.nodeid.split("::")[0]
    fixtures = set(getattr(item, "fixturenames", ()))
    return not (
        file.endswith(("_mysql.py", "_postgresql.py", "_browser.py"))
        or file.startswith(("tests/migrations/", "tests/scripts/"))
        or fixtures.intersection(
            {
                "db",
                "client",
                "world",
                "mysql_catalogue",
                "migration_catalogue",
                "catalogue",
                "committed_catalogue",
            }
        )
    )


def selected(item: pytest.Item, suite: str) -> bool:
    if suite == "full":
        return True
    if suite in ("unit", "integration"):
        return is_unit(item) == (suite == "unit")
    file = item.nodeid.split("::")[0]
    seed = file.startswith("tests/scripts/") and (
        "seed" in file or "/test_reference_data" in file
    )
    return (
        seed
        if suite == "seeds"
        else file.startswith(("tests/scripts/", "tests/migrations/"))
        or file.endswith("_browser.py")
    )


class Performance:
    def __init__(self, config: pytest.Config) -> None:
        self.start = time.monotonic()
        self.index = config.option.toc_index
        self.count = config.option.toc_workers
        self.directory = Path(config.option.toc_output)
        self.inventory = ""
        self.tests: dict[str, dict[str, float]] = {}
        self.skipped: set[str] = set()
        self.completed: list[str] = []

    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(
        self, config: pytest.Config, items: list[pytest.Item]
    ) -> None:
        suite = config.option.toc_suite
        nodes = [i.nodeid for i in items if selected(i, suite)]
        if len(set(nodes)) != len(nodes) or not 0 <= self.index < self.count:
            raise pytest.UsageError("Duplicate node IDs or invalid worker index")
        history = json.loads(HISTORY.read_text()) if HISTORY.exists() else {}
        assignment = partition(nodes, self.count, history)
        self.inventory = fingerprint(nodes)
        self.tests = {n: {} for n in nodes if assignment[n] == self.index}
        config.hook.pytest_deselected(
            items=[i for i in items if i.nodeid not in self.tests]
        )
        items[:] = [i for i in items if i.nodeid in self.tests]

        # Move affected modules to the front without splitting shared fixtures or
        # removing unrelated tests from the required pull request suite.
        changes = RESULTS / "changed.paths"
        if changes.is_file():
            paths = changes.read_text(errors="replace").split("\0")
            changed = {
                path.removeprefix("server/")
                for path in paths
                if path.startswith("server/tests/")
            }
            areas = {
                path.split("/")[2] for path in paths if path.startswith("server/app/")
            }

            def priority(item: pytest.Item) -> bool:
                file = item.nodeid.split("::")[0]
                return file not in changed and file.split("/")[1] not in areas

            items.sort(key=priority)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.nodeid not in self.tests:
            return
        self.tests[report.nodeid][report.when] = report.duration
        if report.skipped:
            self.skipped.add(report.nodeid)
        if report.when == "teardown":
            self.completed.append(report.nodeid)

    def pytest_sessionfinish(self, exitstatus: int) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / f"worker-{self.index}.json").write_text(
            json.dumps(
                {
                    "tests": self.tests,
                    "completed": self.completed,
                    "skipped": sorted(self.skipped),
                    "index": self.index,
                    "count": self.count,
                    "inventory": self.inventory,
                    "elapsed": time.monotonic() - self.start,
                    "exit": int(exitstatus),
                }
            )
        )


def pytest_configure(config: pytest.Config) -> None:
    config.pluginmanager.register(Performance(config))
