"""Integrator swing of one modulator waveform against spec row 2.9.

Each integrator's differential peak-to-peak envelope, taken symmetrically
(``2 * max|xp - xn|``), is compared with VDD; each output node's symmetric
envelope about VCM (``2 * max|v - VCM|``) with that node's available symmetric
linear range.  Both limits are 70 % (DR-0001 D3).  The linear range is an
input: it has to come from a loaded OTA characterization at the same PVT and
MIM point, which this reduction does not do.

Every sample from ``start_s`` on is graded, so ``start_s`` must be the reset
release (post-reset edge 0), not a later, quieter instant.

``swing_tone.spice`` keeps no waveform: ngspice takes each node's maximum and
minimum over the graded window (``.meas MAX``/``MIN``), and
:func:`from_extrema` grades those.  The two paths give the same figures
(``test_swing.py``).

Standard library only.
"""

from __future__ import annotations

LIMIT = 0.70
VCM_V = 1.65
NODES = ("x1p", "x1n", "x2p", "x2n")
INTEGRATORS = ("x1", "x2")


def from_extrema(extrema, vdd, linear_range_v):
    """Swing fractions from ``{signal: (min_v, max_v)}`` over the graded window.

    ``extrema`` covers :data:`NODES` and :data:`INTEGRATORS` (the differential
    outputs).  ``linear_range_v`` maps each node name to its available
    symmetric per-node range in volts (twice the smaller linear excursion
    from VCM).  Raises ``ValueError`` on a missing extremum, a missing or
    non-positive range, or an empty window (``min > max`` cannot happen, so
    an empty record arrives as ``None``).
    """
    out = {}
    for n in NODES:
        lo, hi = extrema.get(n, (None, None))
        if lo is None or hi is None:
            raise ValueError(f"no extremum for node {n}")
        available = linear_range_v.get(n)
        if available is None or not available > 0:
            raise ValueError(f"no linear range for node {n}")
        out[f"{n}_min_v"] = lo
        out[f"{n}_max_v"] = hi
        out[f"{n}_range_frac"] = 2 * max(abs(lo - VCM_V), abs(hi - VCM_V)) / available
    for k in INTEGRATORS:
        lo, hi = extrema.get(k, (None, None))
        if lo is None or hi is None:
            raise ValueError(f"no extremum for {k}")
        out[f"{k}_min_v"] = lo
        out[f"{k}_max_v"] = hi
        out[f"{k}_vdd_frac"] = 2 * max(abs(lo), abs(hi)) / vdd
    out["failed"] = sorted(n for n, v in out.items() if n.endswith("_frac") and v > LIMIT)
    return out


def evaluate(waveform, vdd, linear_range_v, start_s):
    """Swing fractions of one waveform.

    ``linear_range_v`` maps each node name to its available symmetric per-node
    range in volts (twice the smaller linear excursion from VCM).  Raises
    ``ValueError`` on a missing or non-positive range or an empty record.
    """
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    keep = [i for i, t in enumerate(cols[0]) if t >= start_s]
    if not keep:
        raise ValueError("no samples after the reset release")
    extrema = {}
    for n in NODES:
        v = [cols[names.index(f"v({n})")][i] for i in keep]
        extrema[n] = (min(v), max(v))
    for k in INTEGRATORS:
        p = [cols[names.index(f"v({k}p)")][i] for i in keep]
        m = [cols[names.index(f"v({k}n)")][i] for i in keep]
        d = [a - b for a, b in zip(p, m)]
        extrema[k] = (min(d), max(d))
    return from_extrema(extrema, vdd, linear_range_v)
