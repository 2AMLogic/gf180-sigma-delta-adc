"""``pcm_eval``'s capture reader and ``sim/modulator/pcm_capture.py``'s committed decks."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modulator"))
import pcm_capture  # noqa: E402
import pcm_eval  # noqa: E402
from test_pcm import sigma_delta  # noqa: E402

VDD = 3.3
START_S = pcm_capture.RESET_S
T = pcm_capture.PERIOD_S


def capture_text(bits, low=0.0, high=VDD, x2=None):
    """Rows the capture deck writes for ``bits``: sample s reads strobe s - 1.

    With ``x2``, the comparator's input before each strobe, the rows carry it
    too on the deck's ``linearize`` grid, ``pcm_capture.CAPTURE_STEPS`` per
    clock: the decisions sit on every clock edge and ``x2`` is read one grid
    step after the clock edge before each strobe.  Without it the rows hold a
    decision per clock, as the decks did before they read ``x2``.
    """
    steps = pcm_capture.CAPTURE_STEPS if x2 is not None else 1
    first = pcm_capture.FIRST_SAMPLE
    strobe = pcm_capture.STROBE_S + 2e-9  # the latch has regenerated
    lines = []
    # ngspice linearize adds the step each time. wrdata prints that accumulated time.
    step = T / steps
    t = 0.0
    # the last row is the record's end, the sample that reads the last strobe
    for r in range((first + len(bits) - 1) * steps + 1):
        j = int((t - strobe) // T)  # the strobe whose decision the latch holds at t
        q = low if j < first - 1 else high if bits[j - (first - 1)] else low
        if x2 is None:
            lines.append(f"{t:.12e} {q:.12e}\n")
        else:
            s = (r - 1) // steps + 1  # the sample whose strobe x2 precedes
            v = x2[s - first] if first <= s < first + len(bits) else 0.0
            lines.append(f"{t:.12e} {q:.12e} {t:.12e} {v:.12e}\n")
        t += step
    return "".join(lines)


def consistent_x2(bits, scale=0.1):
    """The comparator's input of decisions that all agree with it: ``scale`` times the decision."""
    return [scale * (2 * b - 1) for b in bits]


class PcmCaptureDeckTest(unittest.TestCase):
    def test_committed_decks_and_request_are_current(self):
        self.assertEqual(pcm_capture.main(["--check"]), 0)

    def test_capture_holds_the_record_the_grader_needs(self):
        self.assertEqual(pcm_capture.SETTLE_WORDS, pcm_eval.SETTLE_WORDS)
        words = pcm_capture.RECORD_WORDS + pcm_capture.SETTLE_WORDS
        self.assertEqual(pcm_capture.CLOCKS, words * pcm_capture.FRAME)
        # the last sample reads the last strobe; the first reads the first one after the reset
        self.assertEqual(pcm_capture.stop_s(pcm_capture.CLOCKS),
                         (pcm_capture.FIRST_SAMPLE + pcm_capture.CLOCKS - 1) * T)
        self.assertGreater(pcm_capture.FIRST_SAMPLE * T, START_S)
        self.assertLess((pcm_capture.FIRST_SAMPLE - 1) * T, START_S)
        self.assertEqual(pcm_capture.FRAME, 128)  # DR-0003: CIC4 R = 32, FIR D = 4

    def test_deck_is_the_fast_modulator_under_the_3_dbfs_tone(self):
        peak = 2.0 * 10 ** (-3 / 20)
        self.assertAlmostEqual(2 * pcm_capture.PEAK_V, peak, places=12)
        for _, section, temperature_c, vdd, name in pcm_capture.ANCHORS:
            text = (pcm_capture.BENCH / name).read_text()
            self.assertIn(f'.lib "{pcm_capture.MODELS}/sm141064.ngspice" {section}\n', text)
            self.assertIn(f".lib \"{pcm_capture.MODELS}/sm141064.ngspice\" {pcm_capture.MIM_SECTION}\n", text)
            self.assertIn(f".temp {temperature_c}\n", text)
            self.assertIn(f"Vdd vdd 0 {vdd:.2f}\n", text)
            self.assertIn(f"Vinp vinp 0 SIN(1.65 {pcm_capture.PEAK_V:.7f} 1k {pcm_capture.ns(START_S)})\n", text)
            self.assertIn(f"Vinn vinn 0 SIN(1.65 -{pcm_capture.PEAK_V:.7f} 1k {pcm_capture.ns(START_S)})\n", text)
            self.assertIn(" vdd 0 sd_mod_fast\n", text)
            self.assertIn('.include "sd_mod.spice"\n.include "sd_mod_ideal_clk.spice"\n', text)
            self.assertIn("Vrefp refp 0 2.65\nVrefn refn 0 0.65\n", text)

    def test_deck_resamples_the_latch_and_x2_on_a_grid_that_reads_the_hold(self):
        step = pcm_capture.ns(pcm_capture.PERIOD_S / pcm_capture.CAPTURE_STEPS)
        # exact in the deck's seven decimals: every clock edge and the record's end fall on the grid
        self.assertEqual(step, "24.4140625n")
        self.assertEqual(round(float(step[:-1]) * pcm_capture.CAPTURE_STEPS, 9), round(pcm_capture.PERIOD_S * 1e9, 9))
        # one grid step into the clock is after phi2 stops integrating and before phi1 strobes
        self.assertLess(pcm_capture.HOLD_S, pcm_capture.STROBE_READ_S)
        self.assertLess(pcm_capture.STROBE_READ_S, pcm_capture.STROBE_S)
        for _, _, _, _, name in pcm_capture.ANCHORS:
            text = (pcm_capture.BENCH / name).read_text()
            control = text.split(".control\n")[1].split(".endc")[0].split()
            self.assertEqual(control, ["run", "linearize", "v(q)", "v(x2)", "wrdata", "bits.txt", "v(q)", "v(x2)", "quit"])
            # under ngspice -b the .tran card would run a second time after the control block
            self.assertIn("\nquit\n.endc\n.tran ", text)
            # the capture and the .meas cards read these four; nothing else is kept for 82 million samples
            self.assertIn("\n.save v(q) v(x1) v(x2) i(vdd)\n.control\n", text)
            self.assertEqual(text.count(".save "), 1)
            self.assertIn(f".tran {step} {pcm_capture.ns(pcm_capture.stop_s(pcm_capture.CLOCKS))}"
                          f" 0 {pcm_capture.ns(pcm_capture.MAX_STEP_S)}\n", text)
            self.assertIn(".meas tran capture_end_s MAX time\n", text)
            self.assertNotIn("sd_clkgen\n", text.split("* Ideal clock generator")[0])

    def test_request_is_a_deck_list_that_brings_the_capture_home(self):
        request = pcm_capture.request(pcm_capture.CLOCKS)
        self.assertEqual(request["backend"], "batch")
        for key in ("netlist", "corners", "analysis", "measurements"):
            self.assertNotIn(key, request)
        self.assertEqual(request["batch"]["image_profile"], "simlong")
        self.assertIn("set num_threads=1", request["options"]["ngspice_init"])
        self.assertEqual([d["id"] for d in request["decks"]], [a[0] for a in pcm_capture.ANCHORS])
        for deck in request["decks"]:
            self.assertEqual(deck["outputs"], ["bits.txt"])
            self.assertLess(deck["timeout_s"], request["batch"]["job_timeout_s"])

    def test_the_include_closure_beside_the_decks_is_the_committed_netlist(self):
        # a deck-list request stages every include from beside the deck and refuses `..`
        for name in ("sd_mod.spice", "sd_mod_ideal_clk.spice"):
            self.assertIn(f'.include "{name}"\n', (pcm_capture.BENCH / "pcm_capture_tt27_3v30.spice").read_text())
            self.assertNotIn("..", (pcm_capture.BENCH / "pcm_capture_tt27_3v30.spice").read_text())
        self.assertTrue(pcm_capture.SD_MOD_LINK.is_symlink())
        self.assertEqual(pcm_capture.SD_MOD_LINK.read_bytes(), pcm_capture.SD_MOD.read_bytes())
        self.assertEqual(sorted(p.name for p in pcm_capture.files()),
                         sorted(["pcm_capture.request.json"] + [a[4] for a in pcm_capture.ANCHORS]
                                + ["pcm_capture_a.request.json"]
                                + [pcm_capture.segment_name(a[0], part) for a in pcm_capture.ANCHORS for part in ("head", "state")]))


class TwoJobTransientTest(unittest.TestCase):
    """Round A (head and state decks) and round B (tail decks from the states) of a transient
    that spans two jobs: the record does not fit the fleet's whole-job ceiling."""

    def test_the_splice_leaves_each_half_inside_the_job_ceiling(self):
        clocks_a = pcm_capture.HEAD_CLOCKS
        self.assertEqual(clocks_a, pcm_capture.CLOCKS // 2)
        t_a = pcm_capture.t_a(clocks_a)
        # the head's last sample reads strobe K - 1 at the splice; the tail's first strobe follows it
        self.assertEqual(t_a, (pcm_capture.FIRST_SAMPLE + clocks_a) * T)
        self.assertEqual(float(pcm_capture.ns(t_a)[:-1]), t_a * 1e9)  # exact in the deck's decimals
        tail = pcm_capture.stop_s(pcm_capture.CLOCKS) - t_a
        self.assertAlmostEqual(tail, (pcm_capture.CLOCKS - clocks_a - 1) * T, delta=1e-17)  # the tail's decisions
        self.assertEqual(clocks_a + 1 + (pcm_capture.CLOCKS - clocks_a - 1), pcm_capture.CLOCKS)  # every strobe once
        # the fleet ran 0.147 s per clock: each half is about 4,970 s of a 7,100 s unit timeout
        self.assertLess((pcm_capture.RESET_CLOCKS + clocks_a) * 0.147, pcm_capture.UNIT_TIMEOUT_S)
        self.assertLess((pcm_capture.CLOCKS - clocks_a) * 0.147, pcm_capture.UNIT_TIMEOUT_S)
        self.assertGreater(pcm_capture.CLOCKS * 0.147, pcm_capture.JOB_TIMEOUT_S)

    def test_head_deck_is_the_capture_to_the_splice(self):
        step = pcm_capture.ns(T / pcm_capture.CAPTURE_STEPS)
        for anchor_id, section, temperature_c, vdd, name in pcm_capture.ANCHORS:
            head = (pcm_capture.BENCH / pcm_capture.segment_name(anchor_id, "head")).read_text()
            whole = (pcm_capture.BENCH / name).read_text()
            # the same deck to its last line but the capture end and the clock count
            stop_a, stop = pcm_capture.ns(pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)), pcm_capture.ns(pcm_capture.stop_s(pcm_capture.CLOCKS))
            self.assertEqual(head.replace(stop_a, stop).replace(
                f"* {pcm_capture.HEAD_CLOCKS + 1} post-reset clocks", f"* {pcm_capture.CLOCKS} post-reset clocks"), whole)
            self.assertEqual(head.count(".tran "), 1)
            self.assertIn(f".tran {step} {stop_a} 0 {pcm_capture.ns(pcm_capture.MAX_STEP_S)}\n", head)
            self.assertNotIn("uic", head)
            self.assertNotIn(".ic ", head)

    def test_state_deck_stores_only_the_last_steps_and_saves_every_vector(self):
        step = pcm_capture.ns(T / pcm_capture.CAPTURE_STEPS)
        t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
        for anchor_id, section, temperature_c, vdd, _ in pcm_capture.ANCHORS:
            text = (pcm_capture.BENCH / pcm_capture.segment_name(anchor_id, "state")).read_text()
            self.assertIn("\n.save all\n.control\nrun\nset filetype=binary\nwrite state.raw all\nquit\n.endc\n", text)
            self.assertEqual(text.count(".save "), 1)
            # ngspice stores nothing before tstart: the head's transient, kept from two steps before the splice
            self.assertIn(f".tran {step} {pcm_capture.ns(t_a)} {pcm_capture.ns(t_a - 2 * T / pcm_capture.CAPTURE_STEPS)}"
                          f" {pcm_capture.ns(pcm_capture.MAX_STEP_S)}\n", text)
            self.assertNotIn("linearize", text)
            # the head's sources and modulator, card for card
            head = (pcm_capture.BENCH / pcm_capture.segment_name(anchor_id, "head")).read_text()
            body = lambda d: d[d.index("Vdd vdd 0"):d.index(".save ")]  # noqa: E731
            self.assertEqual(body(text), body(head))

    def test_round_a_request_runs_the_head_and_state_deck_of_each_anchor(self):
        request = pcm_capture.request_a()
        self.assertEqual([d["id"] for d in request["decks"]],
                         [f"{a[0]}_{part}" for a in pcm_capture.ANCHORS for part in ("head", "state")])
        self.assertEqual([d["deck"] for d in request["decks"]],
                         [pcm_capture.segment_name(a[0], part) for a in pcm_capture.ANCHORS for part in ("head", "state")])
        self.assertEqual([d["outputs"] for d in request["decks"]],
                         [["bits.txt"], ["state.raw"]] * len(pcm_capture.ANCHORS))
        single = pcm_capture.request(pcm_capture.CLOCKS)
        for key in ("backend", "engine", "models", "batch"):
            self.assertEqual(request[key], single[key])
        # every unit runs at once: the worker's fallback pool is two decks on a 16-vCPU instance,
        # and round A in three waves would run past the job ceiling
        for req in (request, single, pcm_capture.request_b()):
            self.assertEqual(req["options"]["max_workers"], len(req["decks"]))
            self.assertEqual({k: v for k, v in req["options"].items() if k != "max_workers"},
                             {k: v for k, v in single["options"].items() if k != "max_workers"})

    def raw(self, names, points):
        header = ("Title: state\nDate: \nPlotname: Transient Analysis\nFlags: real\n"
                  f"No. Variables: {len(names)}\nNo. Points: {len(points)}\nVariables:\n"
                  + "".join(f"\t{i}\t{n}\t{'time' if i == 0 else 'voltage'}\n" for i, n in enumerate(names))
                  + "Binary:\n")
        return header.encode() + b"".join(struct.pack(f"<{len(names)}d", *p) for p in points)

    def test_tail_deck_restarts_every_node_from_the_state_at_the_splice(self):
        t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
        names = ["time", "v(xmod.s1n)", "i(v.dd)", "v(q)", "v(clk)"]
        states = {}
        for anchor_id, *_ in pcm_capture.ANCHORS:
            states[anchor_id] = self.raw(names, [[t_a - 1e-9, 0.1, 1e-3, 3.3, 0.0], [t_a, 0.1234567890123456, 2e-3, 0.0, 1.5]])
        files = pcm_capture.tail_files(states, pcm_capture.CLOCKS, pcm_capture.HEAD_CLOCKS)
        self.assertEqual(sorted(p.name for p in files),
                         sorted(["pcm_capture_b.request.json"] + [pcm_capture.segment_name(a[0], "tail") for a in pcm_capture.ANCHORS]))
        request = pcm_capture.request_b()
        self.assertEqual([d["id"] for d in request["decks"]], [f"{a[0]}_tail" for a in pcm_capture.ANCHORS])
        # the same job as round A, on capacity Spot cannot reclaim: a reclaim would lose a round
        self.assertEqual(request["batch"], pcm_capture.request_a()["batch"])
        self.assertEqual(request["batch"]["capacity"], "on-demand")
        for anchor_id, section, temperature_c, vdd, name in pcm_capture.ANCHORS:
            text = files[pcm_capture.BENCH / pcm_capture.segment_name(anchor_id, "tail")]
            self.assertIn(f".ic v(xmod.s1n)=0.1234567890123456 v(q)=0 v(clk)=1.5\n", text)  # not time, not the branch current
            self.assertEqual(text.count(".ic "), 1)
            # the drive continues at its phase at the splice, and the reset is released from the first instant
            phase = pcm_capture.drive_phase_deg(t_a)
            self.assertAlmostEqual((phase + 360.0 * 1000.0 * (pcm_capture.RESET_S)) % 360.0,
                                   (360.0 * 1000.0 * t_a) % 360.0, places=9)
            self.assertIn(f"Vinp vinp 0 SIN(1.65 {pcm_capture.PEAK_V:.7f} 1k 0 0 {phase:.12g})\n", text)
            self.assertIn(f"Vinn vinn 0 SIN(1.65 -{pcm_capture.PEAK_V:.7f} 1k 0 0 {phase:.12g})\n", text)
            self.assertIn("Vrst rstu 0 0\n", text)
            # the rest of the record from the splice, every node set before the first step
            stop = pcm_capture.stop_s(pcm_capture.CLOCKS) - t_a
            self.assertIn(f".tran {pcm_capture.ns(T / pcm_capture.CAPTURE_STEPS)} {pcm_capture.ns(stop)} 0"
                          f" {pcm_capture.ns(pcm_capture.MAX_STEP_S)} uic\n", text)
            self.assertIn(f"* {pcm_capture.CLOCKS - pcm_capture.HEAD_CLOCKS - 1} post-reset clocks end at {pcm_capture.ns(stop)}.", text)
            self.assertEqual(text.count("FROM=0.0000000n"), 5)  # the .meas windows start at the splice
            self.assertIn("\nquit\n.endc\n.tran ", text)

    def test_a_state_that_does_not_end_at_the_splice_is_refused(self):
        t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
        states = {a[0]: self.raw(["time", "v(q)"], [[0.0, 0.0], [t_a, 3.3]]) for a in pcm_capture.ANCHORS}
        self.assertEqual(pcm_capture.read_state(states[pcm_capture.ANCHORS[0][0]]), (t_a, {"q": 3.3}))
        states[pcm_capture.ANCHORS[1][0]] = self.raw(["time", "v(q)"], [[0.0, 0.0], [t_a - T, 3.3]])
        with self.assertRaisesRegex(ValueError, "ss_125C_2v97: state ends at"):
            pcm_capture.tail_files(states, pcm_capture.CLOCKS, pcm_capture.HEAD_CLOCKS)
        whole = self.raw(["time", "v(q)"], [[0.0, 0.0], [t_a, 3.3]])
        for bad in (b"", b"Title: x\nFlags: complex\nNo. Variables: 1\nNo. Points: 1\nBinary\n",
                    pcm_capture.ns(t_a).encode(), whole[:-5]):
            with self.assertRaises(ValueError):
                pcm_capture.read_state(bad)

    def test_a_state_without_node_voltages_is_refused(self):
        # an empty node set would write a tail deck with no .ic and no uic
        with self.assertRaisesRegex(ValueError, "no node voltages"):
            pcm_capture.read_state(self.raw(["time", "i(vdd)"], [[1e-3, -6e-4]]))

    def test_round_b_takes_its_states_from_a_collected_round_a_report(self):
        import json
        import tempfile
        t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
        units = []
        with tempfile.TemporaryDirectory() as tmp:
            # a deck-list report names a unit's outputs (a list) and collects them under its id
            for anchor_id, *_ in pcm_capture.ANCHORS:
                d = Path(tmp) / f"{anchor_id}_state"
                d.mkdir()
                (d / "state.raw").write_bytes(self.raw(["time", "v(q)"], [[0.0, 0.0], [t_a, 3.3]]))
                units.append({"id": f"{anchor_id}_state", "status": "pass", "outputs": ["state.raw"], "missing_outputs": []})
                units.append({"id": f"{anchor_id}_head", "status": "pass", "outputs": ["bits.txt"], "missing_outputs": []})
            report = Path(tmp) / "report.json"
            report.write_text(json.dumps({"mode": "decks", "units": units}))
            states = pcm_capture.states_from_report(report)
            self.assertEqual(sorted(states), sorted(a[0] for a in pcm_capture.ANCHORS))
            self.assertEqual(pcm_capture.read_state(states[pcm_capture.ANCHORS[2][0]]), (t_a, {"q": 3.3}))
            # a unit that did not pass, or that brought nothing home, or an error envelope, leaves no state
            units[0]["status"] = "error"  # tt_27C_3v30_state
            report.write_text(json.dumps({"mode": "decks", "units": units}))
            with self.assertRaisesRegex(ValueError, "no state for tt_27C_3v30"):
                pcm_capture.states_from_report(report)
            units[0]["status"], units[0]["outputs"] = "pass", []  # passed, but state.raw is missing
            report.write_text(json.dumps({"mode": "decks", "units": units}))
            with self.assertRaisesRegex(ValueError, "no state for tt_27C_3v30"):
                pcm_capture.states_from_report(report)
            report.write_text(json.dumps({"error": {"code": "batch_job_timeout"}}))
            with self.assertRaisesRegex(ValueError, "not a deck-list report"):
                pcm_capture.states_from_report(report)


class CaptureBitsTest(unittest.TestCase):
    def test_capture_reproduces_the_waveform_reduction(self):
        bits = sigma_delta(0.7, 128 * (512 + 16), 1 / 4096)
        text = capture_text(bits)
        self.assertEqual(pcm_eval.capture_bits(text, VDD, START_S), bits)
        # the samples before and at the reset release are dropped
        self.assertEqual(len(text.splitlines()), len(bits) + pcm_capture.FIRST_SAMPLE)
        figures = pcm_eval.capture_figures(text, VDD, START_S, 512)
        self.assertEqual(figures["clocks"], len(bits))
        self.assertEqual(figures["capture_end_s"], float(text.splitlines()[-1].split()[0]))
        for key in ("qd_sndr_db", "qd_enob_bits", "qd_sfdr_db"):
            self.assertEqual(figures[key], pcm_eval.figures(bits, 512)[key])

    def test_print_rounding_stays_on_the_grid(self):
        bits = [1, 0, 1, 1]
        text = capture_text(bits, low=1e-12, high=VDD - 1e-11)
        self.assertEqual(pcm_eval.capture_bits(text, VDD, START_S), bits)

    def test_dropped_or_repeated_sample_is_an_error(self):
        rows = capture_text([1, 0, 1]).splitlines(keepends=True)
        dropped = pcm_capture.FIRST_SAMPLE + 1
        with self.assertRaises(ValueError):
            pcm_eval.capture_bits("".join(rows[:dropped] + rows[dropped + 1:]), VDD, START_S)
        with self.assertRaises(ValueError):
            pcm_eval.capture_bits("".join(rows + [rows[-1]]), VDD, START_S)
        self.assertEqual(len(pcm_eval.capture_bits("".join(rows), VDD, START_S)), 3)

    def test_unresolved_read_is_an_error(self):
        rows = capture_text([1, 0, 1]).splitlines(keepends=True)
        rows[pcm_capture.FIRST_SAMPLE + 1] = f"{(pcm_capture.FIRST_SAMPLE + 1) * T:.6e} {VDD / 2:.6e}\n"
        with self.assertRaises(ValueError):
            pcm_eval.capture_bits("".join(rows), VDD, START_S)

    def test_malformed_or_empty_capture_is_an_error(self):
        good = capture_text([1, 0])
        for bad in ("", "1 2 3\n", "x\n", good.splitlines(keepends=True)[0]):
            with self.assertRaises(ValueError):
                pcm_eval.capture_bits(bad, VDD, START_S)
        # nothing after the reset release
        with self.assertRaises(ValueError):
            pcm_eval.capture_bits(capture_text([]), VDD, START_S)

    def test_short_capture_does_not_grade(self):
        with self.assertRaises(ValueError):
            pcm_eval.capture_figures(capture_text([1] * 422), VDD, START_S, 512)

    def test_capture_with_the_comparator_input_counts_decisions_against_it(self):
        bits = sigma_delta(0.7, 128 * (512 + 16), 1 / 4096)
        x2 = consistent_x2(bits)
        x2[10] = -(2 * bits[10] - 1) * 0.07  # one error
        x2[20], x2[30], x2[40] = 0.002, 0.005, -(2 * bits[40] - 1) * 0.004  # three inside the trip region
        text = capture_text(bits, x2=x2)
        steps = pcm_capture.CAPTURE_STEPS
        self.assertEqual(len(text.splitlines()), (pcm_capture.FIRST_SAMPLE + len(bits) - 1) * steps + 1)
        # the decisions are the same bits, read on every CAPTURE_STEPS-th row
        self.assertEqual(pcm_eval.capture_bits(text, VDD, START_S, steps=steps), bits)
        with self.assertRaisesRegex(ValueError, "needs more than one row per clock"):
            pcm_eval.capture_bits(text, VDD, START_S)
        out = pcm_eval.capture_figures(text, VDD, START_S, 512, steps=steps)
        self.assertEqual(out["decision_errors"], 1)
        self.assertEqual(out["decision_error_max_abs_x2_v"], 0.07)
        self.assertEqual(out["clocks"], len(bits))
        # Final timestamp from ngspice 47 wrdata at the deck's full duration.
        self.assertEqual(out["capture_end_s"], 1.650976562527e-2)
        self.assertEqual(pcm_eval.decision_errors(bits, x2), (1, 0.07))
        self.assertEqual(pcm_eval.decision_errors([1, 0, 1], [0.1, -0.1, 0.1]), (0, 0.0))
        # the two-column capture carries no comparator input, and the same spectrum
        plain = pcm_eval.capture_figures(capture_text(bits), VDD, START_S, 512)
        self.assertIsNone(plain["decision_errors"])
        self.assertIsNone(plain["decision_error_max_abs_x2_v"])
        for key in ("qd_sndr_db", "qd_enob_bits", "qd_sfdr_db"):
            self.assertEqual(out[key], plain[key])

    def test_a_row_off_the_fine_grid_or_two_times_in_a_row_is_an_error(self):
        bits = [1, 0, 1, 1]
        rows = capture_text(bits, x2=consistent_x2(bits)).splitlines(keepends=True)
        steps = pcm_capture.CAPTURE_STEPS
        good = "".join(rows)
        self.assertEqual(pcm_eval.capture_bits(good, VDD, START_S, steps=steps), bits)
        # one x2 row dropped: every later row sits one grid step early
        with self.assertRaisesRegex(ValueError, "off the grid"):
            pcm_eval.capture("".join(rows[:pcm_capture.FIRST_SAMPLE * steps + 2] + rows[pcm_capture.FIRST_SAMPLE * steps + 3:]),
                             VDD, START_S, steps=steps)
        with self.assertRaisesRegex(ValueError, "off the grid"):
            pcm_eval.capture("".join(rows + [rows[-1]]), VDD, START_S, steps=steps)
        # wrdata repeats the time before each vector; the two must agree
        t, q, t2, x2 = rows[pcm_capture.FIRST_SAMPLE * steps + 1].split()
        self.assertEqual(t, t2)
        rows[pcm_capture.FIRST_SAMPLE * steps + 1] = f"{t} {q} {float(t) + 1e-12:.12e} {x2}\n"
        with self.assertRaisesRegex(ValueError, "two times"):
            pcm_eval.capture("".join(rows), VDD, START_S, steps=steps)
        for bad in ("1 2 3\n", "".join(f"{r} {r} {r} {r} {r}\n" for r in range(5))):
            with self.assertRaises(ValueError):
                pcm_eval.capture(bad, VDD, START_S, steps=steps)

    def test_print_rounding_stays_on_the_fine_grid(self):
        bits = [1, 0, 1, 1]
        text = capture_text(bits, low=1e-12, high=VDD - 1e-11, x2=consistent_x2(bits))
        self.assertEqual(pcm_eval.capture_bits(text, VDD, START_S, steps=pcm_capture.CAPTURE_STEPS), bits)

    def test_nonfinite_timestamps_and_graded_voltages_are_refused(self):
        # The first post-reset decision uses x2 from the hold and q from the clock edge.
        rows = ["0 0 0 0", "0.5 0 0.5 0.1", "1 3.3 1 0"]
        for row, col, message in ((1, 0, "off the grid"), (1, 2, "two times"),
                                  (1, 3, "non-finite x2"), (2, 1, "unresolved decision")):
            for value in ("nan", "inf", "-inf"):
                with self.subTest(row=row, col=col, value=value):
                    sample = [line.split() for line in rows]
                    sample[row][col] = value
                    text = "\n".join(" ".join(fields) for fields in sample)
                    with self.assertRaisesRegex(ValueError, message):
                        pcm_eval.capture(text, VDD, start_s=0, period_s=1, steps=2)

    def test_decision_errors_rejects_nonfinite_input_when_called_directly(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "non-finite x2"):
                pcm_eval.decision_errors([1], [value])

class SpliceTest(unittest.TestCase):
    """``pcm_eval.splice``: the two halves of a transient that spans two jobs as one capture, and
    ``splice_rows``, the join of their parsed rows that the recorder grades from."""

    def halves(self, bits, seam_v=0.0):
        """``(head text, tail text)`` of ``bits``: the head reads the first ``len(bits) // 2`` strobes
        and ends at the splice, the tail restarts there and reads the rest."""
        steps = pcm_capture.CAPTURE_STEPS
        half = len(bits) // 2
        k = pcm_capture.FIRST_SAMPLE + half  # the splice: sample k reads strobe k - 1
        x2 = consistent_x2(bits)
        whole = capture_text(bits, x2=x2).splitlines(keepends=True)
        head = whole[:k * steps + 1]
        # the tail's rows: its first is the splice instant (row k * steps), its time starts there
        step = T / steps
        # the tail's rows are the whole capture's from the splice on, their times counted from zero
        tail = whole[k * steps:]
        out = []
        t = 0.0
        for line in tail:
            cells = line.split()
            out.append(" ".join([f"{t:.12e}" if i % 2 == 0 else c for i, c in enumerate(cells)]) + "\n")
            t += step
        if seam_v:
            cells = out[0].split()
            cells[3] = f"{float(cells[3]) + seam_v:.12e}"
            out[0] = " ".join(cells) + "\n"
        return "".join(head), "".join(out)

    def test_the_two_halves_read_as_the_one_capture(self):
        bits = [0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0][:16]
        whole = capture_text(bits, x2=consistent_x2(bits))
        head, tail = self.halves(bits)
        spliced = pcm_eval.splice(head, tail, steps=pcm_capture.CAPTURE_STEPS)
        self.assertEqual(pcm_eval.capture(spliced, VDD, START_S, steps=pcm_capture.CAPTURE_STEPS),
                         pcm_eval.capture(whole, VDD, START_S, steps=pcm_capture.CAPTURE_STEPS))
        self.assertEqual(len(spliced.splitlines()), len(whole.splitlines()))  # the seam instant appears once

    def test_a_tail_that_does_not_start_where_the_head_stopped_is_refused(self):
        bits = [1, 0, 1, 0, 1, 0, 1, 0]
        head, tail = self.halves(bits, seam_v=2e-5)
        with self.assertRaisesRegex(ValueError, "the tail's first row is not the head's last"):
            pcm_eval.splice(head, tail, steps=pcm_capture.CAPTURE_STEPS)
        head, tail = self.halves(bits, seam_v=pcm_eval.SEAM_V * 0.5)
        pcm_eval.splice(head, tail, steps=pcm_capture.CAPTURE_STEPS)  # within the seam tolerance
        with self.assertRaises(ValueError):
            pcm_eval.splice(head, "", steps=pcm_capture.CAPTURE_STEPS)

    def test_the_rows_join_is_the_text_join_and_grades_as_the_whole_capture(self):
        bits = sigma_delta(0.7, 128 * (512 + 16), 1 / 4096)
        steps = pcm_capture.CAPTURE_STEPS
        whole = capture_text(bits, x2=consistent_x2(bits))
        head, tail = self.halves(bits)
        joined = pcm_eval.splice_rows(pcm_eval.read_rows(head), pcm_eval.read_rows(tail), steps=steps)
        # row for row what the text helper writes, read back; the seam instant appears once
        self.assertEqual(joined, pcm_eval.read_rows(pcm_eval.splice(head, tail, steps=steps)))
        self.assertEqual(len(joined), len(whole.splitlines()))
        out = pcm_eval.capture_figures_rows(joined, VDD, START_S, 512, steps=steps)
        self.assertEqual(out, pcm_eval.capture_figures(pcm_eval.splice(head, tail, steps=steps), VDD, START_S, 512, steps=steps))
        expected = pcm_eval.capture_figures(whole, VDD, START_S, 512, steps=steps)
        for key in out.keys() - {"capture_end_s"}:
            self.assertEqual(out[key], expected[key], key)
        # each half prints its own accumulated drift into the end, far below the record's six digits
        self.assertAlmostEqual(out["capture_end_s"], expected["capture_end_s"], delta=1e-11)

    def test_the_rows_join_takes_the_two_column_capture_too(self):
        bits = [0, 1, 1, 0, 1, 0, 0, 1]
        whole = capture_text(bits).splitlines(keepends=True)
        k = pcm_capture.FIRST_SAMPLE + len(bits) // 2  # the splice: the head's last row and the tail's first
        head, tail = "".join(whole[:k + 1]), "".join(f"{r * T:.12e} {line.split()[1]}\n" for r, line in enumerate(whole[k:]))
        joined = pcm_eval.splice_rows(pcm_eval.read_rows(head), pcm_eval.read_rows(tail))
        self.assertEqual(joined, pcm_eval.read_rows(pcm_eval.splice(head, tail)))
        self.assertEqual(pcm_eval.capture_rows(joined, VDD, START_S), pcm_eval.capture("".join(whole), VDD, START_S))

    @staticmethod
    def text_of(rows):
        return "".join(" ".join(row) + "\n" for row in rows)

    def refusal(self, grade):
        """The message of the ``ValueError`` ``grade`` raises."""
        with self.assertRaises(ValueError) as caught:
            grade()
        return str(caught.exception)

    def test_the_rows_join_refuses_what_the_text_join_refuses(self):
        bits = [1, 0, 1, 0, 1, 0, 1, 0]
        steps = pcm_capture.CAPTURE_STEPS
        head, tail = (pcm_eval.read_rows(half) for half in self.halves(bits))
        off = [row[:] for row in tail]
        off[0][3] = f"{float(off[0][3]) + 2e-5:.12e}"  # the tail's first row is 20 uV off the head's last
        ragged_head = [row[:] for row in head]
        ragged_head[3] = ragged_head[3][:2]
        ragged_tail = [row[:] for row in tail]
        ragged_tail[5] = ragged_tail[5] + ["0"]
        for name, bad_head, bad_tail, message in (
                ("seam", head, off, "the tail's first row is not the head's last"),
                ("short tail", head, tail[:1], "the tail holds nothing beyond the splice"),
                ("no tail", head, [], "the tail holds nothing beyond the splice"),
                ("ragged head", ragged_head, tail, "capture rows must hold a time and one value"),
                ("ragged tail", head, ragged_tail, "capture rows must hold a time and one value"),
                ("two-column tail", head, [row[:2] for row in tail], "capture rows must hold a time and one value"),
                ("no head", [], tail, "capture rows must hold a time and one value")):
            with self.subTest(name):
                self.assertRegex(self.refusal(lambda: pcm_eval.splice_rows(bad_head, bad_tail, steps=steps)), message)
                self.assertEqual(self.refusal(lambda: pcm_eval.splice_rows(bad_head, bad_tail, steps=steps)),
                                 self.refusal(lambda: pcm_eval.splice(self.text_of(bad_head), self.text_of(bad_tail), steps=steps)))

    def test_the_joined_rows_are_read_like_the_whole_capture_s_text(self):
        bits = [1, 0, 1, 0, 1, 0, 1, 0]
        steps = pcm_capture.CAPTURE_STEPS
        head, tail = self.halves(bits)
        joined = pcm_eval.splice_rows(pcm_eval.read_rows(head), pcm_eval.read_rows(tail), steps=steps)
        self.assertEqual(pcm_eval.capture_rows(joined, VDD, START_S, steps=steps),
                         pcm_eval.capture(capture_text(bits, x2=consistent_x2(bits)), VDD, START_S, steps=steps))
        row = (pcm_capture.FIRST_SAMPLE + len(bits) // 2 + 1) * steps  # the tail's first decision, past the seam
        hold = row - steps + 1  # the row that reads the comparator's input before it
        for name, at, col, value, message in (("grid", row, 0, "0", "off the grid"), ("time", row, 2, "inf", "two times"),
                                              ("decision", row, 1, f"{VDD / 2:.12e}", "unresolved decision"),
                                              ("x2", hold, 3, "nan", "non-finite x2")):
            with self.subTest(name):
                bad = [r[:] for r in joined]
                bad[at][col] = value
                self.assertRegex(self.refusal(lambda: pcm_eval.capture_rows(bad, VDD, START_S, steps=steps)), message)
                self.assertEqual(self.refusal(lambda: pcm_eval.capture_rows(bad, VDD, START_S, steps=steps)),
                                 self.refusal(lambda: pcm_eval.capture(self.text_of(bad), VDD, START_S, steps=steps)))


if __name__ == "__main__":
    unittest.main()
