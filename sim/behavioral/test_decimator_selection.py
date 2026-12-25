"""Regression checks for the selected 32 kS/s decimator chain (DR-0003)."""
import unittest
from fractions import Fraction

import numpy as np

import decimator_selection as ds
import modulator_check as model


def chain_attenuation_db(freq, taps):
    fa = np.abs((freq + ds.CIC_RATE / 2) % ds.CIC_RATE - ds.CIC_RATE / 2)
    return -20 * np.log10(np.maximum(ds.cic_gain(freq) * np.abs(ds.fir_zero_phase(fa, taps)), 1e-300))


class Response(unittest.TestCase):
    def test_committed_taps_meet_rows_3_3_and_3_4(self):
        self.assertEqual(ds.TAPS, ds.TAPS[::-1])
        self.assertEqual(sum(ds.TAPS), 1 << 18)
        self.assertLessEqual(max(abs(t) for t in ds.TAPS), (1 << 17) - 1)
        resp = ds.response_check()
        self.assertLessEqual(resp["ripple_db"], 0.1)
        self.assertEqual(resp["dc_gain_db"], 0.0)
        self.assertGreaterEqual(resp["stopband_min_db"], 80.0)
        self.assertLess(resp["nonfolding_min_db"], resp["stopband_min_db"])

    def test_committed_taps_meet_the_row_3_4_floor_between_folding_bands(self):
        grid = np.arange(ds.FIRST_FOLD, model.FS_HZ / 2 + 1, 5.0)
        other = grid[~ds.folding_set(grid)]
        self.assertGreaterEqual(chain_attenuation_db(other, ds.TAPS).min(), 70.0)

    def test_folding_geometry(self):
        f = np.array([24000.0, 32000.0, 39000.0, 120000.0, 136000.0, 56000.0, 64000.0,
                      8000.0, 8005.2, 16000.0, 23999.0, 40000.0, 145000.0, 2048000.0])
        self.assertEqual(ds.folding_set(f).tolist(),
                         [True, True, True, True, True, True, True, False, False, False, False, True, False, True])
        self.assertEqual(ds.F_OUT, 32000.0)
        self.assertEqual(ds.DECIM, 128)
        self.assertEqual(ds.FIRST_FOLD, 24000.0)

    def test_shorter_design_fails_the_stopband_gate(self):
        taps = ds.design_fir(n=33, weight=0.003)
        grid = np.arange(0, model.FS_HZ / 2 + 1, 50.0)
        att = chain_attenuation_db(grid, taps)
        self.assertLess(att[ds.folding_set(grid)].min(), 80.0)
        self.assertGreaterEqual(chain_attenuation_db(grid, ds.TAPS)[ds.folding_set(grid)].min(), 80.0)


class Model(unittest.TestCase):
    def test_vectorized_equals_serial_and_schedule(self):
        mod = ds.model_check()
        for key in ("words_equal", "strobe_ok", "serial_unrounded_equal", "reset_restarts"):
            self.assertTrue(mod[key], key)
        self.assertEqual(mod["first_strobe_edge"], 53)
        self.assertEqual(mod["strobe_period_edges"], 128)
        self.assertEqual(mod["step_codes"], [32767, -32768])
        self.assertEqual(mod["pattern_codes"], [4096, -4096])
        self.assertEqual(mod["impulse_last_word"], 15)
        self.assertAlmostEqual(mod["spectrum_vs_time_v2"][0] / mod["spectrum_vs_time_v2"][1], 1.0, places=6)

    def test_output_word_ladder(self):
        words = ds.decimate(np.full(4096, 1))
        self.assertEqual(int(words[-1]), 32767)
        self.assertEqual(int(ds.decimate(np.full(4096, -1))[-1]), -32768)


class Orbits(unittest.TestCase):
    def test_counterexample_periods_reproduce_record(self):
        coef = ds.stress_coef(ds.R_STRESS)
        self.assertEqual(coef["c1"], Fraction(3, 40))
        for level, period in ds.COUNTEREXAMPLES:
            bits, start, found = ds.periodic_orbit(level, coef, 2 * period + 16)
            self.assertEqual((start, len(bits)), (0, period))
        self.assertEqual(ds.periodic_orbit(Fraction(12, 125), ds.exact_coef(model.COEF), 4000)[1:], (0, 500))

    def test_selected_geometry_passes_and_16ks_control_fails(self):
        coef = ds.stress_coef(ds.R_STRESS)
        for level, period in ds.COUNTEREXAMPLES[:1] + ds.COUNTEREXAMPLES[2:]:
            bits, _, _ = ds.periodic_orbit(level, coef, 2 * period + 16)
            self.assertLessEqual(ds.folded_spectrum(bits, oob_only=True), ds.FOLD_LIMIT)
            self.assertGreater(ds.folded_spectrum(bits, out_decim=2 * ds.DECIM), ds.FOLD_LIMIT)

    def test_edge_orbit_line_stays_above_the_band(self):
        level, period = ds.EDGE_ORBIT
        bits, start, found = ds.periodic_orbit(level, ds.stress_coef(ds.R_STRESS), 2 * period + 16)
        self.assertEqual((start, found), (0, period))
        self.assertLess(ds.folded_spectrum(bits, oob_only=True), ds.FOLD_LIMIT)
        self.assertGreater(ds.folded_spectrum(bits, out_decim=2 * ds.DECIM), 3 * ds.FOLD_LIMIT)


class NearEdgeLineTest(unittest.TestCase):
    def test_line_above_8_khz_is_not_folded_but_reaches_the_estimator_sum(self):
        level = Fraction(-255, 130559)
        bits, _, period = ds.periodic_orbit(level, ds.stress_coef(ds.R_STRESS), 8 * level.denominator + 16)
        self.assertEqual(period, 130559)
        fm, power = ds.output_lines(bits)
        near = (fm > ds.BW) & (fm <= ds.BW + ds.EDGE_REACH_HZ)
        line = 2 * float(power[near].sum())
        self.assertGreater(line, ds.FOLD_LIMIT)
        self.assertGreater(line, ds.QUANT_SHARE_V2)
        self.assertLess(ds.folded_spectrum(bits, oob_only=True), 1e-3 * ds.FOLD_LIMIT)
        share = ds.estimator_fraction(float(fm[near][power[near].argmax()]))
        self.assertTrue(0.5 < share < 0.75, share)

if __name__ == "__main__":
    unittest.main()
