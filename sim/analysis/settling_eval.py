"""Reduce one integrator settling waveform (``ota_settle.spice``) to its figures.

The record ends with one integrate phase that is stretched far beyond half a
clock.  Its final value is the settled reference; the value at the instant the
summing-node switch ``phi2`` would have started to open on the running clock
is the value the integrator really keeps.  The hold-phase error compares the
end of the following ``phi1`` with the value at the end of that integrate phase.
"""

from __future__ import annotations

from bisect import bisect_right

from deadtime import crossings

IDEAL_STEP_V = -0.225
GUARD_S = 1e-9  # the complements switch slightly before the true phases



def _at(time, values, t):
    i = bisect_right(time, t)
    if not 0 < i < len(time):
        raise ValueError(f"time {t} outside the record")
    frac = (t - time[i - 1]) / (time[i] - time[i - 1])
    return values[i - 1] + frac * (values[i] - values[i - 1])


def _falls(time, values, level):
    return [t for t, rising in crossings(time, values, level) if not rising]


def evaluate(waveform, vdd):
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    time, d, ocm = cols[0], cols[names.index("v(d)")], cols[names.index("v(ocm)")]
    half = vdd / 2
    clk = _falls(time, cols[names.index("v(clk)")], half)
    p2 = [t - GUARD_S for t in _falls(time, cols[names.index("v(p2)")], 0.9 * vdd)]
    # phases are read where they leave the rail (0.9 VDD): nothing has switched
    # yet, so no injection glitch is read as settling error
    p1 = [t - GUARD_S for t in _falls(time, cols[names.index("v(p1)")], 0.9 * vdd)]
    last, prev = clk[-1], clk[-2]
    keep_prev = next(t for t in p2 if t > prev)
    nominal = last + (keep_prev - prev)
    hold_end = next(t for t in p1 if t > last - 2e-9)
    settled = _at(time, d, time[-1] - 1e-9)
    before = _at(time, d, keep_prev)
    step = settled - before
    if abs(step) < 0.01:
        raise ValueError("no integration step in the stretched phase")
    return {
        "settle_err_int_pct": 100 * (_at(time, d, nominal) - settled) / abs(step),
        "hold_err_pct": 100 * (_at(time, d, hold_end) - before) / abs(step),
        "step_v": step,
        "step_ratio": step / IDEAL_STEP_V,
        "ocm_err_mv": 1e3 * (_at(time, ocm, nominal) - 1.65),
        "vod_end_v": settled,
        "tau_window_ns": 1e9 * (nominal - last),
    }
