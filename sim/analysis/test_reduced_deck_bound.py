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
        self.assertIn("\n" + bound.reference_table() + "\n", README.read_text())


class ReferenceWindow(unittest.TestCase):
    TESTBENCH = README.parent / "modulator" / "testbench"

    def test_only_a_fraction_over_the_limit_settles_a_point(self):
        columns = [column for column, _ in bound.PAIRS]
        cells = {"over": ["0.71"] + ["0.1"] * 5, "within": ["0.70"] * 6, "none": ["n/a"] * 6}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            head = "| Point | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns)
            body = "\n".join(f"| {p} | " + " | ".join(c) + " |" for p, c in cells.items())
            (folder / "20260101-000000-abc-ref_swing_tone.md").write_text(f"## Every point\n\n{head}\n{body}\n")
            self.assertEqual(set(bound.reference_misses("swing_tone", folder)), {"over"})
            # a shorter window of the drive (``_<clocks>``) settles a miss the same way
            short = folder / "20260101-000000-abc-ref_swing_dc_p08_512.md"
            short.write_text(f"## Every point\n\n{head}\n{body}\n")
            self.assertEqual(set(bound.reference_misses("swing_dc_p08", folder)), {"over"})
            self.assertEqual(bound.latest("swing_tone", folder), {})  # not a capture of the drive

    def test_decks_are_the_fast_decks_on_the_reference(self):
        def body(name):
            text = (self.TESTBENCH / name).read_text()
            return [line for line in text.splitlines() if not line.startswith("*")]

        for drive, source in (("swing_tone", "swing_decision"), ("swing_dc_p08", "swing_dc_p08"),
                              ("swing_dc_n08", "swing_dc_n08")):
            want = [line.replace("vdd 0 sd_mod_fast", "vdd 0 sd_mod") for line in body(f"{source}.spice")
                    if line != '.include "sd_mod_ideal_clk.spice"']
            self.assertEqual(body(f"ref_{drive}.spice"), want, drive)

    def test_requests_cover_the_open_points_from_reset(self):
        difference = bound.bounds()
        for drive in ("swing_tone", "swing_dc_p08", "swing_dc_n08"):
            request = json.loads((self.TESTBENCH / f"ref_{drive}.request.json").read_text())
            units = [f"{u['process']['name']}/{u['temperature_c']}C/{u['supply_v']['vdd']:.2f}V"
                     for u in request["corners"]["units"]]
            self.assertEqual(sorted(units), sorted(bound.open_points(drive, difference)), drive)
            self.assertEqual(request["analysis"]["args"], "1n 509785.6250n 0 0.25n", drive)

    def test_the_short_window_is_the_first_unit_over_512_clocks(self):
        full = json.loads((self.TESTBENCH / "ref_swing_dc_p08.request.json").read_text())
        short = json.loads((self.TESTBENCH / "ref_swing_dc_p08_512.request.json").read_text())
        self.assertEqual(short["netlist"], full["netlist"])
        self.assertEqual(short["corners"]["units"], full["corners"]["units"][:1])
        # reset release at 9785.625 ns, then 512 clocks of 244.140625 ns
        self.assertEqual(short["analysis"]["args"], "1n 134785.6250n 0 0.25n")
        want = [m["spice"].replace("509785.6250n", "134785.6250n") for m in full["measurements"]]
        self.assertEqual([m["spice"] for m in short["measurements"]], want)

    def test_the_single_point_run_is_the_second_unit_and_differs_in_corners_only(self):
        grading = json.loads((self.TESTBENCH / "ref_swing_dc_p08.request.json").read_text())
        run = json.loads((self.TESTBENCH / "ref_swing_dc_p08_ff.request.json").read_text())
        self.assertEqual(run["corners"]["units"], grading["corners"]["units"][1:])
        run.pop("corners")
        self.assertEqual(run, {k: v for k, v in grading.items() if k != "corners"})

    def test_the_shard_copies_hold_their_units_and_differ_in_corners_and_batch_only(self):
        grading = json.loads((self.TESTBENCH / "ref_swing_tone.request.json").read_text())
        for tag, units in (("ss4", slice(4, 8)), ("ssfs4", slice(8, 12))):
            run = json.loads((self.TESTBENCH / f"ref_swing_tone_{tag}.request.json").read_text())
            self.assertEqual(run["corners"]["units"], grading["corners"]["units"][units], tag)
            for key in ("corners", "batch"):
                run.pop(key)
            self.assertEqual(run, {k: v for k, v in grading.items() if k not in ("corners", "batch")}, tag)


if __name__ == "__main__":
    unittest.main()
