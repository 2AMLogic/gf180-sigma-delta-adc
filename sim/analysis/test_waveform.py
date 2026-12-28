"""``columns`` reads a klt sim waveform by node name, and the three benches that
read through it reduce a synthetic record to known figures.

The expected figures were recorded from the evaluators at ``9ae5698``, before
their column extraction was shared (#54); the records are built here, so the
test depends on no archived SPICE run.
"""

import math
import unittest

import clkgen_eval
import dac_sign_eval
import settling_eval
from dac_sign_eval import C1, STEP1_V, STEP2_V
from settling_eval import IDEAL_STEP_V
from waveform import columns

VDD = 3.3
NS = 1e-9


def record(time, series):
    """A klt sim waveform JSON: ``time`` first, then ``v(<node>)`` for each series."""
    nodes = list(series)
    return {"variables": [{"name": "time"}, *[{"name": f"v({n})"} for n in nodes]],
            "points": [[t, *[series[n][i] for n in nodes]] for i, t in enumerate(time)]}


def trapezoid(time, intervals, ramp=1.0, period=None, vdd=VDD):
    """``vdd`` times the unit trapezoids rising at ``on`` and falling at ``off`` ns,
    each edge over ``ramp`` ns, once or every ``period`` ns; ``off=inf`` never falls."""
    out = []
    for t in time:
        u = t / NS if period is None else (t / NS) % period
        v = 0.0
        for on, off in intervals:
            v += max(0.0, min(1.0, (u - on) / ramp, (off + ramp - u) / ramp))
        out.append(vdd * v)
    return out


def stairs(time, changes, ramp=1.0):
    """A series holding each level of ``changes`` = ``[(t_ns, level), ...]`` and
    ramping to the next over ``ramp`` ns; the first entry fixes the start level."""
    out = []
    for t in time:
        u, v = t / NS, changes[0][1]
        for t_change, level in changes[1:]:
            if u < t_change:
                break
            if u < t_change + ramp:
                v += (level - v) * (u - t_change) / ramp
                break
            v = level
        out.append(v)
    return out


def clkgen_waveform(periods=10, step=0.1):
    """The eight phases at a 100 ns period: each delayed phase closes and opens
    2 ns after its true phase, and each complement is the inverse of its phase."""
    time = [i * step * NS for i in range(round(periods * 100 / step) + 1)]
    series = {}
    for p, (on, off) in {"phi1": (10.0, 40.0), "phi2": (50.0, 90.0)}.items():
        series[p] = trapezoid(time, [(on, off)], period=100.0)
        series[p + "d"] = trapezoid(time, [(on + 2.0, off + 2.0)], period=100.0)
        series[p + "b"] = [VDD - v for v in series[p]]
        series[p + "db"] = [VDD - v for v in series[p + "d"]]
    return record(time, series)


SETTLE_INTEGRATE = ((120.0, 210.0), (320.0, 410.0), (520.0, 610.0), (720.0, math.inf))
SETTLE_TAU_NS = 20.0
SETTLE_DROOP_V = 1e-3


def settling_waveform(end=2000.0, step=0.1):
    """Four 200 ns clocks, then ``clk`` stays low: ``p1`` is high from 20 ns after
    each rise to 10 ns after each fall; ``p2`` from 20 ns after each fall to 10 ns
    after the next rise, and to the end after the last.  Each integrate phase moves
    ``v(d)`` by ``IDEAL_STEP_V`` with a 20 ns time constant; each hold droops 1 mV."""
    time = [i * step * NS for i in range(round(end / step) + 1)]
    d = []
    for t in time:
        u, v = t / NS, 0.0
        for k, (t0, t1) in enumerate(SETTLE_INTEGRATE):
            if u <= t0:
                break
            v += IDEAL_STEP_V * (1 - math.exp(-(min(u, t1) - t0) / SETTLE_TAU_NS))
            if u > t1:
                v += SETTLE_DROOP_V * min(1.0, (u - t1) / (SETTLE_INTEGRATE[k + 1][0] - t1))
        d.append(v)
    return record(time, {
        "clk": trapezoid(time, [(0.0, 100.0), (200.0, 300.0), (400.0, 500.0), (600.0, 700.0)]),
        "p1": trapezoid(time, [(20.0, 110.0), (220.0, 310.0), (420.0, 510.0), (620.0, 710.0)]),
        "p2": trapezoid(time, list(SETTLE_INTEGRATE)),
        "d": d, "ocm": [1.658] * len(time)})


def dac_sign_waveform(steps=24, step=0.5):
    """The ideal DR-0001 loop at zero input from 9.9 us: ``p1`` rises every 100 ns
    from 10.01 us and ``p2`` 50 ns later; ``q`` takes its decision 2 ns after each
    ``p1`` rise, and the states move to their next values 1 ns after each ``p2`` rise.
    Returns the record and its bits."""
    first, period, start = 10010.0, 100.0, 9900.0
    time = [(start + i * step) * NS for i in range(round((first + steps * period + 40.0 - start) / step) + 1)]
    states, bits, x1, x2 = [(0.0, 0.0)], [], 0.0, 0.0
    for _ in range(steps):
        y = 1 if x2 >= 0 else -1
        x1, x2 = x1 - y * STEP1_V, x2 + C1 * x1 - y * STEP2_V
        states.append((x1, x2))
        bits.append(y)
    moves = [(first + 51.0 + k * period, s) for k, s in enumerate(states[1:])]
    return record(time, {
        "p1": trapezoid(time, [(first + k * period, first + 35.0 + k * period) for k in range(steps + 1)]),
        "p2": trapezoid(time, [(first + 50.0 + k * period, first + 85.0 + k * period) for k in range(steps)]),
        "q": stairs(time, [(start, 0.0), *[(first + 2.0 + k * period, VDD if y == 1 else 0.0)
                                           for k, y in enumerate(bits)]]),
        "x1": stairs(time, [(start, 0.0), *[(t, s[0]) for t, s in moves]]),
        "x2": stairs(time, [(start, 0.0), *[(t, s[1]) for t, s in moves]])}), bits


class ColumnsTest(unittest.TestCase):
    def setUp(self):
        self.wave = record([0.0, 1e-9, 2e-9], {"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})

    def test_time_is_the_first_column_and_nodes_come_by_name(self):
        time, col = columns(self.wave, ("b", "a"))
        self.assertEqual(time, (0.0, 1e-9, 2e-9))
        self.assertEqual(list(col), ["b", "a"])
        self.assertEqual(col["a"], (1.0, 2.0, 3.0))
        self.assertEqual(col["b"], (4.0, 5.0, 6.0))

    def test_an_unrequested_column_is_ignored(self):
        wave = record([0.0, 1e-9], {"a": [1.0, 2.0], "other": [9.0, 9.0], "b": [4.0, 5.0]})
        self.assertEqual(columns(wave, ("a",)), ((0.0, 1e-9), {"a": (1.0, 2.0)}))

    def test_a_repeated_name_takes_the_first_match(self):
        wave = {"variables": [{"name": "time"}, {"name": "v(a)"}, {"name": "v(a)"}, {"name": "v(b)"}],
                "points": [[0.0, 1.0, 7.0, 4.0], [1e-9, 2.0, 8.0, 5.0]]}
        self.assertEqual(columns(wave, ("a", "b")), ((0.0, 1e-9), {"a": (1.0, 2.0), "b": (4.0, 5.0)}))

    def test_a_missing_name_is_refused_in_order(self):
        with self.assertRaises(ValueError) as caught:
            columns(self.wave, ("b", "zz", "nope"))
        self.assertEqual(str(caught.exception), "'v(zz)' is not in list")

    def test_an_empty_record_is_refused(self):
        with self.assertRaises(IndexError):
            columns(record([], {"a": []}), ("a",))


class BenchFiguresTest(unittest.TestCase):
    def check(self, out, expected):
        self.assertEqual(set(out), set(expected))
        for name, value in expected.items():
            self.assertAlmostEqual(out[name], value, places=12)

    def test_clock_generator(self):
        """phi1d leaves 0.2 VDD at 42.8 ns and phi2 reaches it at 50.2 ns; each true
        phase is 30 ns and 40 ns wide at 50 %; the delayed phases trail by 2 ns."""
        self.check(clkgen_eval.evaluate(clkgen_waveform(), VDD), {
            "deadtime_s": 7.4e-9, "deadtime_50pct_s": 8.0e-9, "bottom_plate_lag_s": 2.0e-9,
            "phi1d_on_s": 30.0e-9, "phi2d_on_s": 40.0e-9})

    def test_settling(self):
        """The stretched phase would leave p2 at 809.1 ns on the running clock, 89.1 ns
        after it closed: 4.45 time constants, so 1.17 % of the step is left."""
        self.check(settling_eval.evaluate(settling_waveform(), VDD), {
            "settle_err_int_pct": 1.1666204469681425, "hold_err_pct": 0.35065085906054616,
            "step_v": -0.22411504775068736, "step_ratio": 0.9960668788919438,
            "ocm_err_mv": 8.0, "vod_end_v": -0.8895014273366865, "tau_window_ns": 108.6})

    def test_dac_sign(self):
        """The ideal loop alternates, so every step ratio is unity and both DAC values occur."""
        self.check(dac_sign_eval.evaluate(dac_sign_waveform()[0], VDD), {
            "x1_step_ratio_min": 1.0, "x1_step_ratio_max": 1.0,
            "x2_step_ratio_min": 1.0, "x2_step_ratio_max": 1.0,
            "decision_errors": 0, "steps_y_pos": 12, "steps_y_neg": 12})


if __name__ == "__main__":
    unittest.main()
