"""Regression coverage for partitioning, timing publication and browser inventory."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.browser_coverage import verify
from server.scripts.test_timings import PRIMARY, combine, fingerprint, partition


class TestPlanning(unittest.TestCase):
    def test_duration_balancing_and_module_locality(self):
        nodes = ["a::one", "a::two", "b::one", "c::one", "d::one"]
        history = dict(zip(nodes, (3, 5, 6, 4, 2), strict=True))
        plan = partition(nodes, 2, history)
        self.assertEqual(plan, partition(nodes[::-1], 2, history))
        self.assertEqual(plan["a::one"], plan["a::two"])
        self.assertEqual(
            [sum(history[node] for node in nodes if plan[node] == i) for i in range(2)],
            [10, 10],
        )

    def test_exact_database_and_new_files(self):
        fixed = [file + "::case" for file in PRIMARY]
        plan = partition(fixed + ["tests/new.py::new"], 2, {})
        self.assertTrue(all(plan[node] == 0 for node in fixed))
        self.assertEqual(plan["tests/new.py::new"], 1)
        with self.assertRaises(ValueError):
            partition(["invalid"], 2, {"invalid": float("nan")})

    def test_only_complete_results_refresh_timings(self):
        root = Path(__file__).resolve().parents[2] / "test-results" / "planning"
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            directory = Path(tmp)
            history = directory / "history.json"
            history.write_text('{"b": 27}')
            for i, name in enumerate(("a", "b")):
                report = {
                    "index": i,
                    "count": 2,
                    "exit": 0,
                    "inventory": fingerprint(["a", "b"]),
                    "tests": {name: {"setup": 1, "call": 2}},
                    "completed": [name],
                    "skipped": [name] if i else [],
                    "elapsed": 4,
                }
                (directory / f"worker-{i}.json").write_text(json.dumps(report))
            self.assertIn("2 unique tests", combine(directory, 2, history))
            self.assertEqual(json.loads(history.read_text()), {"a": 3, "b": 27})
            for bad in (
                {"completed": []},
                {"tests": {"a": {}}},
                {"inventory": "other"},
                {"exit": 1},
            ):
                (directory / "worker-1.json").write_text(json.dumps({**report, **bad}))
                with self.assertRaises(ValueError):
                    combine(directory, 2, history)

    def test_browser_omission_and_duplicates_fail(self):
        def report(*ids):
            return {
                "specs": [
                    {
                        "id": key,
                        "tests": [{"projectId": "", "results": [{"status": "passed"}]}],
                    }
                    for key in ids
                ],
                "errors": [],
                "stats": {"unexpected": 0, "skipped": 0, "flaky": 0, "duration": 12},
            }

        expected = report("a", "b")
        self.assertIn("2 cases", verify(expected, [report("a"), report("b")]))
        for shards in ([report("a")], [report("a"), report("a")]):
            with self.assertRaises(ValueError):
                verify(expected, shards)
