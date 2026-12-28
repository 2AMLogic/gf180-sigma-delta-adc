import hashlib
import json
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

    def test_point_verdict_takes_the_larger_node_and_any_miss(self):
        row = {"x1_vdd_frac": "0.5", "x1p_range_frac": "0.5", "x1n_range_frac": "0.9",
               "x2_vdd_frac": "0.5", "x2p_range_frac": "0.69", "x2n_range_frac": "0.1"}
        verdicts = bound.point_verdicts(row, dict.fromkeys(bound.METRICS, 0.05))
        self.assertEqual(verdicts, {"x1_vdd": "pass", "x1 node": "miss", "x2_vdd": "pass", "x2 node": "open"})
        self.assertEqual(bound.overall(verdicts), "miss")
        self.assertEqual(bound.overall({"a": "pass", "b": "open"}), "open")
        self.assertEqual(bound.overall({"a": "pass"}), "pass")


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

    def test_readme_table_is_the_computed_one(self):
        self.assertIn("\n" + bound.table() + "\n", README.read_text())


if __name__ == "__main__":
    unittest.main()
