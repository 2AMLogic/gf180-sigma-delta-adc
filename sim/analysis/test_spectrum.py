import unittest

import numpy as np

from spectrum import analyze

N, FS = 4096, 32000.0
t = np.arange(N) / FS


def record(spur_dbc=-90.0, noise_rms=1e-5, seed=1):
    rng = np.random.default_rng(seed)
    return (0.5 * np.sin(2 * np.pi * 1000 * t)
            + 0.5 * 10 ** (spur_dbc / 20) * np.sin(2 * np.pi * 3000 * t)
            + noise_rms * rng.standard_normal(N))


class SpectrumTest(unittest.TestCase):
    def test_recovers_known_spur_and_noise(self):
        r = analyze(record(spur_dbc=-60.0, noise_rms=1e-6))
        self.assertAlmostEqual(r["sfdr_db"], 60.0, delta=0.05)
        self.assertAlmostEqual(r["sndr_db"], 60.0, delta=0.05)
        self.assertAlmostEqual(r["enob_bits"], (r["sndr_db"] - 1.76) / 6.02)
        self.assertLessEqual(abs(r["spur_hz"] - 3000.0), 4 * FS / N)

    def test_white_noise_level(self):
        rms = 1e-3
        r = analyze(record(spur_dbc=-200.0, noise_rms=rms))
        band = rms**2 * (8000 / 16000)
        expected = 10 * np.log10(0.125 / band)
        self.assertAlmostEqual(r["sndr_db"], expected, delta=0.4)

    def test_failing_case_distorted_record_misses_targets(self):
        r = analyze(record(spur_dbc=-50.0))
        self.assertLess(r["sndr_db"], 74)
        self.assertLess(r["sfdr_db"], 80)

    def test_out_of_band_spur_is_not_counted(self):
        x = record() + 0.05 * np.sin(2 * np.pi * 12000 * t)
        self.assertGreater(analyze(x)["sndr_db"], 80)

    def test_failing_case_incoherent_or_bad_record_is_refused(self):
        with self.assertRaises(ValueError):
            analyze(record(), f_tone_hz=1001.0)
        with self.assertRaises(ValueError):
            analyze(record()[:4000])
        with self.assertRaises(ValueError):
            analyze(np.zeros(N))


if __name__ == "__main__":
    unittest.main()
