"""Reduce one integrator settling waveform (``ota_settle.spice``) to its figures.

The record ends with one integrate phase that is stretched far beyond half a
clock.  Its final value is the settled reference; the value at the instant the
summing-node switch ``phi2`` would have started to open on the running clock
is the value the integrator really keeps.  The hold-phase error compares the
end of the following ``phi1`` with the value at the end of that integrate phase.
"""

from __future__ import annotations

from deadtime import crossings, interpolate
from waveform import columns

IDEAL_STEP_V = -0.225
GUARD_S = 1e-9  # the complements switch slightly before the true phases


def _falls(time, values, level):
    return [t for t, rising in crossings(time, values, level) if not rising]


def evaluate(waveform, vdd, *, ideal_step_v=IDEAL_STEP_V):
    time, col = columns(waveform, ("d", "ocm", "clk", "p2", "p1"))
    d, ocm = col["d"], col["ocm"]
    half = vdd / 2
    clk = _falls(time, col["clk"], half)
    p2 = [t - GUARD_S for t in _falls(time, col["p2"], 0.9 * vdd)]
    # phases are read where they leave the rail (0.9 VDD): nothing has switched
    # yet, so no injection glitch is read as settling error
    p1 = [t - GUARD_S for t in _falls(time, col["p1"], 0.9 * vdd)]
    last, prev = clk[-1], clk[-2]
    keep_prev = next(t for t in p2 if t > prev)
    nominal = last + (keep_prev - prev)
    hold_end = next(t for t in p1 if t > last - 2e-9)
    settled = interpolate(time, d, time[-1] - 1e-9)
    before = interpolate(time, d, keep_prev)
    step = settled - before
    if abs(step) < 0.01:
        raise ValueError("no integration step in the stretched phase")
    return {
        "settle_err_int_pct": 100 * (interpolate(time, d, nominal) - settled) / abs(step),
        "hold_err_pct": 100 * (interpolate(time, d, hold_end) - before) / abs(step),
        "step_v": step,
        "step_ratio": step / ideal_step_v,
        "ocm_err_mv": 1e3 * (interpolate(time, ocm, nominal) - 1.65),
        "vod_end_v": settled,
        "tau_window_ns": 1e9 * (nominal - last),
    }
