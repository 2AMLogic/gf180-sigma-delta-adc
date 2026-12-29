import itertools
import json
import re
import tempfile
import unittest
from pathlib import Path

import reduced_deck_bound as bound
import swing_grade as grade

SIM = Path(__file__).resolve().parents[1]
TESTBENCH = SIM / "modulator" / "testbench"
README = SIM / "README.md"
RELEASE_NS = 9785.625


def record(folder, stem, rows):
    """A minimal record: its "Every point" table holds ``rows`` of ``{point: cells}``."""
    head = "| Point | " + " | ".join(grade.COLUMNS) + " |\n|---|" + "---:|" * len(grade.COLUMNS)
    body = "\n".join(f"| {p} | " + " | ".join(cells) + " |" for p, cells in rows.items())
    (folder / f"{stem}.md").write_text(f"# record\n\n## Every point\n\n{head}\n{body}\n")


class Account(unittest.TestCase):
    def test_grid_is_the_request_grid(self):
        corners = json.loads((TESTBENCH / "swing_tone.request.json").read_text())["corners"]
        labels = {f"{p['name']}/{t:g}C/{v:.2f}V" for p, t, v in itertools.product(
            corners["process"], corners["temperature_c"], corners["supply_v"]["vdd"])}
        self.assertEqual(len(grade.GRID), 135)
        self.assertEqual(set(grade.GRID), labels)

    def test_every_point_takes_one_status(self):
        a, b, c, d = grade.GRID[:4]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            record(folder, "20260101-000000-abc-swing_tone", {
                a: ["0.71"] + ["0.1"] * 5,
                b: ["0.70"] * 6,  # on the limit is within it
                c: ["INCOMPLETE (no capture_end_s)"],
                d: ["MISSING"],
            })
            got = grade.account("swing_tone", folder)
        self.assertEqual(got["over"], [a])
        self.assertEqual(got["within"], [b])
        self.assertEqual(got["incomplete"], [c])
        self.assertEqual(got["missing"], list(grade.GRID[3:]))
        self.assertEqual(got["worst"]["x1_vdd_frac"], (0.71, a))

    def test_a_point_outside_the_grid_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            record(Path(tmp), "20260101-000000-abc-swing_tone", {"typical/0C/3.30V": ["MISSING"]})
            self.assertEqual(grade.account("swing_tone", Path(tmp))["over"], [])
            record(Path(tmp), "20260101-000001-abc-swing_tone", {"typical/0C/3.30V": ["0.1"] * 6})
            with self.assertRaises(ValueError):
                grade.account("swing_tone", Path(tmp))


class Committed(unittest.TestCase):
    def test_every_swing_request_measures_from_the_reset_release(self):
        requests = sorted(TESTBENCH.glob("swing_*.request.json"))
        self.assertTrue(requests)
        for request in requests:
            starts = re.findall(r"(?:MAX|MIN) v\(x[12][pn]?\) FROM=([0-9.]+)n", request.read_text())
            self.assertEqual(len(starts), 12, request.name)
            for start in starts:
                self.assertTrue(RELEASE_NS - 0.01 <= float(start) <= RELEASE_NS, request.name)

    def test_readme_tables_are_the_computed_ones(self):
        text = README.read_text()
        for table in (grade.coverage_table(), grade.worst_table()):
            self.assertIn("\n" + table + "\n", text)

    def test_drives_cover_every_swing_record_but_the_probe(self):
        drives = {re.sub(r"^\d{8}-\d{6}-[0-9a-f]+-", "", p.stem) for p in bound.RECORDS.glob("*-swing_*.md")}
        self.assertEqual(drives - {"swing_decision"}, set(bound.DRIVES))


if __name__ == "__main__":
    unittest.main()
