import json
import unittest
from types import SimpleNamespace
from unittest import mock

from lab import bench, fix_loop as f

ARGS = SimpleNamespace(fixes=3, model="m", max_tokens=100, base_url="")
TASK = dict(id="double", prompt="Return twice data.\n\nExample input: 2\nExample output: 4",
            cases=[dict(input=987654321, expected=1975308642)])
GOOD, BAD = "```python\ndef solve(data):\n    return data * 2\n```", "```python\ndef solve(data):\n    return data * 3\n```"
MINE = '[{"input": 5, "expected": 10}]'


def talker(*replies):
    seen, left = [], list(replies)

    def talk(messages, args):
        seen.append(json.dumps(messages))
        reply = left.pop(0)
        return reply if isinstance(reply, tuple) else (reply, "stop", 10)
    return talk, seen


def fake_sandbox(code, inputs, wrapper=None, **kw):
    ns = {}
    exec(code, ns)
    try:
        return "ok", ["ok", ns["solve"](inputs[0])]
    except Exception as error:
        return "ok", ["error", repr(error)]


class FixLoop(unittest.TestCase):
    def go(self, *replies):
        talk, seen = talker(*replies)
        with mock.patch.object(bench, "sandbox", fake_sandbox):
            return f.solve_task(TASK, ARGS, talk), seen

    def test_right_first_time_is_left_alone(self):
        out, _ = self.go(GOOD, MINE)
        self.assertEqual((out["steps"], out["calls"], out["checks"], out["last"]["text"]), (["checks agree"], 2, 2, GOOD))

    def test_wrong_is_fixed_and_hidden_cases_never_shown(self):
        out, seen = self.go(BAD, MINE, GOOD)
        self.assertEqual((out["first"]["text"], out["last"]["text"]), (BAD, GOOD))
        self.assertEqual(out["steps"], ["checks disagree", "checks agree"])
        self.assertIn("returned 15, but you expected 10", seen[-1])
        self.assertFalse(any("987654321" in s or "1975308642" in s for s in seen))
        self.assertEqual(out["tokens"], 30)

    def test_cut_off_gets_another_try_and_never_replaces_a_program(self):
        out, seen = self.go(("half", "length", 100), GOOD, MINE)
        self.assertEqual(out["steps"], ["no usable program", "checks agree"])
        self.assertIn("Think briefly", seen[1])
        out, _ = self.go(BAD, MINE, ("half", "length", 100), ("half", "length", 100), ("half", "length", 100))
        self.assertEqual((out["last"]["text"], out["calls"]), (BAD, 5))

    def test_stops_after_the_allowed_fixes(self):
        out, _ = self.go(BAD, MINE, BAD, BAD, BAD)
        self.assertEqual((out["calls"], out["steps"][-1]), (5, "last answer"))

    def test_checks_are_read_safely(self):
        self.assertEqual(f.read_checks("```json\n" + MINE + "\n```"), [dict(input=5, expected=10)])
        for bad in ("", None, "no", "[1, 2]", '[{"input": 1}]'):
            self.assertEqual(f.read_checks(bad), [])
        self.assertEqual(len(f.read_checks(json.dumps([dict(input=1, expected=1)] * 30))), f.CHECKS)

    def test_every_harder_task_shows_its_example(self):
        for task in bench.public_tasks(bench.CURRENT.parent / "hard-v1"):
            self.assertEqual(len(f.shown_example(task["prompt"])), 1, task["id"])

    def test_only_docker_itself_is_retried(self):
        calls = []

        def flaky(result):
            calls.append(result)
            if len(calls) < 3:
                raise RuntimeError("Docker failed")
            return result
        self.assertEqual((f.steady(flaky, pause=0)("wrong"), len(calls)), ("wrong", 3))
        with self.assertRaises(RuntimeError):
            f.steady(mock.Mock(side_effect=RuntimeError), tries=2, pause=0)()

    def test_summary(self):
        row = dict(first_tokens=1, tokens=3, calls=2)
        out = f.summarize([dict(row, task="a", first_outcome="wrong", last_outcome="pass"), dict(row, task="b", first_outcome="pass", last_outcome="wrong"),
                           dict(row, task="c", first_outcome="pass", last_outcome="pass")])
        self.assertEqual((out["fixed"], out["broken"], out["first_answer_passed"], out["after_fixing_passed"]), (["a"], ["b"], 2, 2))


if __name__ == "__main__":
    unittest.main()
