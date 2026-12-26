"""Loaded OTA linear range from the forced-output gains of ``ota_range.spice``.

The bench holds the OTA at a row of DC differential output levels and measures
its open-loop differential gain at each.  An output node stays linear as long
as the gain at its level is within ``DROP_DB`` of the gain at zero output; the
boundary is interpolated where the gain crosses that limit.  The per-node
symmetric linear range about VCM (in Vpp) is the smaller boundary level: a
differential level ``d`` moves each node ``d/2`` from VCM, and the range is
twice that excursion.  ``swing_eval`` compares each node's envelope with it.

Which gain drop counts as the end of the linear range is a choice of this
reduction, not a ratified definition; ``edges`` reports two, and ``evaluate``
uses the larger drop.  The gain at every level stays in the report.

Standard library only.
"""

from __future__ import annotations

import re

DROP_DB = 6.0
ALT_DROP_DB = 3.0
STEP_RE = re.compile(r"^ac_([mp])(\d{4})\.gain_db$")


def step_name(level_v):
    """The ``analysis_steps`` name holding the gain at ``level_v``."""
    return "ac_{}{:04.0f}".format("m" if level_v < 0 else "p", round(abs(level_v) * 1000))


def levels_of(measurements):
    """``{level_v: gain_db}`` from a corner's measurements (``None`` if unmeasured)."""
    out = {}
    for name, value in measurements.items():
        m = STEP_RE.match(name)
        if m:
            out[round(int(m.group(2)) / 1000 * (1 if m.group(1) == "p" else -1), 6)] = value
    return out


def edge(gains_db, sign, limit_db):
    """First level on the ``sign`` side where the gain falls below ``limit_db``.

    Scans outward from zero, so a dip and later recovery end the range at the
    dip.  The crossing is interpolated between the last passing level and the
    first failing one.  Raises ``ValueError`` at a missing gain, or when the
    gain stays above the limit to the end of the sweep.
    """
    last, last_gain = 0.0, gains_db[0.0]
    for level in sorted((k for k in gains_db if k * sign > 0), key=abs):
        gain = gains_db[level]
        if gain is None:
            raise ValueError(f"no gain at {level:g} V")
        if gain < limit_db:
            if last_gain == gain:
                return last
            return last + (level - last) * (last_gain - limit_db) / (last_gain - gain)
        last, last_gain = level, gain
    raise ValueError(f"gain stays within the limit to {sign * max(abs(k) for k in gains_db):g} V")


def edges(gains_db):
    """Boundary levels in V (positive numbers) for each gain drop, both sides."""
    if 0.0 not in gains_db or gains_db[0.0] is None:
        raise ValueError("no gain at zero differential output")
    out = {}
    for drop in (ALT_DROP_DB, DROP_DB):
        for sign, side in ((1, "p"), (-1, "n")):
            out[f"edge{drop:g}_{side}_v"] = abs(edge(gains_db, sign, gains_db[0.0] - drop))
    return out


def evaluate(measurements):
    """Figures of one corner from its measurements (step-qualified gains)."""
    gains_db = levels_of(measurements)
    if len(gains_db) < 3:
        raise ValueError("fewer than three forced-output gains")
    out = {"gain0_db": gains_db[0.0]}
    out.update(edges(gains_db))
    out["node_range_v"] = min(out[f"edge{DROP_DB:g}_p_v"], out[f"edge{DROP_DB:g}_n_v"])
    out["node_range_3db_v"] = min(out[f"edge{ALT_DROP_DB:g}_p_v"], out[f"edge{ALT_DROP_DB:g}_n_v"])
    return out
