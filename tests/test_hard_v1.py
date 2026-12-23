import unittest
from lab import bench

SUITE = bench.CURRENT.with_name("hard-v1")


class HardV1(unittest.TestCase):
    def setUp(self):
        self.tasks = bench.public_tasks(SUITE)

    def test_shape(self):
        self.assertEqual(len(self.tasks), 12)
        self.assertTrue(all(len(t["cases"]) >= 16 for t in self.tasks))

    def test_no_overlap_with_core(self):
        core = bench.public_tasks(bench.CURRENT)
        for key in ("id", "family", "prompt"):
            self.assertFalse({t[key] for t in self.tasks} & {t[key] for t in core})

    def test_example_is_not_a_graded_case(self):
        for t in self.tasks:
            shown = t["prompt"].split("Example input: ")[1].split("\nExample output: ")[0]
            self.assertNotIn(bench.canonical(bench.json.loads(shown)), {bench.canonical(c["input"]) for c in t["cases"]})

    def test_frozen(self):
        """Published suites never change. Make hard-v2 instead of editing this digest."""
        digest = bench.make_protocol(self.tasks, SUITE.name)["digest"]
        self.assertEqual(digest, "f9c449fa8572482b4c8b2766c4bb059d579d1e8026bfcb2a5c6e4392a640b2dd")


if __name__ == "__main__":
    unittest.main()
