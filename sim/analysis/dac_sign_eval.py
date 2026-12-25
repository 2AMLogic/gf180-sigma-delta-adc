"""Reduce one closed-loop DAC step waveform (``dac_sign.spice``) to its figures.

The bench holds the input at zero, so each integrate phase moves the first
integrator by ``-y*2/16`` V and the second, after removing the forward term
``(3/32)*x1``, by ``-y*2/64`` V (DR-0001; spec row 3.6 fixes the sign).  The
states are read where ``phi1`` leaves the rail going up, when both have held
since the previous integrate phase.  ``y`` is the comparator output read where
``phi2`` leaves the rail, after the decision and before the charge transfer.

The step ratios are the measured step over the ideal one: positive means the
sign of row 3.6, and the ratio is the gain of that step.
"""

from __future__ import annotations

from deadtime import crossings

FIRST_CLOCK_S = 9.9e-6  # the integrator reset is released at 9.79 us
GUARD_S = 1e-9
STEP1_V = 2.0 / 16
STEP2_V = 2.0 / 64
C1 = 3.0 / 32


def _at(time, values, t):
    for i in range(1, len(time)):
        if time[i] >= t:
            frac = (t - time[i - 1]) / (time[i] - time[i - 1])
            return values[i - 1] + frac * (values[i] - values[i - 1])
    raise ValueError(f"time {t} outside the record")


def _rises(time, values, level):
    return [t for t, rising in crossings(time, values, level) if rising]


def figures(states, bits):
    """Figures from ``states`` = ``[(x1, x2), ...]`` at successive ``phi1``
    starts and ``bits`` = the ``y`` (+1/-1) applied between each pair.

    Raises ``ValueError`` unless both DAC values occur, so a stuck comparator
    cannot pass on one polarity.
    """
    if len(bits) != len(states) - 1:
        raise ValueError("need one bit per state step")
    if set(bits) != {1, -1}:
        raise ValueError("both DAC values must occur")
    r1, r2, decisions = [], [], 0
    for (a1, a2), (b1, b2), y in zip(states, states[1:], bits):
        r1.append((b1 - a1) / (-y * STEP1_V))
        r2.append((b2 - a2 - C1 * a1) / (-y * STEP2_V))
        # a state within 1 mV of zero is inside the comparator trip region
        if abs(a2) > 1e-3 and (a2 >= 0) != (y == 1):
            decisions += 1
    return {
        "x1_step_ratio_min": min(r1),
        "x1_step_ratio_max": max(r1),
        "x2_step_ratio_min": min(r2),
        "x2_step_ratio_max": max(r2),
        "decision_errors": decisions,
        "steps_y_pos": bits.count(1),
        "steps_y_neg": bits.count(-1),
    }


def evaluate(waveform, vdd):
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    time = cols[0]
    col = {n: cols[names.index(f"v({n})")] for n in ("q", "x1", "x2", "p1", "p2")}
    starts = [t - GUARD_S for t in _rises(time, col["p1"], 0.1 * vdd) if t > FIRST_CLOCK_S]
    reads = [t - GUARD_S for t in _rises(time, col["p2"], 0.1 * vdd) if t > FIRST_CLOCK_S]
    states = [(_at(time, col["x1"], t), _at(time, col["x2"], t)) for t in starts]
    bits = []
    for start, stop in zip(starts, starts[1:]):
        read = next(t for t in reads if start < t < stop)
        bits.append(1 if _at(time, col["q"], read) > vdd / 2 else -1)
    return figures(states, bits)
