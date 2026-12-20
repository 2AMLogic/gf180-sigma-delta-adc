"""Regression coverage for the proposed recursive decimator (DR-0002)."""
import unittest

import numpy as np

import check_recursive_decimator as check
import recursive_decimator as filt


class RecursiveDecimatorTests(unittest.TestCase):
    def test_response_mask_and_ripple(self):
        check.check_response()

    def test_cic_matches_direct_boxcars(self):
        probes = np.random.default_rng(5).choice((-1, 1), size=4096)
        direct = probes
        for _ in range(filt.ORDER):
            direct = np.convolve(direct, np.ones(filt.R, dtype=np.int64))
        edges = np.arange(filt.R - 1, len(probes), filt.R)
        self.assertTrue(np.array_equal(filt.cic_samples(probes), direct[edges - filt.ORDER]))

    def test_pcm_rounding_ties_and_rails(self):
        half = 1 << (filt.PCM_SHIFT - 1)
        for value, want in ((-half - 1, -1), (-half, 0), (half - 1, 0), (half, 1)):
            self.assertEqual(filt.pcm16(value), want)
        for ones, want in ((16, 32767), (0, -32768)):
            clocks = (filt.DISCARD + 3) * 256 + 64
            stream = np.resize([1] * ones + [-1] * (16 - ones), clocks)
            words = list(filt.pcm_counts(stream))
            self.assertEqual([filt.pcm16(x) for x in words[-3:]], [want] * 3)


if __name__ == "__main__":
    unittest.main()
