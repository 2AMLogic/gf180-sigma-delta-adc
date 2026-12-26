"""Comparator trip-region brackets from the per-trial decisions of ``comparator_trip.spice``.

``comparator.spice`` ramps its input and reads the first crossing of each
direction, so it reports offset and hysteresis only where both crossings lie
inside its +-2 mV ramp.  The StrongARM's trip point also moves with the
previous decision and with the charge its tail node keeps from the previous
input, so ``comparator_trip.spice`` (``sim/comparator/trip_bench.py``) measures
that directly.  Each trial drives two overdrive cycles, then two cycles at one
test level, and reads ``q`` three times: after the overdrive (the prior), after
the first test cycle (the decision from that prior) and after the second (the
decision from a same-input prior).  ``up`` trials start from decision 0 and step
the level from -10 mV to +10 mV; ``dn`` trials start from decision 1 and step
the other way.

For each direction and each DUT this reduction brackets the trip point by the
last tested level that kept the prior decision (``hold``) and the first that
changed it (``reverse``).  A side is ``None`` when it lies outside the tested
levels: the trip point is then bounded by the end of the range, or the
comparator changed its decision at the first level it was asked about.  Both
brackets give an interval for the offset and the hysteresis; an open side
widens the interval to the end of the range.  ``trip_error_max_v`` and
``repeat_error_max_v`` are the largest levels at which a decision disagrees
with the sign of the input, so a decision that stays wrong out to the end of
the range is reported as 10 mV, not as a missing value.

Standard library only.
"""

from __future__ import annotations

LEVELS_V = tuple(round(-10e-3 + 0.5e-3 * i, 6) for i in range(41))
DUTS = ("a", "b")
# (name, prior decision): up trials start at q = 0 and step up from -10 mV,
# dn trials start at q = 1 and step down from +10 mV
DIRECTIONS = (("up", 0), ("dn", 1))
READS = ("prior", "trip", "repeat")
TRIAL_CYCLES = 4  # two overdrive cycles, then two at the test level
DECISION_V = 0.5  # q, as a ratio of VDD, above this is decision 1
STROBE = ("strobe_a_rise_s", "strobe_b_lag_s", "strobe_b_rise_s", "strobe_b_high_s")


def level_label(level_v):
    """``m100`` at -10 mV, ``p000`` at zero, ``p005`` at +0.5 mV."""
    return f"{'m' if level_v < 0 else 'p'}{round(abs(level_v) * 1e4):03d}"


def measurement_name(dut, direction, read, level_v):
    """The klt measurement that reads ``q`` of ``dut`` after ``read`` at ``level_v``."""
    return f"{dut}_{direction}{READS.index(read)}_{level_label(level_v)}"


def prior_decision(direction):
    """The decision the overdrive cycles of ``direction`` set."""
    return dict(DIRECTIONS)[direction]


def trial_levels(direction):
    """Test levels of one direction in trial order."""
    return LEVELS_V if prior_decision(direction) == 0 else LEVELS_V[::-1]


def trial_start(direction, index):
    """The first of the four cycles of trial ``index`` of ``direction``."""
    return ([d[0] for d in DIRECTIONS].index(direction) * len(LEVELS_V) + index) * TRIAL_CYCLES


def bracket(levels, decisions, prior):
    """``(hold, reverse)`` around the first decision that differs from ``prior``.

    ``levels`` and ``decisions`` are in trial order.  ``hold`` is the last level
    before the change that kept ``prior`` and ``reverse`` the level of the
    change; either is ``None`` when that side is outside the tested levels.
    """
    hold = None
    for level, decision in zip(levels, decisions):
        if decision != prior:
            return hold, level
        hold = level
    return hold, None


def _decisions(measurements, dut, direction, read):
    out = []
    for level in trial_levels(direction):
        value = measurements.get(measurement_name(dut, direction, read, level))
        if value is None:
            raise ValueError(f"no {read} decision of {dut} at {level * 1e3:g} mV ({direction})")
        out.append(1 if value > DECISION_V else 0)
    return out


def _error_max(levels, decisions):
    """The largest level whose decision disagrees with the sign of the input."""
    return max((abs(level) for level, decision in zip(levels, decisions)
                if level != 0 and decision != (1 if level > 0 else 0)), default=0.0)


def direction_figures(measurements, dut, direction):
    """Bracket, prior failures and error extents of one DUT and direction."""
    prior = prior_decision(direction)
    levels = trial_levels(direction)
    reads = {read: _decisions(measurements, dut, direction, read) for read in READS}
    hold, reverse = bracket(levels, reads["trip"], prior)
    return {
        f"{dut}_{direction}_hold_v": hold,
        f"{dut}_{direction}_reverse_v": reverse,
        f"{dut}_{direction}_prior_failures": sum(q != prior for q in reads["prior"]),
        f"{dut}_{direction}_trip_error_max_v": _error_max(levels, reads["trip"]),
        f"{dut}_{direction}_repeat_error_max_v": _error_max(levels, reads["repeat"]),
        f"{dut}_{direction}_repeat_reverts": sum(a != b for a, b in zip(reads["trip"], reads["repeat"])),
    }


def dut_figures(measurements, dut):
    """Both directions of one DUT, and the offset and hysteresis intervals they bound."""
    up = direction_figures(measurements, dut, "up")
    dn = direction_figures(measurements, dut, "dn")
    low, high = LEVELS_V[0], LEVELS_V[-1]
    up_hold, up_reverse = up[f"{dut}_up_hold_v"], up[f"{dut}_up_reverse_v"]
    dn_reverse, dn_hold = dn[f"{dut}_dn_reverse_v"], dn[f"{dut}_dn_hold_v"]
    # the interval holding each trip point; an open side reaches the end of the range
    up_interval = (up_hold if up_hold is not None else low, up_reverse if up_reverse is not None else high)
    dn_interval = (dn_reverse if dn_reverse is not None else low, dn_hold if dn_hold is not None else high)
    figures = {**up, **dn}
    figures.update({
        f"{dut}_offset_lo_v": (up_interval[0] + dn_interval[0]) / 2,
        f"{dut}_offset_hi_v": (up_interval[1] + dn_interval[1]) / 2,
        f"{dut}_hysteresis_lo_v": up_interval[0] - dn_interval[1],
        f"{dut}_hysteresis_hi_v": up_interval[1] - dn_interval[0],
        f"{dut}_open_sides": sum(x is None for x in (up_hold, up_reverse, dn_reverse, dn_hold)),
    })
    return figures


def evaluate(measurements):
    """Figures of one corner from its per-trial decisions and strobe timings."""
    out = {}
    for dut in DUTS:
        out.update(dut_figures(measurements, dut))
    out.update({name: measurements.get(name) for name in STROBE})
    return out
