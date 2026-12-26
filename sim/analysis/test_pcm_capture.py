"""``pcm_eval``'s capture reader and ``sim/modulator/pcm_capture.py``'s committed decks."""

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


def capture_text(bits, low=0.0, high=VDD):
    """Rows the capture deck writes for ``bits``: sample s reads strobe s - 1."""
    rows = [(s * T, low) for s in range(pcm_capture.FIRST_SAMPLE)]
    rows += [((pcm_capture.FIRST_SAMPLE + k) * T, high if b else low) for k, b in enumerate(bits)]
    return "".join(f"{t:.12e} {v:.12e}\n" for t, v in rows)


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

    def test_deck_resamples_the_latch_once_per_clock_after_the_run(self):
        for _, _, _, _, name in pcm_capture.ANCHORS:
            text = (pcm_capture.BENCH / name).read_text()
            control = text.split(".control\n")[1].split(".endc")[0].split()
            self.assertEqual(control, ["run", "linearize", "v(q)", "wrdata", "bits.txt", "v(q)", "quit"])
            # under ngspice -b the .tran card would run a second time after the control block
            self.assertIn("\nquit\n.endc\n.tran ", text)
            # the capture and the .meas cards read these four; nothing else is kept for 82 million samples
            self.assertIn("\n.save v(q) v(x1) v(x2) i(vdd)\n.control\n", text)
            self.assertEqual(text.count(".save "), 1)
            self.assertIn(f".tran {pcm_capture.ns(T)} {pcm_capture.ns(pcm_capture.stop_s(pcm_capture.CLOCKS))}"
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
                         sorted(["pcm_capture.request.json"] + [a[4] for a in pcm_capture.ANCHORS]))


class CaptureBitsTest(unittest.TestCase):
    def test_capture_reproduces_the_waveform_reduction(self):
        bits = sigma_delta(0.7, 128 * (512 + 16), 1 / 4096)
        text = capture_text(bits)
        self.assertEqual(pcm_eval.capture_bits(text, VDD, START_S), bits)
        # the samples before and at the reset release are dropped
        self.assertEqual(len(text.splitlines()), len(bits) + pcm_capture.FIRST_SAMPLE)
        figures = pcm_eval.capture_figures(text, VDD, START_S, 512)
        self.assertEqual(figures["clocks"], len(bits))
        self.assertEqual(figures["capture_end_s"], (pcm_capture.FIRST_SAMPLE + len(bits) - 1) * T)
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


if __name__ == "__main__":
    unittest.main()
