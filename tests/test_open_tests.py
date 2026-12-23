import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lab import bench, catalog, open_tests as o

CHECK = '''import numpy as np
def check(candidate):
    inputs = [[1, 2], [3, 4]]
    results = [3, 7]
    for i, (inp, exp) in enumerate(zip(inputs, results)):
        assertion(candidate(*inp), exp, 0)
'''
ROW = {"task_id": "HumanEval/900", "entry_point": "add", "prompt": "def add(a, b):\n",
       "canonical_solution": "    return a + b\n", "test": CHECK}


class OpenTests(unittest.TestCase):
    def test_values_survive_the_sandbox_format(self):
        for x in (None, True, 1, -2**70, 1.5, "é", (1, [2]), {3, 4}, {1: ("a",), "b": None}, [float("inf")]):
            back = o.unpack(json.loads(json.dumps(o.pack(x), allow_nan=False)))
            self.assertEqual(back, x)
            self.assertIs(type(back), type(x))
        with self.assertRaises(TypeError):
            o.pack(object())

    def test_comparison_matches_upstream_rules(self):
        self.assertTrue(o.same(0.1 + 0.2, 0.3, 0))
        self.assertTrue(o.same([1, 2.0], [1.0, 2.0], 0))
        self.assertFalse(o.same(1.01, 1.0, 0))
        self.assertFalse(o.same((1, 2), [1, 2], 0))
        self.assertFalse(o.same(1, float("inf"), 1e-6))
        self.assertFalse(o.same(None, 1.0, 1e-6))
        self.assertFalse(o.same([1.0], [1.0, 2.0], 1e-6))
        self.assertFalse(o.same(10**400, 1.0, 1e-6))

    def test_root_rule(self):
        self.assertTrue(o.root([1, 2], -0.5))
        for wrong in (0.5, None, "x", float("nan"), float("inf")):
            self.assertFalse(o.root([1, 2], wrong))

    def test_downloaded_test_is_read_as_data(self):
        task = o.parse(ROW)
        self.assertEqual((task["inputs"], task["results"], task["rule"]), ([[1, 2], [3, 4]], [3, 7], "equal"))
        with self.assertRaises(ValueError):
            o.parse(dict(ROW, test=CHECK.replace("[3, 7]", "[__import__('os').getcwd(), 7]")))
        with self.assertRaises(ValueError):
            o.parse(dict(ROW, test=CHECK.replace("[3, 7]", "[3]")))

    def test_grading_keeps_answers_outside(self):
        task = o.parse(ROW)
        with patch.object(bench, "sandbox", return_value=("ok", [3, 7])) as box:
            self.assertEqual(o.grade(task, "code"), "pass")
            self.assertNotIn("results", box.call_args.args[1])
        for reply, outcome in ((("ok", [3, 8]), "wrong"), (("ok", [3]), "invalid_output"),
                               (("ok", [{"x": 1}, 7]), "invalid_output"), (("timeout", None), "timeout")):
            with patch.object(bench, "sandbox", return_value=reply):
                self.assertEqual(o.grade(task, "code"), outcome)

    def test_changed_download_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.jsonl"
            path.write_text("changed")
            with self.assertRaises(ValueError):
                o.fetch(path)

    def report(self, root):
        folder = Path(root) / "example/open-01"
        folder.mkdir(parents=True)
        p = o.protocol()
        run = dict(p, author="@example", utc="2026-12-22T00:00:00+00:00", candidate="m", task_count=164, workers=1,
                   harness_commit="a" * 40, harness_clean=True, inference_wall_seconds=1.0, reasoning="default")
        rows = [dict(task=t, model="m", protocol=p["digest"], outcome="pass", passed=True, format="raw", finish="stop",
                     seconds=1, returned_model="m", input_tokens=1, output_tokens=1) for t in o.IDS]
        info = dict(name="example", model="m", hardware="h", runtime="r", commit="a" * 40, ai_assistance="none")
        return folder, run, rows, info

    def test_reports_stay_apart_from_core(self):
        with tempfile.TemporaryDirectory() as d:
            folder, run, rows, info = self.report(d)

            def write(run=run, rows=rows, info=info):
                (folder / "run.json").write_text(json.dumps(run))
                (folder / "credit.json").write_text(json.dumps(info))
                (folder / "candidate.jsonl").write_text("\n".join(map(json.dumps, rows)))
            write()
            found = catalog.reports(Path(d))
            core, opened = found["core-v2"], found[o.SUITE]
            self.assertEqual((core, len(opened), opened[0]["passed"]), ([], 1, 164))
            self.assertEqual(catalog.build(Path(d)), [])
            bad = copy.deepcopy(rows)
            bad[0]["outcome"] = "wrong"
            for change in (dict(rows=rows[1:]), dict(rows=bad), dict(run=dict(run, reasoning="")),
                           dict(run=dict(run, revision="b" * 40)), dict(info=dict(info, commit="b" * 40))):
                write(**change)
                with self.assertRaises(ValueError):
                    catalog.reports(Path(d))

    def test_totals_page_uses_only_validated_reports(self):
        found = catalog.reports(catalog.ROOT / "reports")
        core, opened = found["core-v2"], found[o.SUITE]
        data = catalog.totals(found)
        self.assertEqual((data["core"]["tasks"], data["core"]["cases"]), (18, 189))
        self.assertEqual((data["open"]["tasks"], data["open"]["cases"]), (164, o.CASES))
        page = (catalog.ROOT / "docs/results.html").read_text()
        self.assertIn("assets/results.js", page)
        self.assertNotIn('href="#runs"', page)

    def test_home_page_results_come_from_reports(self):
        page = (catalog.ROOT / "docs/index.html").read_text()
        self.assertIn("assets/live.js", page)
        self.assertNotRegex(page, r"\d+ / 18 passed|77\.8%")
        for run in catalog.reports(catalog.ROOT / "reports")["core-v2"]:
            self.assertEqual(len(run["tasks"]), 18)
            self.assertEqual(sum(t[3] == "pass" for t in run["tasks"]), run["passed"])
            self.assertEqual(sum(t[1] and t[3] == "pass" for t in run["tasks"]), run["original"])


if __name__ == "__main__":
    unittest.main()
