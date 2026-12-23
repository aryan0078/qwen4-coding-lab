import unittest
from lab import catalog, hf_card


class HuggingFaceCard(unittest.TestCase):
    def test_every_published_run_is_listed(self):
        found = catalog.reports(catalog.ROOT / "reports")
        text = hf_card.card(found)
        self.assertTrue(text.startswith("---\nlicense: apache-2.0\n"))
        for run in sum(found.values(), []):
            self.assertIn(f"/reports/{run['author'][1:].lower()}/{run['id']})", text)
        for link in (hf_card.SITE, hf_card.REPO):
            self.assertIn(link, text)

    def test_harder_tasks_count_every_run(self):
        runs = catalog.reports(catalog.ROOT / "reports")["hard-v1"]
        self.assertEqual(sorted(r["passed"] for r in runs), [0, 2, 2, 3, 3])
        text = hf_card.harder(runs, 12)
        self.assertIn("Not at Opus level", text)
        self.assertIn("**10 of 60**", text)
        self.assertIn("**12 of 12**", text)
        self.assertEqual(hf_card.harder([], 12), "")

    def test_no_pair_means_no_gap_claim(self):
        self.assertIn("No matched", hf_card.gap([], 18))

    def test_model_text_cannot_break_the_table(self):
        self.assertEqual(hf_card.cell("a|b\n<c"), "a\\|b &lt;c")

    def test_pages_link_here(self):
        for name in ("README.md", "docs/index.html", "docs/results.html"):
            self.assertIn(hf_card.PAGE, (catalog.ROOT / name).read_text())


if __name__ == "__main__":
    unittest.main()
