import unittest

import swing_eval

RANGE = {n: 1.4 for n in swing_eval.NODES}


def waveform(x1p_peak, x2p_peak=1.75):
    names = ["time"] + [f"v({n})" for n in swing_eval.NODES]
    # the first sample sits in reset, far outside every limit
    points = [[0.0, 3.0, 0.3, 3.0, 0.3],
              [1.0, 1.65, 1.65, 1.65, 1.65],
              [2.0, x1p_peak, 3.3 - x1p_peak, x2p_peak, 3.3 - x2p_peak]]
    return {"variables": [{"name": n} for n in names], "points": points}


class SwingTest(unittest.TestCase):
    def test_within_limits_ignores_samples_before_reset_release(self):
        m = swing_eval.evaluate(waveform(2.05), 3.3, RANGE, start_s=1.0)
        self.assertEqual(m["failed"], [])
        self.assertAlmostEqual(m["x1p_range_frac"], 0.8 / 1.4)
        self.assertAlmostEqual(m["x1_vdd_frac"], 1.6 / 3.3)

    def test_excess_swing_fails_node_and_supply_limits(self):
        m = swing_eval.evaluate(waveform(2.90), 3.3, RANGE, start_s=1.0)
        self.assertEqual(m["failed"], ["x1_vdd_frac", "x1n_range_frac", "x1p_range_frac"])

    def test_missing_linear_range_is_an_error(self):
        with self.assertRaises(ValueError):
            swing_eval.evaluate(waveform(2.0), 3.3, {"x1p": 1.4}, start_s=1.0)


if __name__ == "__main__":
    unittest.main()
