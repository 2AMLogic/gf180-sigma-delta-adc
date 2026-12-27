import math
import unittest

import equiv_eval

T = equiv_eval.PERIOD_S
RST = equiv_eval.RESET_S
VDD = 3.3
# a 4-clock limit cycle near zero: x2 hits 0 at clock 4, as the u = 0 deck does
X1 = [0.0, -0.125, 0.0, 0.125, 0.0, -0.125, 0.0, 0.125, 0.0, -0.125]
X2 = [0.0, -0.03125, -0.01172, 0.01953, 0.0, -0.03125, -0.01172, 0.01953, 0.0, -0.03125]
Y = [1, -1, -1, 1, -1, -1, -1, 1, 1, -1]


def waveform(x1a=X1, x2a=X2, ya=Y, x1b=X1, x2b=X2, yb=Y, lag_b=0.0, clocks_b=None, dense=False):
    """Both sides of one ``equiv`` transient, from per-clock states and decisions.

    ``lag_b`` delays the fast deck's phases; ``clocks_b`` stops its clock
    after that many clocks.  Each clock ``k`` strobes at ``RST + k*T + lag``
    (``phi1`` rises), reads the state set by clock ``k - 1``, and shows the
    next state from 125 ns on, after ``phi2`` has risen at 122 ns.
    ``dense`` samples every edge from both sides within 0.1 ns, as a solver
    does, so that keeping every second sample keeps each edge a step.
    """
    n = len(x1a)
    sides = (("a", x1a, x2a, ya, 0.0, n), ("b", x1b, x2b, yb, lag_b, n if clocks_b is None else clocks_b))
    t = {RST - 3e-9, RST - 1e-9}
    fine = tuple(e + d for e in (0.0, 1e-9, 114e-9, 117e-9, 231e-9) for d in (-0.1e-9, -0.05e-9, 0.05e-9, 0.1e-9))
    for _, _, _, _, lag, count in sides:
        for k in range(count):
            t0 = RST + k * T + lag + 8e-9  # the strobe follows the reset release
            t.update(t0 + d for d in (-2e-9, -1e-9, -0.05e-9, 0.0, 0.05e-9, 1e-9, 2e-9, 116.9e-9, 117e-9,
                                      121.9e-9, 122e-9, 122.1e-9, 124.9e-9, 125e-9, 125.1e-9,
                                      238.9e-9, 239e-9, T - 1e-9, *((fine if dense else ()))))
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
    cols[equiv_eval.TAIL["a"]] = lambda tt: 1.02  # each deck's comparator tail node
    cols[equiv_eval.TAIL["b"]] = lambda tt: 1.01
    return t, {name: [f(tt) for tt in t] for name, f in cols.items()}


class EquivTest(unittest.TestCase):
    def test_identical_decks_agree_everywhere(self):
        t, c = waveform()
        f = equiv_eval.figures(t, c, VDD)
        self.assertEqual(f["clocks"], len(X1))
        self.assertEqual(f["matched_clocks"], len(X1))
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
        yb[5:] = [-v for v in Y[5:]]
        x1b = [-v if k >= 5 else v for k, v in enumerate(X1)]
        x2b = [-v if k >= 5 else v for k, v in enumerate(x2a)]
        f = equiv_eval.figures(*waveform(x2a=x2a, yb=yb, x1b=x1b, x2b=x2b), VDD)
        self.assertEqual(f["matched_clocks"], 4)
        self.assertEqual(f["x1_diff_max_v"], 0.0)
        self.assertEqual(f["x2_diff_max_v"], 0.0)
        self.assertEqual(f["decision_mismatches"], 6)
        self.assertEqual((f["ref_decision_errors"], f["fast_decision_errors"]), (0, 0))
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], 1e-3)
        self.assertEqual(f["x2p_envelope_diff_v"], 0.0)  # the same cycle, mirrored

    def test_a_mismatch_outside_the_trip_region_shows_in_its_figure(self):
        x2a = list(X2)
        x2a[4] = 20e-3
        yb = list(Y)
        yb[4] = 1
        f = equiv_eval.figures(*waveform(x2a=x2a, yb=yb), VDD)
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], 20e-3)

    def test_a_stuck_decision_after_an_ambiguous_split(self):
        # At the first strobe both x2 traces are zero; later the correct bit
        # alternates. Exactly +/-5 mV still permits either comparator decision.
        trip = equiv_eval.TRIP_V
        x2 = [0.0, trip, 0.02, -0.02] * 30
        bits = [1, -1, 1, -1] * 30
        stuck = [-1] * 120
        for ya, yb, errors in ((bits, stuck, (0, 30)), (stuck, bits, (30, 0))):
            f = equiv_eval.figures(*waveform(X1 * 12, x2, ya, X1 * 12, x2, yb), VDD)
            self.assertEqual(f["clocks"], 120)
            self.assertEqual(f["decision_mismatches"], 60)
            self.assertEqual(f["first_mismatch_abs_x2_v"], 0.0)
            self.assertEqual((f["ref_decision_errors"], f["fast_decision_errors"]), errors)

    def test_reference_errors_are_sorted_by_the_previous_decision(self):
        # x2 swings +-30 mV, +20 mV and +-10 mV; the reference decides against
        # it at +30 mV (a change), +20 mV (kept) and -30 mV (a change), and
        # reverses correctly at -10 mV and nowhere nearer zero
        x2 = [0.0, 0.03, 0.02, -0.03, -0.01] * 24
        ya = [1, -1, -1, 1, -1] * 24
        f = equiv_eval.figures(*waveform(X1 * 12, x2, ya, X1 * 12, x2, ya), VDD)
        self.assertEqual(f["decision_mismatches"], 0)
        self.assertEqual(f["ref_decision_errors"], 72)
        self.assertEqual((f["ref_error_repeats"], f["ref_error_reversals"]), (24, 48))
        self.assertAlmostEqual(f["ref_error_max_abs_x2_v"], 0.03)
        self.assertAlmostEqual(f["ref_reversal_min_abs_x2_v"], 0.01)

    def test_a_stuck_loop_never_reverses_and_has_no_reversal_minimum(self):
        trip = equiv_eval.TRIP_V
        x2 = [0.0, trip, 0.02, -0.02] * 30
        stuck = [-1] * 120
        f = equiv_eval.figures(*waveform(X1 * 12, x2, stuck, X1 * 12, x2, stuck), VDD)
        self.assertEqual((f["ref_error_repeats"], f["ref_error_reversals"]), (30, 0))
        self.assertAlmostEqual(f["ref_error_max_abs_x2_v"], 0.02)
        self.assertIsNone(f["ref_reversal_min_abs_x2_v"])  # no correct reversal

    def test_an_error_at_the_first_strobe_is_in_the_maximum_and_unclassified(self):
        x2 = [0.03] + [0.0] * 119
        y = [-1] * 120
        f = equiv_eval.figures(*waveform(X1 * 12, x2, y, X1 * 12, x2, y), VDD)
        self.assertEqual(f["ref_decision_errors"], 1)
        self.assertAlmostEqual(f["ref_error_max_abs_x2_v"], 0.03)
        self.assertEqual((f["ref_error_repeats"], f["ref_error_reversals"], f["ref_error_unclassified"]), (0, 0, 1))

    def test_unresolved_reads_end_the_matching_prefix_and_break_reversal_history(self):
        x1 = [0.0] * 6
        x2 = [-0.03, 0.03, 0.03, 0.015, -0.03, -0.01]
        ya = [-1, 1, -1, 1, -1, -1]
        yb = [-1, 1, 1, 1, -1, -1]
        t, c = waveform(x1, x2, ya, [0.0, 0.0, 0.02, 0.0, 0.0, 0.0], x2, yb)
        for voltage, (side, clocks) in ((0.51, ("a", (1, 4))), (0.49, ("b", (3,)))):
            c[f"{side}_q"] = [voltage * VDD if int((instant - RST) // T) in clocks else value
                              for instant, value in zip(t, c[f"{side}_q"])]
        f = equiv_eval.figures(t, c, VDD)
        self.assertEqual((f["ref_unresolved"], f["fast_unresolved"]), (2, 1))
        self.assertEqual((f["matched_clocks"], f["decision_mismatches"]), (1, 1))
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], 0.03)
        self.assertEqual(f["x1_diff_max_v"], 0.0)
        self.assertEqual((f["ref_decision_errors"], f["fast_decision_errors"]), (1, 0))
        self.assertEqual((f["ref_error_unclassified"], f["ref_error_repeats"], f["ref_error_reversals"]), (1, 0, 0))
        self.assertAlmostEqual(f["ref_reversal_min_abs_x2_v"], 0.015)

    def test_strobe_lag_is_measured_at_every_clock(self):
        f = equiv_eval.figures(*waveform(), VDD)
        self.assertEqual((f["strobe_lag_min_s"], f["strobe_lag_max_s"]), (0.0, 0.0))
        f = equiv_eval.figures(*waveform(lag_b=4.96e-9), VDD)
        self.assertAlmostEqual(f["strobe_lag_min_s"], -4.96e-9)
        self.assertAlmostEqual(f["strobe_lag_max_s"], -4.96e-9)

    def test_strobe_lag_skips_excluded_clocks(self):
        t, c = waveform()
        first = RST + 8e-9
        # the reference's first strobe alone is about 1.5 ns late
        c["a_p1"] = [0.0 if first - 1e-10 <= tt < first + 1.5e-9 else v for tt, v in zip(t, c["a_p1"])]
        self.assertGreater(equiv_eval.figures(t, c, VDD)["strobe_lag_max_s"], 1e-9)
        f = equiv_eval.figures(t, c, VDD, start_s=RST + T)
        self.assertAlmostEqual(f["strobe_lag_min_s"], 0.0)
        self.assertAlmostEqual(f["strobe_lag_max_s"], 0.0)

    def test_a_deck_that_stops_switching_is_an_error(self):
        with self.assertRaises(ValueError):
            equiv_eval.figures(*waveform(clocks_b=7), VDD)

    def test_final_completed_decision_and_state_are_compared(self):
        yb = Y[:-1] + [-Y[-1]]
        x1b = X1[:-1] + [X1[-1] + 0.01]
        f = equiv_eval.figures(*waveform(yb=yb, x1b=x1b), VDD)
        self.assertEqual((f["clocks"], f["matched_clocks"], f["decision_mismatches"]), (10, 9, 1))
        self.assertAlmostEqual(f["first_mismatch_abs_x2_v"], abs(X2[-1]))
        self.assertAlmostEqual(f["x1_diff_max_v"], 0.01)

    def test_window_excludes_earlier_strobes_and_excursions(self):
        x1b = [1.0] + X1[1:]
        yb = Y[:-1] + [-Y[-1]]
        f = equiv_eval.figures(*waveform(x1b=x1b, yb=yb), VDD, start_s=RST + 4 * T)
        self.assertEqual((f["clocks"], f["matched_clocks"], f["decision_mismatches"]), (6, 5, 1))
        self.assertEqual(f["x1_diff_max_v"], 0)
        for name in equiv_eval.ENVELOPES:
            self.assertEqual(f[f"{name}_envelope_diff_v"], 0, name)

    def test_only_a_trailing_strobe_without_a_read_is_incomplete(self):
        t, c = waveform()
        stop = next(i for i, instant in enumerate(t) if instant > RST + 9 * T + 60e-9)
        f = equiv_eval.figures(t[:stop], {k: v[:stop] for k, v in c.items()}, VDD)
        self.assertEqual(f["clocks"], 9)
        for i, instant in enumerate(t):
            if RST + 2 * T <= instant < RST + 3 * T:
                c["a_p2"][i] = 0
        with self.assertRaisesRegex(ValueError, "phase-2 read"):
            equiv_eval.figures(t, c, VDD)

    def test_differential_excursion_between_strobes_with_equal_node_envelopes(self):
        t, c = waveform()
        sample = next(i for i, instant in enumerate(t) if instant > RST + 100e-9)
        for k in equiv_eval.INTEGRATORS:
            # Same per-node amplitude, with a common-mode pulse only on the reference.
            for side, n in (("a", 0.2), ("b", -0.2)):
                c[f"{side}_{k}p"][sample] = 1.65 + 0.2
                c[f"{side}_{k}n"][sample] = 1.65 + n
                c[f"{side}_{k}"][sample] = 0.2 - n
        f = equiv_eval.figures(t, c, VDD)
        for n in equiv_eval.NODES:
            self.assertEqual(f[f"{n}_envelope_diff_frac"], 0.0)
        for k, ref in (("x1", 0.25), ("x2", 0.0625)):
            self.assertEqual(f[f"{k}_diff_max_v"], 0)
            self.assertAlmostEqual(f[f"{k}_envelope_diff_frac"], (0.8 - ref) / ref)

    def test_stationary_reference_accepts_only_a_stationary_candidate(self):
        flat = [0.0] * len(X1)
        f = equiv_eval.figures(*waveform(x1a=flat, x1b=[0.125] * len(X1), x2a=flat, x2b=flat), VDD)
        for name in ("x1p", "x1n", "x1"):
            self.assertEqual(f[f"{name}_envelope_diff_frac"], math.inf)
        for name in ("x2p", "x2n", "x2"):
            self.assertEqual(f[f"{name}_envelope_diff_frac"], 0)

    def ramp_at_strobes(self, t, c, clocks, start_v, end_v, ramp_s=2e-9):
        """The reference's x2 is ``start_v`` from 6 ns before the strobe of each
        clock in ``clocks`` and ramps linearly to ``end_v`` over ``ramp_s`` from
        the strobe, then holds."""
        for k in clocks:
            t0 = RST + k * T + 8e-9
            for i, instant in enumerate(t):
                if t0 - 6e-9 <= instant < RST + (k + 1) * T + 8e-9:
                    into = instant - t0
                    c["a_x2"][i] = start_v + (end_v - start_v) * min(into / ramp_s, 1.0) if into > 0 else start_v

    def test_offset_labels(self):
        self.assertEqual([equiv_eval.offset_label(d) for d in equiv_eval.STROBE_OFFSETS_S],
                         ["m4ns", "m2ns", "m1ns", "0ns", "p1ns", "p2ns", "p4ns", "p8ns"])

    def test_errors_are_counted_against_x2_at_each_strobe_offset(self):
        # clocks 1 and 5 decide -1 where x2 is +30 mV at the crossing and
        # reaches -30 mV 2 ns later: wrong at and before the crossing, inside
        # the trip region 1 ns after it, right from 2 ns on
        t, c = waveform()
        self.ramp_at_strobes(t, c, (1, 5), 0.03, -0.03)
        f = equiv_eval.figures(t, c, VDD)
        for label in ("m4ns", "m2ns", "m1ns", "0ns"):
            self.assertEqual(f[f"ref_errors_at_{label}"], 2, label)
        for label in ("p1ns", "p2ns", "p4ns", "p8ns"):
            self.assertEqual(f[f"ref_errors_at_{label}"], 0, label)
        self.assertEqual(f["ref_decision_errors"], 2)  # x2 one nanosecond before the crossing
        self.assertAlmostEqual(f["ref_error_max_abs_x2_v"], 0.03)
        self.assertAlmostEqual(f["ref_x2_move_max_v"], 0.06)
        self.assertEqual(f["fast_x2_move_max_v"], 0.0)

    def test_the_default_offset_is_the_state_sample(self):
        trip = equiv_eval.TRIP_V
        x2 = [0.0, trip, 0.02, -0.02] * 30
        stuck = [-1] * 120
        f = equiv_eval.figures(*waveform(X1 * 12, x2, stuck, X1 * 12, x2, stuck), VDD)
        self.assertEqual(f["ref_errors_at_m1ns"], f["ref_decision_errors"])
        for label in ("m4ns", "m2ns", "0ns", "p1ns", "p2ns", "p4ns", "p8ns"):
            self.assertEqual(f[f"ref_errors_at_{label}"], f["ref_decision_errors"], label)  # x2 is held
        self.assertEqual(f["ref_x2_move_max_v"], 0.0)

    def test_input_common_mode_at_the_strobe_of_each_deck(self):
        t, c = waveform()
        first = RST + 2 * T + 8e-9
        for i, instant in enumerate(t):
            if first - 0.06e-9 <= instant <= first:
                c["a_x2p"][i] += 0.1
                c["a_x2n"][i] += 0.1
        f = equiv_eval.figures(t, c, VDD)
        self.assertEqual((f["ref_x2_cm_min_v"], f["ref_x2_cm_max_v"]), (1.65, 1.75))
        self.assertEqual((f["fast_x2_cm_min_v"], f["fast_x2_cm_max_v"]), (1.65, 1.65))
        self.assertEqual((f["ref_tail_before_min_v"], f["ref_tail_before_max_v"]), (1.02, 1.02))
        self.assertEqual((f["fast_tail_before_min_v"], f["fast_tail_before_max_v"]), (1.01, 1.01))

    def test_bench_waveform_must_cover_the_entire_interval_from_reset(self):
        x1, x2, y = X1 * 12, X2 * 12, Y * 12
        t, c = waveform(x1, x2, y, x1, x2, y)
        wf = {"variables": [{"name": "time"}] + [{"name": f"v({n})"} for n in c],
              "points": [[t[i]] + [c[n][i] for n in c] for i in range(len(t))]}
        self.assertEqual(equiv_eval.evaluate(wf, VDD)["clocks"], 120)
        # All 120 phase-2 reads exist but the end of the envelope window is missing.
        wf["points"] = [row for row in wf["points"] if row[0] < RST + 120 * T - 10e-9]
        with self.assertRaisesRegex(ValueError, "full 120-clock interval"):
            equiv_eval.evaluate(wf, VDD)

    def half_wave(self):
        """Identical decks over the tone's first half-wave as a klt waveform, with a
        differential and common-mode excursion on the fast deck between two strobes."""
        clocks = equiv_eval.HALF_WAVE_CLOCKS
        x1, x2, y = [(seq * (clocks // len(seq) + 1))[:clocks] for seq in (X1, X2, Y)]
        t, c = waveform(x1, x2, y, x1, x2, y, dense=True)
        for i, instant in enumerate(t):
            if RST + 2 * T + 8e-9 + 121e-9 <= instant < RST + 2 * T + 8e-9 + 125.5e-9:
                c["b_x1p"][i], c["b_x1n"][i], c["b_x1"][i] = 2.15, 1.35, 0.8
        return {"variables": [{"name": "time"}] + [{"name": f"v({n})"} for n in c],
                "points": [[t[i]] + [c[n][i] for n in c] for i in range(len(t))]}

    def test_half_wave_is_one_half_of_the_1khz_tone(self):
        self.assertAlmostEqual(equiv_eval.HALF_WAVE_CLOCKS * equiv_eval.PERIOD_S, 500e-6, places=12)
        # every vector the comparison reads leaves the fleet, and nothing else does: the
        # input-pair drains beside each tail node stay on the worker
        needed = {f"{side}_{n}" for side in "ab" for n in ("p1", "p2", "q", "x1", "x2", "x1p", "x1n", "x2p", "x2n")}
        self.assertEqual({v[2:-1] for v in equiv_eval.WAVEFORM_VECTORS}, needed | set(equiv_eval.TAIL.values()))
        self.assertEqual(len(equiv_eval.WAVEFORM_VECTORS), len(needed) + len(equiv_eval.TAIL))
        for drain in ("mn", "mp", "on", "op"):
            self.assertNotIn(f"v(xref.xxcmp.{drain})", equiv_eval.WAVEFORM_VECTORS)

    def test_the_half_wave_window_is_required_when_asked_for(self):
        wf = self.half_wave()
        full = equiv_eval.evaluate(wf, VDD, clocks=equiv_eval.HALF_WAVE_CLOCKS)
        self.assertEqual((full["clocks"], full["matched_clocks"]), (2048, 2048))
        self.assertEqual(equiv_eval.evaluate(wf, VDD)["clocks"], 2048)
        x1, x2, y = X1 * 12, X2 * 12, Y * 12
        t, c = waveform(x1, x2, y, x1, x2, y)
        bench = {"variables": [{"name": "time"}] + [{"name": f"v({n})"} for n in c],
                 "points": [[t[i]] + [c[n][i] for n in c] for i in range(len(t))]}
        with self.assertRaisesRegex(ValueError, "full 2048-clock interval"):
            equiv_eval.evaluate(bench, VDD, clocks=equiv_eval.HALF_WAVE_CLOCKS)

    def test_a_capture_decimated_by_two_compares_the_same_states_and_envelopes(self):
        wf = self.half_wave()
        full = equiv_eval.evaluate(wf, VDD, clocks=equiv_eval.HALF_WAVE_CLOCKS)
        self.assertGreater(full["x1_envelope_diff_frac"], 0.1)
        keep = list(range(0, len(wf["points"]), equiv_eval.WAVEFORM_DECIMATE))
        if keep[-1] != len(wf["points"]) - 1:
            keep.append(len(wf["points"]) - 1)
        thin = equiv_eval.evaluate(dict(wf, points=[wf["points"][i] for i in keep]), VDD,
                                   clocks=equiv_eval.HALF_WAVE_CLOCKS)
        for k in ("clocks", "matched_clocks", "decision_mismatches", "x1_diff_max_v", "x2_diff_max_v",
                  "first_mismatch_abs_x2_v", "ref_decision_errors", "fast_decision_errors",
                  "strobe_lag_min_s", "strobe_lag_max_s"):
            self.assertEqual(thin[k], full[k], k)
        for name in equiv_eval.ENVELOPES:
            self.assertEqual(thin[f"{name}_envelope_diff_v"], full[f"{name}_envelope_diff_v"], name)
            self.assertEqual(thin[f"{name}_envelope_diff_frac"], full[f"{name}_envelope_diff_frac"], name)


if __name__ == "__main__":
    unittest.main()
