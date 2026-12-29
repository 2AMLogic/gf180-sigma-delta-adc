import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import reduced_deck_bound as bound
import swing_eval

README = Path(__file__).resolve().parents[1] / "README.md"


class Classify(unittest.TestCase):
    def test_interval_edges(self):
        # 0.77 / 1.1 is at the limit, not over it
        self.assertEqual(bound.classify(0.78, 0.1), "miss")
        self.assertEqual(bound.classify(0.76, 0.1), "open")
        self.assertEqual(bound.classify(0.64, 0.1), "open")
        self.assertEqual(bound.classify(0.62, 0.1), "pass")

    def test_difference_without_an_interval_is_refused(self):
        for difference in (-0.1, 1.0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                bound.classify(0.5, difference)

    def test_a_figure_on_the_limit_is_compared_exactly(self):
        self.assertEqual(bound.classify(0.805, 0.15), "open")  # 0.805 / 1.15 is 0.70
        self.assertEqual(bound.classify("0.665", 0.05), "pass")  # 0.665 / 0.95 is 0.70

    def test_each_node_takes_its_own_difference_and_any_miss(self):
        difference = {"x1": 0.05, "x1p": 0.06623, "x1n": 0.1124, "x2": 0.05, "x2p": 0.05, "x2n": 0.05}
        # x1p is a miss on its own difference, and would be open on x1n's
        row = {"x1_vdd_frac": "0.5", "x1p_range_frac": "0.7579", "x1n_range_frac": "0.5",
               "x2_vdd_frac": "0.5", "x2p_range_frac": "0.69", "x2n_range_frac": "0.1"}
        verdicts = bound.point_verdicts(row, difference)
        self.assertEqual(verdicts, {"x1_vdd": "pass", "x1 node": "miss", "x2_vdd": "pass", "x2 node": "open"})
        self.assertEqual(bound.overall(verdicts.values()), "miss")
        self.assertEqual(bound.overall(["pass", "open"]), "open")
        self.assertEqual(bound.overall(["pass"]), "pass")


class Records(unittest.TestCase):
    def test_limit_is_the_swing_limit(self):
        self.assertEqual(bound.LIMIT, swing_eval.LIMIT)

    def test_equivalence_records_ran_at_the_fine_step(self):
        for name in bound.EQUIVALENCE:
            self.assertEqual(set(bound.rows(bound.RECORDS / f"{name}.md")),
                             {"typical/27C/3.30V", "ss/125C/2.97V", "ff/-40C/3.63V"}, name)
            # the step is the request's: hold the request to the digest the record states
            request = bound.RECORDS.parent / "testbench" / f"{name.split('-')[-1]}.request.json"
            raw = request.read_bytes()
            self.assertIn(hashlib.sha256(raw).hexdigest(), (bound.RECORDS / f"{name}.md").read_text(), name)
            self.assertEqual(json.loads(raw)["analysis"]["args"].split()[-1], "0.25n", name)

    def test_every_drive_is_read_over_its_coverage(self):
        for drive in bound.DRIVES:
            points = bound.latest(drive)
            full = drive in ("swing_tone", "swing_peak_pos", "swing_peak_neg")
            self.assertEqual(len(points), 135 if full else 3, drive)
            # the archived near-peak starts share the exact peaks' deck names
            if drive.startswith("swing_peak"):
                self.assertFalse([r for r, _ in points.values() if "e7a9ad5" in r], drive)

    def test_an_invalidating_record_voids_the_captures_it_supersedes(self):
        names = ("124911-f556fcc", "134136-c85b1f8", "145017-60b148e", "145025-60b148e",
                 "151449-a9a799a", "151450-a9a799a")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in names[:4]:
                stem = f"20261226-{name}-swing_tone.md"
                shutil.copy(bound.RECORDS / stem, folder / stem)
            self.assertEqual(len(bound.latest("swing_tone", folder)), 16)
            for name in names[4:]:  # no endpoint measurement: INCOMPLETE, the rest MISSING
                stem = f"20261226-{name}-swing_tone.md"
                shutil.copy(bound.RECORDS / stem, folder / stem)
            self.assertEqual(bound.latest("swing_tone", folder), {})

    def test_readme_table_is_the_computed_one(self):
        self.assertIn("\n" + bound.table() + "\n", README.read_text())


if __name__ == "__main__":
    unittest.main()
