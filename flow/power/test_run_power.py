import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("run_power", Path(__file__).with_name("run_power.py"))
run_power = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_power)

P = "gf180mcu_fd_sc_mcu9t5v0__"


def inst(master, name, **pins):
    body = ",\n    ".join(f".{p}({n})" for p, n in pins.items())
    return f"  {P}{master} {name} ({body});\n"


class ClassifyTest(unittest.TestCase):
    def test_groups_and_history_share_of_the_clock_tree(self):
        text = "".join([
            inst("clkbuf_1", "cb0", I="clk", Z="c0"),
            inst("clkbuf_1", "cb_hist", I="c0", Z="c1"),
            inst("clkbuf_1", "cb_other", I="c0", Z="c2"),
            inst("dffq_1", "h0", CLK="c1", D="d0", Q="\\sr[0] [3] "),
            inst("dffq_1", "o0", CLK="c2", D="d1", Q="\\acc[0] "),
            # hold mux of h0: feeds only a history D pin
            inst("aoi22_1", "m0", A1="\\sr[0] [3] ", A2="s", B1="x", B2="y", ZN="n0"),
            inst("clkinv_1", "m1", I="n0", ZN="d0"),
            # reads a history flop on the way to another flop
            inst("nand2_1", "r0", A1="\\sr[0] [3] ", A2="x", ZN="d1"),
            inst("fill_1", "fill0"),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "n.v"
            path.write_text(text)
            group, share = run_power.classify(run_power.parse_netlist(path))
        self.assertEqual(group, {
            "cb0": "clock_tree", "cb_hist": "clock_tree", "cb_other": "clock_tree",
            "h0": "history_ff", "o0": "other_ff", "m0": "history_d_logic", "m1": "history_d_logic",
            "r0": "other_comb", "fill0": "physical"})
        self.assertEqual(share, {"cb0": 0.5, "cb_hist": 1.0, "cb_other": 0.0})


if __name__ == "__main__":
    unittest.main()
