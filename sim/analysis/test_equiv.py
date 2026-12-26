import unittest

import equiv_eval

T = equiv_eval.PERIOD_S
RST = equiv_eval.RESET_S
VDD = 3.3
# a 4-clock limit cycle near zero: x2 hits 0 at clock 4, as the u = 0 deck does
X1 = [0.0, -0.125, 0.0, 0.125, 0.0, -0.125, 0.0, 0.125, 0.0, -0.125]
X2 = [0.0, -0.03125, -0.01172, 0.01953, 0.0, -0.03125, -0.01172, 0.01953, 0.0, -0.03125]
Y = [1, -1, -1, 1, -1, -1, -1, 1, 1, -1]


def waveform(x1a=X1, x2a=X2, ya=Y, x1b=X1, x2b=X2, yb=Y, lag_b=0.0, clocks_b=None):
    """Both sides of one ``equiv`` transient, from per-clock states and decisions.

    ``lag_b`` delays the fast deck's phases; ``clocks_b`` stops its clock
    after that many clocks.  Each clock ``k`` strobes at ``RST + k*T + lag``
    (``phi1`` rises), reads the state set by clock ``k - 1``, and shows the
    next state from 125 ns on, after ``phi2`` has risen at 122 ns.
    """
    n = len(x1a)
    sides = (("a", x1a, x2a, ya, 0.0, n), ("b", x1b, x2b, yb, lag_b, n if clocks_b is None else clocks_b))
    t = {RST - 3e-9, RST - 1e-9}
    for _, _, _, _, lag, count in sides:
        for k in range(count):
            t0 = RST + k * T + lag + 8e-9  # the strobe follows the reset release
            t.update(t0 + d for d in (-2e-9, -1e-9, -0.05e-9, 0.0, 0.05e-9, 1e-9, 2e-9, 116.9e-9, 117e-9,
                                      121.9e-9, 122e-9, 122.1e-9, 124.9e-9, 125e-9, 125.1e-9,
                                      238.9e-9, 239e-9, T - 1e-9))
    t = sorted(t)
    cols = {}
    for side, x1, x2, y, lag, count in sides:
        def k_of(tt, lag=lag, count=count):
            k = int((tt - RST - lag + 1e-12) // T)
            return k if 0 <= k < count else None

        def at(tt, lag=lag, count=count):
            k = k_of(tt, lag, count)
            if k is None:
                return None
            return k, tt - RST - k * T - lag - 8e-9  # (clock, ns after the strobe)

        def phase(on, off, at=at):
            def f(tt):
                a = at(tt)
                return VDD if a and on <= a[1] < off else 0.0
            return f

        def held(seq, at=at):
            def f(tt):
                a = at(tt)
                if not a:
                    return 0.0
                k, into = a
                return seq[k] if into < 125e-9 else seq[min(k + 1, len(seq) - 1)]
            return f
        h1, h2 = held(x1), held(x2)
        cols[f"{side}_p1"] = phase(0.0, 117e-9)
        cols[f"{side}_p2"] = phase(114e-9, 231e-9)
        cols[f"{side}_q"] = lambda tt, y=y, at=at: VDD if (a := at(tt)) and a[1] >= 1e-9 and y[a[0]] > 0 else 0.0
        cols[f"{side}_x1"], cols[f"{side}_x2"] = h1, h2
        for name, h in (("x1", h1), ("x2", h2)):
            cols[f"{side}_{name}p"] = lambda tt, h=h: 1.65 + h(tt) / 2
            cols[f"{side}_{name}n"] = lambda tt, h=h: 1.65 - h(tt) / 2
    return t, {name: [f(tt) for tt in t] for name, f in cols.items()}


class EquivTest(unittest.TestCase):
    def test_identical_decks_agree_everywhere(self):
        t, c = waveform()
        f = equiv_eval.figures(t, c, VDD)
        self.assertEqual(f["clocks"], len(X1) - 1)
        self.assertEqual(f["matched_clocks"], len(X1) - 1)
        self.assertEqual(f["decision_mismatches"], 0)
        self.assertEqual(f["first_mismatch_abs_x2_v"], 0.0)
        for k, v in f.items():
            if k.endswith("_diff_v"):
                self.assertEqual(v, 0.0, k)

    def test_a_strobe_offset_within_half_a_period_is_not_a_difference(self):
        for lag in (0.8e-9, 4.96e-9, -2.65e-9 + 8e-9):
            t, c = waveform(lag_b=lag)
            self.assertEqual(equiv_eval.figures(t, c, VDD)["x1_diff_max_v"], 0.0)
        t, c = waveform(lag_b=150e-9)
        with self.assertRaises(ValueError):
            equiv_eval.figures(t, c, VDD)

    def test_state_error_is_the_maximum_over_the_shared_history(self):
        f = equiv_eval.figures(*waveform(x1b=[v + 0.5e-3 for v in X1]), VDD)
        self.assertAlmostEqual(f["x1_diff_max_v"], 0.5e-3)
        self.assertAlmostEqual(f["x2_diff_max_v"], 0.0)
        self.assertAlmostEqual(f["x1p_envelope_diff_v"], 0.5e-3)
        self.assertAlmostEqual(f["x1p_envelope_diff_frac"], 0.5e-3 / (2 * 0.125 / 2))

    def test_a_trip_region_mismatch_ends_the_comparison_and_is_reported_by_its_x2(self):
        # clock 4 sits at +1 mV: the reference decides -1 there and the fast deck +1,
        # after which the two loops run opposite patterns
        x2a = list(X2)
        x2a[4] = 1e-3
        yb = list(Y)
        yb[4] = 1
        x1b = [-v if k >= 5 else v for k, v in enumerate(X1)]
        x2b = [-v if k >= 5 else v for k, v in enumerate(x2a)]
        f = equiv_eval.figures(*waveform(x2a=x2a, yb=yb, x1b=x1b, x2b=x2b), VDD)
        self.assertEqual(f["matched_clocks"], 4)
        self.assertEqual(f["x1_diff_max_v"], 0.0)
        self.assertEqual(f["x2_diff_max_v"], 0.0)
        self.assertEqual(f["decision_mismatches"], 1)
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], 1e-3)
        self.assertEqual(f["x2p_envelope_diff_v"], 0.0)  # the same cycle, mirrored

    def test_a_mismatch_outside_the_trip_region_shows_in_its_figure(self):
        x2a = list(X2)
        x2a[4] = 20e-3
        yb = list(Y)
        yb[4] = 1
        f = equiv_eval.figures(*waveform(x2a=x2a, yb=yb), VDD)
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], 20e-3)

    def test_a_deck_that_stops_switching_is_an_error(self):
        with self.assertRaises(ValueError):
            equiv_eval.figures(*waveform(clocks_b=7), VDD)

    def test_evaluate_reads_the_klt_waveform(self):
        t, c = waveform()
        wf = {"variables": [{"name": "time"}] + [{"name": f"v({n})"} for n in c],
             "points": [[t[i]] + [c[n][i] for n in c] for i in range(len(t))]}
        self.assertEqual(equiv_eval.evaluate(wf, VDD)["clocks"], len(X1) - 1)


if __name__ == "__main__":
    unittest.main()
