"""Regression checks for the one-sided FFT power sums in the behavioral record."""
import unittest

import modulator_check as model


class SpectralAccounting(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
