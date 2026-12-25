"""REUSE.md pins are provenance claims: every commit link must be a full SHA."""

import re
import unittest
from pathlib import Path

REUSE = Path(__file__).resolve().parents[2] / "REUSE.md"


class ReusePins(unittest.TestCase):
    def test_commit_links_use_a_full_pinned_sha(self):
        text = REUSE.read_text(encoding="utf-8")
        # Commits named in the section headings are the pins; links must match.
        pins = set(re.findall(r"^## .*@ `([0-9a-f]{40})`", text, re.M))
        refs = re.findall(r"github\.com/[^)\s]+?/(?:blob|tree)/([^/)\s]+)", text)
        self.assertTrue(pins)
        self.assertTrue(refs)
        self.assertEqual([r for r in refs if r not in pins], [])


if __name__ == "__main__":
    unittest.main()
