import unittest
from lab import catalog, hf_card


class HuggingFaceCard(unittest.TestCase):
    def test_every_published_run_is_listed(self):
        core, opened = catalog.reports(catalog.ROOT / "reports")
        text = hf_card.card(core, opened)
        self.assertTrue(text.startswith("---\nlicense: apache-2.0\n"))
        for run in core + opened:
            self.assertIn(f"/reports/{run['author'][1:].lower()}/{run['id']})", text)
        for link in (hf_card.SITE, hf_card.REPO):
            self.assertIn(link, text)

    def test_no_pair_means_no_gap_claim(self):
        self.assertIn("No matched", hf_card.gap([], 18))

    def test_model_text_cannot_break_the_table(self):
        self.assertEqual(hf_card.cell("a|b\n<c"), "a\\|b &lt;c")

    def test_pages_link_here(self):
        for name in ("README.md", "docs/index.html", "docs/results.html"):
            self.assertIn(hf_card.PAGE, (catalog.ROOT / name).read_text())


if __name__ == "__main__":
    unittest.main()
