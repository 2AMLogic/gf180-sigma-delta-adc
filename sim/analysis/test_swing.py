import gzip
import json
import re
import unittest
from pathlib import Path

import swing_eval

RANGE = {n: 1.4 for n in swing_eval.NODES}


def waveform(x1p_peak, x2p_peak=1.75):
    names = ["time"] + [f"v({n})" for n in swing_eval.NODES]
    # the first sample sits in reset, far outside every limit
    points = [[0.0, 3.0, 0.3, 3.0, 0.3],
              [1.0, 1.65, 1.65, 1.65, 1.65],
              [2.0, x1p_peak, 3.3 - x1p_peak, x2p_peak, 3.3 - x2p_peak]]
    return {"variables": [{"name": n} for n in names], "points": points}


class SwingTest(unittest.TestCase):
    def test_first_endpoint_summary_matches_its_shard_reports(self):
        sim = Path(__file__).resolve().parents[1]
        section = (sim / "README.md").read_text().split("**First captures through their endpoint", 1)[1]
        sources, table = section.split("| Batch job |", 1)
        cells = [cell.strip() for cell in table.splitlines()[2].strip("|").split("|")]
        node_swings = []
        currents_ua = []
        points = set()
        for record in re.findall(r"\((modulator/records/[^)]+-swing_tone\.md)\)", sources):
            with gzip.open((sim / record).with_suffix(".report.json.gz"), "rt") as stream:
                corners = json.load(stream)["corners"]
            for corner in corners:
                self.assertNotIn(corner["corner_id"], points)
                points.add(corner["corner_id"])
                values = {m["name"]: m["value"] for m in corner["measurements"]}
                for node in ("x1p", "x1n"):
                    lo, hi = values[f"{node}_min"], values[f"{node}_max"]
                    node_swings.append(2 * max(abs(lo - swing_eval.VCM_V), abs(hi - swing_eval.VCM_V)))
                currents_ua.append(-1e6 * values["idd_avg"])

        self.assertEqual(cells[1], str(len(points)))
        self.assertEqual(cells[2], f"{min(node_swings):.3f}–{max(node_swings):.3f}")
        self.assertEqual(cells[-1], f"{min(currents_ua):.1f}–{max(currents_ua):.1f}")

    def test_endpoint_measures_elapsed_time_through_the_last_requested_clock(self):
        path = Path(__file__).resolve().parents[1] / "modulator/testbench/swing_tone.request.json"
        request = json.loads(path.read_text())
        end_ns = 9785.625 + 2**14 * 244.140625
        self.assertEqual(float(request["analysis"]["args"].split()[1].removesuffix("n")), end_ns)
        measure = next(m for m in request["measurements"] if m["name"] == "capture_end_s")
        self.assertEqual(measure["spice"], ".meas tran capture_end_s MAX time")
        self.assertEqual(measure["unit"], "s")
        self.assertAlmostEqual(measure["limits"]["min"], end_ns * 1e-9, delta=1e-15)

    def test_within_limits_ignores_samples_before_reset_release(self):
        m = swing_eval.evaluate(waveform(2.05), 3.3, RANGE, start_s=1.0)
        self.assertEqual(m["failed"], [])
        self.assertAlmostEqual(m["x1p_range_frac"], 0.8 / 1.4)
        self.assertAlmostEqual(m["x1_vdd_frac"], 1.6 / 3.3)

    def test_excess_swing_fails_node_and_supply_limits(self):
        m = swing_eval.evaluate(waveform(2.90), 3.3, RANGE, start_s=1.0)
        self.assertEqual(m["failed"], ["x1_vdd_frac", "x1n_range_frac", "x1p_range_frac"])

    def test_missing_linear_range_is_an_error(self):
        with self.assertRaises(ValueError):
            swing_eval.evaluate(waveform(2.0), 3.3, {"x1p": 1.4}, start_s=1.0)

    def test_no_samples_after_the_release_is_an_error(self):
        with self.assertRaises(ValueError):
            swing_eval.evaluate(waveform(2.0), 3.3, RANGE, start_s=3.0)

    def test_extrema_taken_by_meas_grade_the_same_as_the_waveform(self):
        m = swing_eval.evaluate(waveform(2.05, 1.75), 3.3, RANGE, start_s=1.0)
        w = waveform(2.05, 1.75)
        names = [v["name"] for v in w["variables"]]
        cols = list(zip(*w["points"]))
        ext = {n: (min(cols[names.index(f"v({n})")][1:]), max(cols[names.index(f"v({n})")][1:]))
               for n in swing_eval.NODES}
        for k in swing_eval.INTEGRATORS:
            d = [p - q for p, q in zip(cols[names.index(f"v({k}p)")][1:], cols[names.index(f"v({k}n)")][1:])]
            ext[k] = (min(d), max(d))
        self.assertEqual(swing_eval.from_extrema(ext, 3.3, RANGE), m)

    def test_from_extrema_rejects_a_missing_extremum(self):
        ext = {n: (1.0, 2.2) for n in swing_eval.NODES + swing_eval.INTEGRATORS}
        del ext["x2"]
        with self.assertRaises(ValueError):
            swing_eval.from_extrema(ext, 3.3, RANGE)


if __name__ == "__main__":
    unittest.main()
