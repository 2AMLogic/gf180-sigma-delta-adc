"""``sim/modulator/swing_options.py``: the option copies of the netlist and decks."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

MODULATOR = Path(__file__).resolve().parents[1] / "modulator"
sys.path.insert(0, str(MODULATOR))
import settling_eval  # noqa: E402
import swing_options as so  # noqa: E402
from test_waveform import settling_waveform  # noqa: E402

SOURCE = (so.ROOT / "design" / "netlist" / "sd_mod.spice").read_text()
SETTLE = (so.OTA_BENCH / "ota_settle.spice").read_text()


def changed(before, after):
    """Lines of ``after`` that are not in ``before``."""
    old = set(before.splitlines())
    return [line for line in after.splitlines() if line not in old]


class NetlistTest(unittest.TestCase):
    def test_the_baseline_is_the_committed_netlist(self):
        self.assertEqual(so.modulator(SOURCE, so.params("base")), SOURCE)

    def test_every_option_applies_to_the_modulator_and_the_settle_bench(self):
        for name in so.OPTIONS:
            with self.subTest(name=name):
                so.modulator(SOURCE, so.params(name))
                so.settle_deck(SETTLE, so.params(name))

    def test_a_series_resistor_goes_in_each_of_the_four_transfer_paths(self):
        lines = changed(SOURCE, so.modulator(SOURCE, so.params("rsw10k")))
        self.assertEqual(sorted(l for l in lines if l.startswith("R")),
                         [f"R{x} t{x} vcm 10000" for x in ("D1N", "D1P", "S1N", "S1P")])
        self.assertEqual(len(lines), 8)

    def test_coefficient_scaling_keeps_the_loop_ratio_and_the_dac_gain(self):
        for name in so.OPTIONS:
            r = so.ratios(so.params(name))
            self.assertAlmostEqual(r["a1"] * r["c1"] / r["a2"], 3 / 8)
            self.assertEqual(r["a1"], r["b1"])
        lines = changed(SOURCE, so.modulator(SOURCE, so.params("cs05")))
        self.assertEqual(sum("c_width=15.61e-6" in l for l in lines), 4)
        self.assertEqual(sum(l.startswith("XCS2") and l.endswith(" m=12") for l in lines), 2)
        lines = changed(SOURCE, so.modulator(SOURCE, so.params("ci2")))
        self.assertEqual(sum(l.startswith("XCI1") and l.endswith(" m=32") for l in lines), 2)

    def test_second_stage_changes_stay_on_the_second_stage(self):
        lines = changed(SOURCE, so.modulator(SOURCE, {**so.BASE, "ci2nd": 1.5, "rsw2": 1e4}))
        self.assertEqual(sum(l.startswith("XCI2") and l.endswith(" m=96") for l in lines), 2)
        self.assertEqual(sorted(l.split()[0] for l in lines if l.startswith("R")),
                         ["RD2N", "RD2P", "RS2N", "RS2P"])

    def test_input_capacitance_is_added_at_both_summing_nodes(self):
        lines = changed(SOURCE, so.modulator(SOURCE, so.params("cin4p")))
        self.assertEqual([l.split()[1:3] for l in lines], [["s1p", "vss"], ["s1n", "vss"]])


class DeckTest(unittest.TestCase):
    def test_the_five_points_and_their_linear_ranges(self):
        self.assertEqual([so.point_id(p) for p in so.POINTS],
                         ["typical/27C/3.30V", "ss/125C/2.97V", "ff/-40C/3.63V",
                          "fs_mimss/125C/2.97V", "ff/125C/2.97V"])
        ranges = so.linear_ranges()
        self.assertEqual(so.range_for(so.POINTS[1], ranges), 0.7158)

    def test_generated_decks_select_the_point_and_leave_the_design_alone(self):
        before = (so.ROOT / "design" / "netlist" / "sd_mod.spice").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            units = so.generate(Path(tmp), 16, ["rsw10k"], ["swing_tone"])
            self.assertEqual(len(units), 10)
            deck = (Path(tmp) / f"{so.tag('rsw10k', 'swing_tone', so.POINTS[3])}.spice").read_text()
            self.assertIn("Vdd vdd 0 2.97\n", deck)
            self.assertIn('" mimcap_ss\n.temp 125\n', deck)
            self.assertIn('.include "fast-rsw10k.spice"', deck)
            end = re.search(r"^\.tran 1n (\S+)n 0 5n$", deck, re.M)
            self.assertAlmostEqual(float(end[1]), so.window_end_ns(16), 3)
        self.assertEqual((so.ROOT / "design" / "netlist" / "sd_mod.spice").read_bytes(), before)

    def test_a_short_or_missing_capture_is_no_figure(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertIsNone(so.swing_point(folder, so.POINTS[0], 16, so.linear_ranges()))
            (folder / "stdout.bin").write_text("capture_end_s = 9.8e-06 at= 9.8e-06\n")
            self.assertIsNone(so.swing_point(folder, so.POINTS[0], 16, so.linear_ranges()))


class SettleTest(unittest.TestCase):
    def capture(self, folder, waveform):
        """Write ``waveform`` as the deck's ``settle.txt``: a time/value pair per node."""
        names = [v["name"] for v in waveform["variables"]]
        order = [names.index(n) if n in names else None
                 for n in ("v(clk)", "v(vdd)", "v(p1)", "v(p2)", "v(d)", "v(ocm)")]
        (folder / "settle.txt").write_text("".join(
            " ".join(f"{row[0]!r} {3.3 if i is None else row[i]!r}" for i in order) + "\n"
            for row in waveform["points"]))

    def test_an_option_reference_step_does_not_leak_into_later_reductions(self):
        waveform, point = settling_waveform(), so.POINTS[0]
        nominal = settling_eval.evaluate(waveform, point[3])
        flat = {**waveform, "points": [list(row) for row in waveform["points"]]}
        d = [v["name"] for v in flat["variables"]].index("v(d)")
        for row in flat["points"]:
            row[d] = 0.0
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.capture(folder, waveform)
            scaled = so.settle_point(folder, point, so.params("ci2"))
            self.assertAlmostEqual(scaled["step_ratio"], 2 * nominal["step_ratio"], places=12)
            self.assertEqual(settling_eval.evaluate(waveform, point[3]), nominal)
            self.capture(folder, flat)
            self.assertIn("error", so.settle_point(folder, point, so.params("ci2")))
            self.assertEqual(settling_eval.evaluate(waveform, point[3]), nominal)
        self.assertEqual(settling_eval.IDEAL_STEP_V, -0.225)


class VerdictTest(unittest.TestCase):
    def rows(self, fraction, clocks):
        figures = {**dict.fromkeys(so.COLUMNS, fraction), "idd_ma": 0.6, "clocks": clocks}
        points = {so.point_id(p): figures for p in so.POINTS}
        return so.summarize({d: points for d in so.DRIVES})

    def test_a_short_window_rejects_but_never_passes(self):
        self.assertTrue(so.verdict(self.rows(0.71, 384)).startswith("rejected"))
        self.assertTrue(so.verdict(self.rows(0.5, 384)).startswith("not rejected"))
        self.assertTrue(so.verdict(self.rows(0.5, 2 ** 14)).startswith("within"))


class BaselineTest(unittest.TestCase):
    def test_the_committed_records_reject_the_unchanged_circuit(self):
        rows = so.summarize(so.committed_baseline())
        self.assertEqual(rows["fs_mimss/125C/2.97V"]["x1n_range_frac"], (1.891, "peak_neg", 2 ** 14))
        self.assertEqual(rows["ff/125C/2.97V"]["x2n_range_frac"][:2], (0.7718, "tone"))
        self.assertTrue(so.verdict(rows).startswith("rejected"))


class NoiseTest(unittest.TestCase):
    def test_the_baseline_matches_the_budget_module(self):
        self.assertAlmostEqual(so.noise(so.params("base"))["non_quant_total_v2"],
                               so.noise_budget.total_v2(), 15)


if __name__ == "__main__":
    unittest.main()
