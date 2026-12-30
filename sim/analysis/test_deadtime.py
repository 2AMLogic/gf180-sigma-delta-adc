import unittest

from deadtime import active_intervals, deadtime, edge_lag, interpolate

VDD = 3.3
T = [i * 0.1 for i in range(2001)]  # ns


def phase(on, off, ramp=1.0, period=100.0):
    """Trapezoid: rises at ``on`` and falls at ``off`` within each period."""
    out = []
    for t in T:
        u = t % period
        out.append(VDD * max(0.0, min(1.0, (u - on) / ramp, (off + ramp - u) / ramp)))
    return out


class DeadtimeTest(unittest.TestCase):
    def test_recovers_known_gap(self):
        a = active_intervals(T, phase(10, 40), VDD)
        b = active_intervals(T, phase(45, 90), VDD)
        # a leaves at 40 + 0.8, b enters at 45 + 0.2
        self.assertAlmostEqual(deadtime(a, b), 4.4, places=6)

    def test_complement_is_read_inverted(self):
        a = active_intervals(T, phase(10, 40), VDD)
        inverted = [VDD - v for v in phase(45, 90)]
        b = active_intervals(T, inverted, VDD, complement=True)
        self.assertAlmostEqual(deadtime(a, b), 4.4, places=6)

    def test_failing_case_overlap_is_negative(self):
        a = active_intervals(T, phase(10, 50), VDD)
        b = active_intervals(T, phase(45, 90), VDD)
        self.assertAlmostEqual(deadtime(a, b), -5.6, places=6)

    def test_failing_case_short_gap_misses_limit(self):
        a = active_intervals(T, phase(10, 40), VDD)
        b = active_intervals(T, phase(41, 90), VDD)
        self.assertLess(deadtime(a, b), 1.5)

    def test_failing_case_stuck_clock_is_refused(self):
        a = active_intervals(T, phase(10, 40), VDD)
        for level in (0.0, VDD):
            stuck = active_intervals(T, [level] * len(T), VDD)
            with self.assertRaises(ValueError):
                deadtime(a, stuck)

    def test_edge_lag_sign(self):
        self.assertAlmostEqual(edge_lag(T, phase(10, 40), phase(11, 42), VDD), 2.0, places=6)
        self.assertLess(edge_lag(T, phase(10, 42), phase(11, 40), VDD), 0)

    def test_repeated_timestamp_does_not_divide_by_zero(self):
        self.assertEqual(interpolate([0, 1, 1, 2], [0, 1, 3, 3], 1), 3)


if __name__ == "__main__":
    unittest.main()
