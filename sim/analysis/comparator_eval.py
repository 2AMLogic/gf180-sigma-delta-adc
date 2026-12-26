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

A read is decision 0 at or below 0.1 VDD and decision 1 at or above 0.9 VDD
(the levels the ``comparator`` request asks for); anything between is
unresolved and counted in ``unresolved``.

For each direction and each DUT this reduction brackets the trip point by the
last tested level that kept the prior decision (``hold``) and the first that
changed it (``reverse``).  ``transitions`` counts every change of decision along
the sweep, from the prior on, and ``last_change_v`` is the level of the last
one.  A direction has one threshold only if it changes at most once; with more,
the threshold is ambiguous.  A direction with an unresolved ``trip`` read or a
prior that was not set has no bracket at all.

Both brackets give an interval for the offset and the hysteresis.  A bound
that needs an endpoint outside the tested levels, an ambiguous threshold or an
invalid direction is ``None``: the sweep limit is never put in its place.
``trip_error_max_v`` and ``repeat_error_max_v`` are the largest levels at which
a resolved decision disagrees with the sign of the input, so a decision that
stays wrong out to the end of the range is reported as 10 mV, not as a missing
value.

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
LOW_V, HIGH_V = 0.1, 0.9  # q as a ratio of VDD: a resolved 0 and a resolved 1
STROBE = ("strobe_a_rise_s", "strobe_b_lag_s", "strobe_b_rise_s", "strobe_b_high_s")


def resolved_bit(voltage, vdd=1.0):
    """Return the binary value of a resolved output, or None between the rails."""
    if voltage <= LOW_V * vdd:
        return 0
    if voltage >= HIGH_V * vdd:
        return 1
    return None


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


class MissingObservation(ValueError):
    """A required trip-bench observation has no value."""


def _observed(measurements, name):
    value = measurements.get(name)
    if value is None:
        raise MissingObservation(f"no value for {name}")
    return value


def _decisions(measurements, dut, direction, read):
    """Decisions in trial order; ``None`` where ``q`` is between the valid levels."""
    return [resolved_bit(_observed(measurements, measurement_name(dut, direction, read, level)))
            for level in trial_levels(direction)]


def _error_max(levels, decisions):
    """The largest level whose resolved decision disagrees with the sign of the input."""
    return max((abs(level) for level, decision in zip(levels, decisions)
                if level != 0 and decision is not None and decision != (1 if level > 0 else 0)), default=0.0)


def _changes(levels, decisions, prior):
    """The levels at which the resolved decision changes, from ``prior`` on."""
    out, last = [], prior
    for level, decision in zip(levels, decisions):
        if decision is not None and decision != last:
            out.append(level)
            last = decision
    return out


def direction_figures(measurements, dut, direction):
    """Bracket, transitions, invalid reads and error extents of one DUT and direction."""
    prior = prior_decision(direction)
    levels = trial_levels(direction)
    reads = {read: _decisions(measurements, dut, direction, read) for read in READS}
    failures = sum(q != prior for q in reads["prior"])
    valid = not failures and None not in reads["trip"]
    hold, reverse = bracket(levels, reads["trip"], prior) if valid else (None, None)
    changes = _changes(levels, reads["trip"], prior)
    return {
        f"{dut}_{direction}_hold_v": hold,
        f"{dut}_{direction}_reverse_v": reverse,
        f"{dut}_{direction}_last_change_v": changes[-1] if valid and changes else None,
        f"{dut}_{direction}_transitions": len(changes),
        f"{dut}_{direction}_prior_failures": failures,
        f"{dut}_{direction}_unresolved": sum(q is None for read in READS for q in reads[read]),
        f"{dut}_{direction}_trip_error_max_v": _error_max(levels, reads["trip"]),
        f"{dut}_{direction}_repeat_error_max_v": _error_max(levels, reads["repeat"]),
        f"{dut}_{direction}_repeat_reverts": sum(None not in (a, b) and a != b
                                                 for a, b in zip(reads["trip"], reads["repeat"])),
    }


def _bound(a, b, combine):
    """``combine(a, b)``, or ``None`` when either endpoint is unknown."""
    return None if a is None or b is None else combine(a, b)


def dut_figures(measurements, dut):
    """Both directions of one DUT, and the offset and hysteresis bounds they give."""
    up = direction_figures(measurements, dut, "up")
    dn = direction_figures(measurements, dut, "dn")
    # (low, high) of each trip point; None where no tested level bounds it
    intervals, open_sides = [], 0
    for direction, figures, sides in (("up", up, ("hold", "reverse")), ("dn", dn, ("reverse", "hold"))):
        interval = tuple(figures[f"{dut}_{direction}_{side}_v"] for side in sides)
        # an invalid direction has neither side: that is not an open range
        if interval != (None, None):
            open_sides += interval.count(None)
        if figures[f"{dut}_{direction}_transitions"] > 1:
            interval = (None, None)  # ambiguous threshold
        intervals.append(interval)
    (up_lo, up_hi), (dn_lo, dn_hi) = intervals
    figures = {**up, **dn}
    figures.update({
        f"{dut}_offset_lo_v": _bound(up_lo, dn_lo, lambda u, d: (u + d) / 2),
        f"{dut}_offset_hi_v": _bound(up_hi, dn_hi, lambda u, d: (u + d) / 2),
        f"{dut}_hysteresis_lo_v": _bound(up_lo, dn_hi, lambda u, d: u - d),
        f"{dut}_hysteresis_hi_v": _bound(up_hi, dn_lo, lambda u, d: u - d),
        f"{dut}_open_sides": open_sides,
    })
    return figures


def evaluate(measurements):
    """Figures of one corner from its per-trial decisions and strobe timings."""
    out = {name: _observed(measurements, name) for name in STROBE}
    for dut in DUTS:
        out.update(dut_figures(measurements, dut))
    return out
