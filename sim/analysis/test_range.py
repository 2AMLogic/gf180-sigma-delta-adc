import unittest

from range_eval import edges, evaluate, levels_of, step_name

GAIN0 = 80.0


def curve(range_v, peak=GAIN0, slope=40.0, notch=None):
    """Gains at the bench levels: flat to half the range, then falling
    ``slope`` dB/V from ``peak``; ``notch`` is an optional (level, gain) dip."""
    out = {}
    for i in range(97):
        level = round(-2.4 + 0.05 * i, 2)
        out[step_name(level) + ".gain_db"] = (
            peak if abs(level) <= range_v / 2 else peak - slope * (abs(level) - range_v / 2))
    if notch:
        out[step_name(notch[0]) + ".gain_db"] = notch[1]
    return out


class RangeEvalTest(unittest.TestCase):
    def test_step_names_round_trip(self):
        self.assertEqual(step_name(0.0), "ac_p0000")
        self.assertEqual(step_name(-1.25), "ac_m1250")
        gains = levels_of(curve(1.4))
        self.assertEqual(len(gains), 97)
        self.assertEqual((gains[0.0], gains[-1.25], gains[2.4]),
                         (GAIN0, GAIN0 - 40 * 0.55, GAIN0 - 40 * 1.7))

    def test_edge_is_where_the_gain_has_dropped(self):
        # flat to 0.7 V, then -40 dB/V: -6 dB at 0.85 V, -3 dB at 0.775 V
        m = evaluate(curve(1.4))
        self.assertAlmostEqual(m["node_range_v"], 0.85, places=6)
        self.assertAlmostEqual(m["node_range_3db_v"], 0.775, places=6)
        self.assertAlmostEqual(m["edge6_p_v"], m["edge6_n_v"], places=9)
        self.assertEqual(m["gain0_db"], GAIN0)

    def test_range_is_the_smaller_side(self):
        c = curve(1.4)
        c[step_name(0.75) + ".gain_db"] = GAIN0 - 18
        m = evaluate(c)
        self.assertAlmostEqual(m["node_range_v"], 0.7 + 0.05 * 6 / 18, places=6)
        self.assertAlmostEqual(m["edge6_n_v"], 0.85, places=6)

    def test_failing_case_dip_ends_the_range_without_recovery(self):
        m = evaluate(curve(1.4, notch=(0.3, GAIN0 - 7)))
        self.assertAlmostEqual(m["node_range_v"], 0.25 + 0.05 * 6 / 7, places=6)

    def test_failing_case_weak_ota_misses_gain_and_range(self):
        # 55 dB at zero output, below the 65 dB target, falling 120 dB/V
        m = evaluate(curve(1.4, peak=55.0, slope=120.0))
        self.assertLess(m["gain0_db"], 65)
        self.assertAlmostEqual(m["node_range_v"], 0.75, places=6)
        self.assertLess(m["node_range_v"], evaluate(curve(1.4))["node_range_v"])

    def test_unswept_or_unmeasured_range_is_an_error(self):
        flat = {step_name(round(-2.4 + 0.05 * i, 2)) + ".gain_db": GAIN0 for i in range(97)}
        with self.assertRaises(ValueError):
            evaluate(flat)
        c = curve(1.4)
        c[step_name(0.4) + ".gain_db"] = None
        with self.assertRaises(ValueError):
            evaluate(c)
        with self.assertRaises(ValueError):
            evaluate({})
        with self.assertRaises(ValueError):
            edges({0.3: GAIN0, 0.4: GAIN0})


if __name__ == "__main__":
    unittest.main()
