"""Non-overlap deadtime extraction from sampled clock-phase waveforms.

A switch clock is *active* when its switch is on: a true phase (``phi1``) is
active while ``v >= threshold * VDD``; a complement (``phi1b``, the PMOS gate
of the same switch) is active while ``v <= (1 - threshold) * VDD``.  Deadtime
is the time from the last instant one side of the two-phase system stops being
active to the first instant the other side starts.  A negative value is an
overlap.

The default threshold, 0.2, is stricter than the usual 50 % reading: it asks
for both switches to be close to off, and can only give a shorter deadtime.

Standard library only.
"""

from __future__ import annotations

from bisect import bisect_right


def crossings(time, values, level):
    """Return ``[(t, rising)]`` for every crossing of ``level``, interpolated."""
    out = []
    for i in range(1, len(time)):
        a, b = values[i - 1] - level, values[i] - level
        if (a < 0) != (b < 0):
            out.append((time[i - 1] + (time[i] - time[i - 1]) * a / (a - b), b >= 0))
    return out


def interpolate(time, values, t):
    """Value at ``t``, linear between the two samples that bracket it.

    Raises ``ValueError`` unless ``time[0] <= t < time[-1]``.
    """
    i = bisect_right(time, t)
    if not 0 < i < len(time):
        raise ValueError(f"time {t} outside the record")
    frac = (t - time[i - 1]) / (time[i] - time[i - 1])
    return values[i - 1] + frac * (values[i] - values[i - 1])


def active_intervals(time, values, vdd, threshold=0.2, complement=False):
    """Intervals ``(start, stop)`` during which the switch is on.

    An interval already open at the first sample starts at ``-inf``; one still
    open at the last sample stops at ``+inf``.
    """
    if len(time) != len(values) or len(time) < 2:
        raise ValueError("time and values must have equal length >= 2")
    v = [vdd - x for x in values] if complement else list(values)
    level = threshold * vdd
    start = float("-inf") if v[0] >= level else None
    out = []
    for t, rising in crossings(time, v, level):
        if rising:
            start = t
        elif start is not None:
            out.append((start, t))
            start = None
    if start is not None:
        out.append((start, float("inf")))
    return out


def deadtime(a, b):
    """Smallest separation between any interval of ``a`` and any of ``b``.

    ``a`` and ``b`` come from :func:`active_intervals`.  The result is negative
    (minus the longest overlap) if the two are ever active together.  Raises
    ``ValueError`` when either never switches, so a dead clock cannot pass as
    infinitely non-overlapping.
    """
    for name, ivs in (("a", a), ("b", b)):
        if not any(s != float("-inf") or e != float("inf") for s, e in ivs):
            raise ValueError(f"phase {name} has no edge in the record")
    return min(max(s2 - e1, s1 - e2) for s1, e1 in a for s2, e2 in b)


def edge_lag(time, early, late, vdd, threshold=0.5):
    """Smallest delay from a falling edge of ``early`` to the next of ``late``.

    Used for bottom-plate sampling: ``phi1`` must open before ``phi1d``.
    """
    level = threshold * vdd
    first = [t for t, up in crossings(time, early, level) if not up]
    second = [t for t, up in crossings(time, late, level) if not up]
    lags = []
    for t in first:
        near = [u - t for u in second if abs(u - t) < (time[-1] - time[0]) / 8]
        if near:
            lags.append(min(near, key=abs))
    if not lags:
        raise ValueError("no paired falling edges")
    return min(lags)
