import json
import unittest
from lab import bench, catalog
from lab.pair_claude_code import read


def said(text, model=bench.OPUS):
    return json.dumps({"type": "assistant", "message": {"model": model, "content": [{"type": "text", "text": text}]}})


def done(model=bench.OPUS, error=False):
    return json.dumps({"type": "result", "is_error": error, "result": "x", "stop_reason": "end_turn",
                       "usage": {"input_tokens": 2, "cache_creation_input_tokens": 600, "output_tokens": 9},
                       "modelUsage": {model: {}}})


class ClaudeCodeReplies(unittest.TestCase):
    def test_complete_reply(self):
        code, stats = read([said("a = 1"), done()])
        self.assertEqual((code, stats["finish"], stats["input_tokens"]), ("a = 1", "end_turn", 602))

    def test_output_limit_counts_only_the_first_reply(self):
        limit = json.dumps({"type": "user", "message": "Output token limit hit. Resume directly"})
        code, stats = read([said("def sol"), limit, said("ve(x)"), done()])
        self.assertEqual((code, stats["finish"]), ("def sol", "max_tokens"))

    def test_other_models_errors_and_missing_replies_give_no_score(self):
        for lines in ([said("a", "other"), done()], [said("a"), done("other")], [said("a"), done(error=True)],
                      [said("a")], [said("a"), json.dumps({"type": "user", "message": "hello"})]):
            with self.assertRaises(RuntimeError):
                read(lines)

    def test_published_pairs_say_how_opus_ran(self):
        runs = {r["id"]: r for r in catalog.reports(catalog.ROOT / "reports")["core-v2"]}
        pair = runs["20261222-core-v2-opus-01"]
        self.assertEqual((pair["passed"], pair["opus"]), (15, 18))
        self.assertIn("Claude Code", pair["opus_via"])


if __name__ == "__main__":
    unittest.main()
