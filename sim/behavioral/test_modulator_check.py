"""Regression checks for the spectral estimator and coefficient sweep."""
import itertools
import math
import unittest

import modulator_check as model


class SpectralAccounting(unittest.TestCase):
    def test_interior_tone_and_mirror(self):
        n = 65536
        k = n // 2 - 16
        x = [math.cos(2 * math.pi * k * i / n) for i in range(n)]
        power = model.rfft_mag2(x)
        carrier = (n / 2) ** 2
        self.assertAlmostEqual(power[k] / carrier, 1.0, places=10)
        self.assertLess(power[n // 2 - k] / carrier, 1e-20)

    def test_band_boundary(self):
        n = 65536
        df = model.FS_HZ / n
        edge = int(model.BW_HZ / df)
        tone = int(model.F_TONE_HZ / df)
        chain = {"r": 32, "f_stop": 24000}
        psd = [0.0] * (n // 2 + 1)
        psd[edge] = 1.0
        self.assertEqual(model.sqnr(psd, tone), (0.0, 1.0))
        self.assertEqual(model.folded_noise(psd, chain, 80), (0.0, 0.0))
        psd[edge] = 0.0
        psd[edge + 1] = 1.0
        self.assertEqual(model.sqnr(psd, tone), (0.0, 0.0))
        transition, stop = model.folded_noise(psd, chain, 80)
        gain = model.chain_gain((edge + 1) * df, chain, 80)
        self.assertAlmostEqual(transition, gain ** 2)
        self.assertEqual(stop, 0.0)

    def test_dc_and_nyquist_power(self):
        # A unit DC or Nyquist input has unit mean-square power. A periodic
        # Hann puts 2/3 in the endpoint and 1/3 in the adjacent one-sided bin.
        for x, endpoint in (([1.0] * 1024, 0), ([1.0, -1.0] * 512, -1)):
            psd = model.spectrum(x)
            self.assertAlmostEqual(psd[endpoint], 2 / 3)
            self.assertAlmostEqual(sum(psd), 1.0)


class SamplingNoise(unittest.TestCase):
    def test_second_stage_four_sampling_events(self):
        budget = model.budget(98.37)
        charge_variance = sum(model.K_B * model.T_K * cap for cap in (
            model.CS_X1_F, model.CS_DAC2_F, model.CS_X1_F, model.CS_DAC2_F))
        step_variance = charge_variance / model.CI2_F ** 2
        self.assertAlmostEqual(budget['st2_sigma_samp_v'] ** 2 / step_variance, 1.0)
        self.assertAlmostEqual(budget['st2_inband_samp_v2'] / (step_variance * budget['st2_mult']), 1.0)
        self.assertAlmostEqual((budget['st2_sigma_ota_v'] ** 2 + step_variance) *
                               budget['st2_mult'] / budget['alloc_v2']['stage2'], 1.0)


class CoefficientSensitivity(unittest.TestCase):
    def test_dc_startup_at_joint_corner(self):
        corner = dict(zip(model.RATIO_NAMES, (1.1, 0.9, 1.1, 0.9)))
        coef = {name: value * corner[name] for name, value in model.COEF.items()}
        # The largest x2 excursion occurs on edge 70. A settled-only window
        # at this input would understate the required range.
        _, x2 = model.dc_peaks(0.8, coef, 16384)
        self.assertAlmostEqual(x2 * model.V_REF_V, 0.6537890625)

    def test_ratio_corners(self):
        # Independent numerator mismatch can vary ratios with a shared denominator.
        cases = list(model.sensitivity_factors())
        joint = set(itertools.product((0.9, 1.1), repeat=4))
        singles = {(1.0,) * i + (f,) + (1.0,) * (3 - i)
                   for i in range(4) for f in (0.9, 1.1)}
        self.assertCountEqual(cases, joint | singles)


if __name__ == "__main__":
    unittest.main()
