"""``sim/modulator/ideal_clk.py``: the committed fast deck follows ``sd_mod.spice``."""

import contextlib
import hashlib
import io
import re
import sys
import unittest
from pathlib import Path

MODULATOR = Path(__file__).resolve().parents[1] / "modulator"
sys.path.insert(0, str(MODULATOR))
import ideal_clk  # noqa: E402

SOURCE = ideal_clk.SOURCE.read_text()
PERIOD_NS = 244.140625


class SubcktSpanTest(unittest.TestCase):
    def test_a_top_level_block_is_found_whole_and_nested_names_are_not_definitions(self):
        text = ".subckt a x\n.subckt inner y\n.ends\n.ends\n.subckt b\n.ends\n"
        self.assertEqual(text[slice(*ideal_clk.subckt_span(text, "a"))],
                         ".subckt a x\n.subckt inner y\n.ends\n.ends")
        with self.assertRaises(ValueError):
            ideal_clk.subckt_span(text, "inner")

    def test_zero_or_two_definitions_are_errors(self):
        for text in (".subckt b\n.ends\n", ".subckt a\n.ends\n.subckt a\n.ends\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                ideal_clk.subckt_span(text, "a")


class FastDeckTest(unittest.TestCase):
    def test_top_level_is_renamed_and_only_its_clock_generator_is_swapped(self):
        top = ideal_clk.subckt(SOURCE, "sd_mod")
        fast = ideal_clk.fast_top(top)
        self.assertTrue(fast.startswith(f".subckt {ideal_clk.FAST} clk vinp vinn"))
        self.assertEqual(fast.splitlines()[-1], ".ends")
        changed = [(a, b) for a, b in zip(top.splitlines(), fast.splitlines()) if a != b]
        self.assertEqual([b for _, b in changed], [
            f".subckt {ideal_clk.FAST} clk vinp vinn refp refn vcm ibias1 ibias2 rst rstb q qb "
            "x1p x1n x2p x2n phi1 phi2 vdd vss",
            "XXCK clk phi1 phi1b phi1d phi1db phi2 phi2b phi2d phi2db vdd vss sd_clkgen_ideal"])
        self.assertEqual(len(fast.splitlines()), len(top.splitlines()))

    def test_ideal_generator_keeps_the_ports_and_the_nominal_edges(self):
        gen = ideal_clk.ideal_clkgen()
        head = re.search(r"^\.subckt (\S+) (.*)$", gen, re.M)
        self.assertEqual(head.groups(), (ideal_clk.IDEAL, ideal_clk.CLKGEN_PORTS))
        self.assertEqual(gen.count("PULSE("), len(ideal_clk.EDGES_NS))
        for phase, (rise, fall) in ideal_clk.EDGES_NS.items():
            unit = f"{phase}u".replace("phi", "p")
            self.assertIn(f"V{unit} {unit} 0 PULSE(0 1 {20 + rise:.2f}n 0.15n 0.15n "
                          f"{fall - rise:.2f}n {PERIOD_NS:.7f}n)", gen)
            self.assertIn(f"B{phase} {phase} 0 V=v(vdd)*v({unit})", gen)
            self.assertIn(f"B{phase}b {phase}b 0 V=v(vdd)*(1-v({unit}))", gen)
        # bottom plates lag their phase, each phase sits in its half period, no overlap
        for phase, delay in (("phi1", "phi1d"), ("phi2", "phi2d")):
            self.assertLess(ideal_clk.EDGES_NS[phase][0], ideal_clk.EDGES_NS[delay][0])
            self.assertGreater(ideal_clk.EDGES_NS[delay][1], ideal_clk.EDGES_NS[phase][1])  # bottom plate opens last
        self.assertLess(ideal_clk.EDGES_NS["phi1d"][1], ideal_clk.EDGES_NS["phi2"][0])
        self.assertLess(ideal_clk.EDGES_NS["phi2d"][1] - PERIOD_NS, ideal_clk.EDGES_NS["phi1"][0])

    def test_committed_deck_is_what_the_script_writes(self):
        deck = ideal_clk.fast_deck(SOURCE)
        self.assertIn(f"sd_mod.spice sha256 {hashlib.sha256(SOURCE.encode()).hexdigest()}", deck)
        self.assertNotIn(".subckt sd_clkgen ", deck)
        self.assertNotIn(".subckt sd_comparator", deck)  # the other cells come from sd_mod.spice
        self.assertIn(f".subckt {ideal_clk.FAST} ", deck)
        self.assertIn(ideal_clk.ideal_clkgen(), deck)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ideal_clk.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
