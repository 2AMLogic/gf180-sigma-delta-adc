#!/usr/bin/env python3
"""Rows 3.3 and 3.4 of the proposed target table, graded on the implemented chain.

The coefficients are the integers in rtl/decimator_coef.v, the file the RTL
uses (not design floats); the CIC is order 4 with R = 32 at fs = 4.096 MHz and
the FIR runs at 128 kS/s. The whole-chain response is evaluated analytically at
the input rate on a <= 50 Hz grid with the band edges, and the extrema are
refined to 0.1 Hz.

  row 3.3  0-8 kHz: peak-to-peak ripple <= 0.1 dB, unity DC gain (sum of taps = 2^18)
  row 3.4  >= 80 dB at every frequency that folds into 0-8 kHz (within 8 kHz of
           each multiple of 32 kHz), from f_out - f_B = 24 kHz to 2.048 MHz
           >= 70 dB at every other frequency from 24 kHz to 2.048 MHz
  acc      ACC_W of rtl/decimator.v >= acc_bits_needed(taps), rounding offset included

Exit 0 when every row passes, 1 otherwise. Results are against proposed rows.
NumPy is required.

    uv run --no-project --with numpy==2.5.5 python -B verification/decimator/response.py [--json]
"""
import argparse
import json
import pathlib
import math
import sys

import numpy as np

HERE = str(pathlib.Path(__file__).resolve().parent)
sys.path.insert(0, HERE)

import model as m  # noqa: E402

GRID_HZ = 50.0
RIPPLE_DB = 0.1
STOP_DB = 80.0
FLOOR_DB = 70.0
REFINE_STEPS = (10.0, 1.0, 0.1)


def cic_gain(f):
    f = np.asarray(f, dtype=float)
    x = math.pi * f / m.FS
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(np.abs(np.sin(x)) < 1e-12, 1.0, np.sin(m.CIC_R * x) / (m.CIC_R * np.sin(x)))
    return np.abs(ratio) ** m.CIC_N


def fir_zero_phase(f, taps):
    """Real symmetric response of the integer taps at the CIC rate, as a function of input frequency."""
    rate = m.FS / m.CIC_R
    fa = np.abs((np.asarray(f, dtype=float) + rate / 2) % rate - rate / 2)
    w = math.tau * fa / rate
    taps = np.asarray(taps, dtype=float)
    center = (len(taps) - 1) // 2
    k = np.arange(center)
    return (taps[center] + 2 * (taps[:center] * np.cos(np.outer(w, center - k))).sum(axis=1)) / (1 << m.COEF_SCALE)


def chain_db(f, taps):
    return 20 * np.log10(np.maximum(cic_gain(f) * np.abs(fir_zero_phase(f, taps)), 1e-300))


def folds_into_band(f):
    f = np.asarray(f, dtype=float)
    r = np.abs((f + m.FOUT / 2) % m.FOUT - m.FOUT / 2)
    return (f > m.BW) & (r <= m.BW)


def refine(fn, at_hz, radius, lo, hi):
    """Refine a coarse-grid minimum while keeping the best sampled point."""
    best = float(fn(np.array([at_hz]))[0]), float(at_hz)
    for step in REFINE_STEPS:
        extent = math.ceil(radius / step)
        grid = np.clip(best[1] + step * np.arange(-extent, extent + 1), lo, hi)
        v = fn(grid)
        i = int(v.argmin())
        if v[i] < best[0]:
            best = float(v[i]), float(grid[i])
        radius = step
    return best


def evaluate(taps):
    top = m.FS / 2
    pb = np.arange(0, m.BW + 1, 2.0)
    g = chain_db(pb, taps)
    imax, imin = int(g.argmax()), int(g.argmin())
    hi = refine(lambda f: -chain_db(f, taps), pb[imax], 2, 0, m.BW)
    lo = refine(lambda f: chain_db(f, taps), pb[imin], 2, 0, m.BW)
    gmax, gmin = -hi[0], lo[0]          # refine() minimises: -g for the maximum, g for the minimum
    ripple = gmax - gmin
    first = m.FOUT - m.BW
    grid = np.arange(first, top, GRID_HZ)
    edges = [first, top] + [k * m.FOUT + s * m.BW for k in range(1, int(top // m.FOUT) + 1) for s in (-1, 1)]
    grid = np.unique(np.concatenate([grid, np.array([e for e in edges if first <= e <= top])]))
    att = -chain_db(grid, taps)
    fold = folds_into_band(grid)
    other = ~fold
    fi, oi = int(att[fold].argmin()), int(att[other].argmin())
    f = grid[fold][fi]
    stop = refine(lambda x: np.where(folds_into_band(x), -chain_db(x, taps), np.inf), f, 100, first, top)
    o = grid[other][oi]
    floor = refine(lambda x: np.where(folds_into_band(x), np.inf, -chain_db(x, taps)), o, 100, first, top)
    bands = []
    for k in range(1, int(top // m.FOUT) + 1):
        sel = fold & (grid >= k * m.FOUT - m.BW) & (grid <= k * m.FOUT + m.BW)
        if sel.any():
            bands.append({"k": k, "lo_hz": float(k * m.FOUT - m.BW), "hi_hz": float(min(k * m.FOUT + m.BW, top)),
                          "min_db": float(att[sel].min()), "at_hz": float(grid[sel][att[sel].argmin()])})
    trans = np.arange(9000, m.FOUT - m.BW, 1000.0)
    needed, peak = m.acc_bits_needed(taps)
    return {
        "taps": len(taps), "tap_sum": int(sum(taps)), "tap_max_abs": int(max(abs(t) for t in taps)),
        "symmetric": taps == taps[::-1],
        "passband": {"ripple_db": ripple, "max_db": gmax, "max_at_hz": hi[1], "min_db": gmin, "min_at_hz": lo[1],
                     "dc_gain_db": float(chain_db(np.array([0.0]), taps)[0]), "limit_db": RIPPLE_DB},
        "stopband": {"folding_min_db": stop[0], "folding_min_at_hz": stop[1], "limit_db": STOP_DB,
                     "floor_min_db": floor[0], "floor_min_at_hz": floor[1], "floor_limit_db": FLOOR_DB,
                     "first_folding_hz": m.FOUT - m.BW, "top_hz": top, "grid_hz": GRID_HZ, "refine_hz": REFINE_STEPS[-1],
                     "folding_points": int(fold.sum()), "floor_points": int(other.sum()), "bands": bands,
                     "transition_hz": [float(v) for v in trans], "transition_db": [float(v) for v in chain_db(trans, taps)]},
        "accumulator": {"bits_needed": needed, "acc_w": m.check_rtl_params(), "peak_mac": peak},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    taps = m.load_coefs()
    r = evaluate(taps)
    pb, sb, ac = r["passband"], r["stopband"], r["accumulator"]
    gates = {"tap_sum": r["tap_sum"] == 1 << m.COEF_SCALE, "symmetric": r["symmetric"], "width": r["tap_max_abs"] <= (1 << (m.COEF_W - 1)) - 1,
             "row_3_3": pb["ripple_db"] <= RIPPLE_DB and pb["dc_gain_db"] == 0.0,
             "row_3_4_folding": sb["folding_min_db"] >= STOP_DB, "row_3_4_floor": sb["floor_min_db"] >= FLOOR_DB,
             "accumulator": ac["bits_needed"] <= ac["acc_w"]}
    r["gates"] = gates
    r["pass"] = all(gates.values())
    if a.json:
        print(json.dumps(r, indent=1, sort_keys=True))
    else:
        print(f"coefficients: {r['taps']} taps from rtl/decimator_coef.v, symmetric {r['symmetric']}, max |c| {r['tap_max_abs']}, "
              f"sum {r['tap_sum']} = 2^{m.COEF_SCALE}, width 18-bit signed: {'PASS' if gates['tap_sum'] and gates['symmetric'] and gates['width'] else 'FAIL'}")
        print(f"row 3.3 passband 0-8 kHz: ripple {pb['ripple_db']:.4f} dB ({pb['min_db']:.4f} at {pb['min_at_hz']:.1f} Hz to "
              f"{pb['max_db']:.4f} dB at {pb['max_at_hz']:.1f} Hz), limit {RIPPLE_DB}; DC gain {pb['dc_gain_db']:.1f} dB: "
              f"{'PASS' if gates['row_3_3'] else 'FAIL'}")
        print(f"row 3.4 folding frequencies 24 kHz-2.048 MHz: minimum attenuation {sb['folding_min_db']:.2f} dB at "
              f"{sb['folding_min_at_hz']:.1f} Hz over {sb['folding_points']} points ({GRID_HZ:g} Hz grid, band edges, refined to "
              f"{sb['refine_hz']} Hz), limit {STOP_DB}: {'PASS' if gates['row_3_4_folding'] else 'FAIL'}")
        print(f"row 3.4 other frequencies 24 kHz-2.048 MHz: minimum attenuation {sb['floor_min_db']:.2f} dB at "
              f"{sb['floor_min_at_hz']:.1f} Hz over {sb['floor_points']} points, limit {FLOOR_DB}: {'PASS' if gates['row_3_4_floor'] else 'FAIL'}")
        print("  per folding band (k*32 kHz +/- 8 kHz): " + ", ".join(f"k={b['k']} {b['min_db']:.2f} dB at {b['at_hz'] / 1e3:.2f} kHz" for b in sb["bands"][:4])
              + ", ... " + ", ".join(f"k={b['k']} {b['min_db']:.2f} dB" for b in sb["bands"][-3:]))
        print("  transition band (dB): " + ", ".join(f"{f / 1e3:g} kHz {v:.2f}" for f, v in zip(sb["transition_hz"], sb["transition_db"])))
        print(f"accumulator: |MAC| <= {ac['peak_mac']}, {ac['bits_needed']} bits needed, ACC_W = {ac['acc_w']}: "
              f"{'PASS' if gates['accumulator'] else 'FAIL'}")
        print(f"overall: {'PASS' if r['pass'] else 'FAIL'} (proposed rows)")
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
