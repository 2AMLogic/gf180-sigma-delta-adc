import concurrent.futures
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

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


class EvidenceTest(unittest.TestCase):
    def test_checkpoint_has_one_writer_and_preserves_old_json_on_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "power.json"

            def claim(writer):
                try:
                    run_power.checkpoint(out, {"writer": writer}, first=True)
                    return writer
                except SystemExit:
                    return None

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                winners = [i for i in pool.map(claim, [1, 2]) if i is not None]
            self.assertEqual(winners, [json.loads(out.read_text())["writer"]])
            with patch.object(os, "replace", side_effect=InterruptedError), self.assertRaises(InterruptedError):
                run_power.checkpoint(out, {"new": True})
            self.assertEqual(json.loads(out.read_text()), {"writer": winners[0]})
            run_power.checkpoint(out, {"new": True})
            self.assertEqual(json.loads(out.read_text()), {"new": True})

    def test_simultaneous_wiring_models_read_their_own_tcl(self):
        together = threading.Barrier(2, timeout=5)

        def read_after_both_writes(cmd, cwd, log):
            together.wait()
            return (cwd / cmd[-1]).read_text()

        def invoke(model):
            scratch = run_power.run_directory()
            return run_power.openroad(run_power.WIRES[model], "power_tone_tt", scratch)

        with tempfile.TemporaryDirectory() as tmp, patch.object(run_power, "FLOW", Path(tmp)), \
                patch.object(run_power, "run", side_effect=read_after_both_writes), \
                concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(invoke, run_power.WIRES)), list(run_power.WIRES.values()))

    def test_partial_or_empty_design_net_coverage(self):
        for annotated, total, partial in [(2, 3, 0), (0, 0, 0), (3, 3, 1)]:
            output = f"@@DESIGN_NETS {annotated} {total}\nFound {partial} partially unannotated drivers."
            with self.subTest(output=output), self.assertRaisesRegex(SystemExit, "incomplete SPEF"):
                run_power.check_parasitics(output)

    def test_observed_delay_uses_the_typical_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test.v").write_text("""`timescale 1ns/1ps
module buff(input A, output Z);
  buf (Z, A);
  specify (A => Z) = 1; endspecify
endmodule
module tb;
  reg a=0;
  wire z;
  buff dut(a,z);
  initial begin
    $sdf_annotate("test.sdf", dut);
    #10 a=1;
    @(posedge z) $display("OBSERVED_NS %0.3f", $realtime - 10);
  end
endmodule
""")
            sdf = root / "test.sdf"
            sdf.write_text('''(DELAYFILE (SDFVERSION "3.0") (TIMESCALE 1ns)
(CELL (CELLTYPE "buff") (INSTANCE)
(DELAY (ABSOLUTE (IOPATH A Z (0.4:0.772:1.5) (0.5:0.824:1.6))))))''')
            subprocess.run(["iverilog", "-g2012", *run_power.SDF_CELL_FLAGS, "-o", "sim", "test.v"],
                           cwd=root, check=True)
            log = subprocess.check_output(["vvp", "sim", "-sdf-info"], cwd=root, text=True)
            run_power.check_sdf(sdf, log)
            self.assertIn("OBSERVED_NS 0.772", log)
            sdf.write_text(sdf.read_text().replace(":0.772:", "::"))
            with self.assertRaisesRegex(SystemExit, "empty typical"):
                run_power.check_sdf(sdf, log)

    def test_gating_preserves_data_energy_and_leakage(self):
        ff = {"internal": 8, "switching": 3, "leakage": 1, "total": 12}
        row = {"groups_mW": {"history_ff": ff, "history_d_logic": {"total": 2}},
               "clock_tree_history_share_mW": 9, "clock_tree_history_dynamic_mW": 3}
        estimate = run_power.gating_estimate(row, {"history_ff": 54 * 12}, idle_internal=5)
        self.assertEqual(estimate, {"saving_low": 8 * 31/32 - 1, "saving_high": 8 * 31/32 + 1})

    def test_bad_sdf_is_rejected_even_when_vvp_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "design.sdf"
            path.write_text("(IOPATH CLK Q (1:2:3))")
            log = "SDF INFO: Loading design.sdf from tb.v:2\n"
            for error in ["Unable to open SDF file. Skipping this annotation.",
                          "SDF ERROR: design.sdf:7: Invalid DELAYFILE format",
                          "SDF ERROR: design.sdf:2: Unable to match ModPath CLK -> Q in dut"]:
                with self.subTest(error=error), self.assertRaises(SystemExit):
                    run_power.check_sdf(path, log + error)

    def test_missing_and_partial_activity(self):
        for counts in ["unannotated 7", "vcd 6\nunannotated 1", "vcd 7", "vcd 0\nunannotated 0"]:
            output = f"@@ANNOTATION\n{counts}\n@@TOTAL\n"
            with self.subTest(counts=counts), patch.object(run_power, "openroad", return_value=output), \
                    self.assertRaisesRegex(SystemExit, "VCD"):
                run_power.power(Path("pdk"), "tt", "placement-estimate", "tone", {}, {}, Path("scratch"))


PDK = Path(os.environ.get("PDK_ROOT", "/nonexistent")) / "gf180mcuD"
CORNER = run_power.CORNERS[0]


@unittest.skipUnless(shutil.which("openroad") and PDK.is_dir(), "requires OpenROAD and gf180mcuD")
class RoutedFlopTest(unittest.TestCase):
    """Exercise the writer, simulator and power Tcl together on one loaded DFF."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.scratch = Path("scratch")
        self.dir = self.root / self.scratch
        self.dir.mkdir()
        par = self.root / "build/par"
        par.mkdir(parents=True)
        self.swap = patch.object(run_power, "FLOW", self.root)
        self.swap.start()
        self.addCleanup(self.swap.stop)
        self.cell = P + "dffq_1"
        (par / "decimator.def").write_text(f"""VERSION 5.8 ;
DIVIDERCHAR "/" ;
BUSBITCHARS "[]" ;
DESIGN decimator ;
UNITS DISTANCE MICRONS 2000 ;
DIEAREA ( 0 0 ) ( 80000 80000 ) ;
COMPONENTS 1 ;
- ff {self.cell} + PLACED ( 5000 5000 ) N ;
END COMPONENTS
PINS 4 ;
- clk + NET clk + DIRECTION INPUT + USE CLOCK ;
- din + NET din + DIRECTION INPUT + USE SIGNAL ;
- rst + NET rst + DIRECTION INPUT + USE SIGNAL ;
- q + NET q + DIRECTION OUTPUT + USE SIGNAL ;
END PINS
NETS 4 ;
- clk ( PIN clk ) ( ff CLK ) ;
- din ( PIN din ) ( ff D ) ;
- rst ( PIN rst ) ;
- q ( ff Q ) ( PIN q ) ;
END NETS
END DESIGN
""")
        self.spef = par / "decimator_route.spef"
        header = """*SPEF "IEEE 1481-1998"
*DESIGN "decimator"
*DATE "2026-12-30"
*VENDOR "test"
*PROGRAM "test"
*VERSION "1"
*DESIGN_FLOW "NAME_SCOPE LOCAL"
*DIVIDER /
*DELIMITER :
*BUS_DELIMITER [ ]
*T_UNIT 1 NS
*C_UNIT 1 PF
*R_UNIT 1 OHM
*L_UNIT 1 UH
"""
        blocks = []
        for net, pin, port_dir, pin_dir in [("clk", "CLK", "I", "I"), ("din", "D", "I", "I"),
                                            ("q", "Q", "O", "O")]:
            blocks.append(f"""*D_NET {net} 0.010
*CONN
*P {net} {port_dir}
*I ff:{pin} {pin_dir}
*CAP
1 {net} 0.005
2 ff:{pin} 0.005
*RES
1 {net} ff:{pin} 1
*END
""")
        self.spef.write_text(header + "".join(blocks))
        (par / "decimator.v").write_text(f"""
module decimator(input clk, din, rst, output q);
  {self.cell} ff (.CLK(clk), .D(din), .Q(q));
endmodule
""")
        (self.root / "power").mkdir()
        (self.root / "power/tb_power.v").write_text("""`timescale 1ns/1ps
module tb_power;
reg clk=0, din=1, rst=0;
wire q;
decimator u_dut(clk,din,rst,q);
reg [2047:0] sdf;
initial begin
    if ($value$plusargs("sdf=%s", sdf)) $sdf_annotate(sdf, u_dut);
    $dumpfile("flop.vcd");
    $dumpvars(0, u_dut);
    #10 clk=1;
    @(posedge q) $display("OBSERVED_NS %0.3f", $realtime - 10);
    #10 clk=0; din=0;
    #10 clk=1;
    #10 $finish;
end
initial #200 $fatal;
endmodule
""")

    def simulate(self, sdf):
        cellv = PDK / "libs.ref" / run_power.LIB / "verilog"
        vvp = run_power.compile_sim("sdf", cellv, self.scratch)
        result = subprocess.run(["vvp", vvp.name, "-sdf-info", f"+sdf={sdf}"], cwd=self.dir,
                                check=True, capture_output=True, text=True)
        return result.stdout + result.stderr

    def test_measured_q_delay_and_power_coverage(self):
        sdf = self.dir / "flop.sdf"
        run_power.openroad(run_power.tcl_head(PDK, CORNER, "extracted") +
                           run_power.write_sdf(self.scratch / sdf.name), "sdf", self.scratch)
        triplet = re.search(r"\(IOPATH\s+CLK\s+Q\s+\(([^)]+)\)", sdf.read_text(), re.I)
        self.assertIsNotNone(triplet)
        typ = float(triplet[1].split(":")[1])
        self.assertNotEqual(round(typ, 3), 1.0)
        log = self.simulate(sdf.name)
        run_power.check_sdf(sdf, log)
        self.assertAlmostEqual(float(re.search(r"OBSERVED_NS (\S+)", log)[1]), typ, delta=0.001)
        args = (PDK, CORNER, "extracted", "flop", {"ff": "other_ff"}, {}, self.scratch)
        row = run_power.power(*args)
        self.assertGreater(row["total_mW"]["total"], 0)
        self.assertEqual(row["parasitic_annotation"]["design_nets"], 3)
        vcd = self.dir / "flop.vcd"
        good_vcd = vcd.read_text()
        vcd.write_text(good_vcd.replace("u_dut", "wrong_scope"))
        with self.assertRaisesRegex(SystemExit, "VCD"):
            run_power.power(*args)
        vcd.write_text(good_vcd)
        good_spef = self.spef.read_text()
        self.spef.write_text(good_spef[:good_spef.index("*D_NET q")])
        with self.assertRaisesRegex(SystemExit, "SPEF"):
            run_power.power(*args)
        self.spef.write_text(good_spef[:good_spef.index("*D_NET")] + "*D_NET foreign 0.01\n*END\n")
        with self.assertRaisesRegex(SystemExit, "SPEF"):
            run_power.power(*args)
        skipped = self.simulate("missing.sdf")
        self.assertIn("OBSERVED_NS 1.000", skipped)
        with self.assertRaisesRegex(SystemExit, "Skipping"):
            run_power.check_sdf(self.dir / "missing.sdf", skipped)


if __name__ == "__main__":
    unittest.main()
