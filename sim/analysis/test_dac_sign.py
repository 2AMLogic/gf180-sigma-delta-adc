import unittest

from dac_sign_eval import C1, STEP1_V, STEP2_V, figures


def loop(n, sign=1):
    """Ideal DR-0001 loop at zero input; ``sign=-1`` wires the DAC backwards."""
    states, bits, x1, x2 = [(0.0, 0.0)], [], 0.0, 0.0
    for _ in range(n):
        y = 1 if x2 >= 0 else -1
        x1, x2 = x1 - sign * y * STEP1_V, x2 + C1 * x1 - sign * y * STEP2_V
        states.append((x1, x2))
        bits.append(y)
    return states, bits


class DacSignTest(unittest.TestCase):
    def test_ideal_loop_has_unit_step_ratios(self):
        out = figures(*loop(24))
        for name in ("x1_step_ratio_min", "x1_step_ratio_max", "x2_step_ratio_min", "x2_step_ratio_max"):
            self.assertAlmostEqual(out[name], 1.0)
        self.assertEqual(out["decision_errors"], 0)

    def test_reversed_dac_gives_negative_ratios(self):
        # alternate the applied bit by hand: a reversed loop rails on one value
        states = [(0.0, 0.0), (STEP1_V, STEP2_V), (0.0, C1 * STEP1_V)]
        out = figures(states, [1, -1])
        self.assertAlmostEqual(out["x1_step_ratio_max"], -1.0)
        self.assertAlmostEqual(out["x2_step_ratio_max"], -1.0)

    def test_wrong_comparator_polarity_is_counted(self):
        states, bits = loop(8)
        self.assertGreater(figures(states, [-b for b in bits])["decision_errors"], 0)

    def test_stuck_bit_is_rejected(self):
        states, bits = loop(8)
        with self.assertRaises(ValueError):
            figures(states, [1] * len(bits))


if __name__ == "__main__":
    unittest.main()
