"""Reduce one clock-generator waveform (klt sim waveform JSON) to its figures."""

from __future__ import annotations

from functools import cache

from deadtime import active_intervals, deadtime, edge_lag
from waveform import columns

PHASE1 = ("phi1", "phi1b", "phi1d", "phi1db")
PHASE2 = ("phi2", "phi2b", "phi2d", "phi2db")


def evaluate(waveform, vdd):
    time, sig = columns(waveform, PHASE1 + PHASE2)

    # per call, so a lookup never outlives its waveform and supply
    @cache
    def ivs(p, threshold):
        return active_intervals(time, sig[p], vdd, threshold, complement=p.endswith("b"))

    out = {}
    for label, thr in (("deadtime_s", 0.2), ("deadtime_50pct_s", 0.5)):
        out[label] = min(deadtime(ivs(a, thr), ivs(b, thr)) for a in PHASE1 for b in PHASE2)
    out["bottom_plate_lag_s"] = min(
        edge_lag(time, sig["phi1"], sig["phi1d"], vdd),
        edge_lag(time, sig["phi2"], sig["phi2d"], vdd),
    )
    # shortest complete on-time of each sampling switch: what the OTA can use
    for p in ("phi1d", "phi2d"):
        full = [e - s for s, e in ivs(p, 0.5) if s > float("-inf") and e < float("inf")]
        out[f"{p}_on_s"] = min(full)
    return out
