#!/usr/bin/env python3
"""Row 3.5 of the proposed target table on the implemented chain: pre-rounding
folded power from content strictly above 8 kHz, on demonstrated periodic inputs.

Each case is an exact periodic DC orbit of the ideal loop (integer state
recurrence, `decimator_selection.periodic_orbit`), graded two ways with the
implemented sample and strobe phases (CIC sample s holds input clocks
32*s - 97 .. 32*s + 27; word j = sum_k taps[k] * x[4*j - 1 - k], strobed at
edge 128*j + 53):

  spectral   the unwindowed DFT lines above 8 kHz times the complex chain
             response of the RTL tap integers, folded at the strobes
  direct     the isolated out-of-band waveform passed through a real-valued
             copy of that schedule with fixed strobes, then an unwindowed DFT

Both are compared with each other and with the behavioural reference
`decimator_selection.folded_spectrum`. Limit: 2 % of the DR budget, 6.34e-10 V^2.
Quantization-only and ideal-loop; non-ideal bitstreams from #3 stay pending.
Exit 0 when every graded orbit is within the limit and both grades agree.

    uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 --with mpmath==1.4.1 \\
        python -B verification/decimator/folded.py [--quick] [--json]
"""
import argparse
import json
import pathlib
import math
import sys
from fractions import Fraction

import numpy as np

HERE = str(pathlib.Path(__file__).resolve().parent)
sys.path.insert(0, HERE)
sys.path.insert(0, str(pathlib.Path(HERE).parents[1] / "sim" / "behavioral"))

import decimator_selection as ds  # noqa: E402
import modulator_check as model  # noqa: E402
import model as fm  # noqa: E402

R, FRAME, N = ds.CIC_R, ds.FRAME, len(ds.TAPS)
LIMIT = ds.FOLD_LIMIT


def direct_decimate(x, taps):
    """Real-valued copy of the implemented schedule on a P-periodic input, P words out (full scale = 1)."""
    p = len(x)
    box = np.ones(1)
    for _ in range(4):
        box = np.convolve(box, np.ones(R))
    idx = (R * np.arange(p)[:, None] + 27 - np.arange(len(box))[None, :]) % p   # CIC sample s: clocks 32s-97 .. 32s+27
    xs = (x[idx] * box).sum(axis=1) / 2 ** 20
    j = np.arange(p)
    cols = (4 * j[:, None] - 1 - np.arange(N)[None, :]) % p                     # word j = sum_k taps[k] x[4j-1-k]
    return (xs[cols] * np.asarray(taps)).sum(axis=1) / 2 ** 18


def band_power(y, p):
    """Two-sided power in 0 < f <= 8 kHz of a P-word record at the output rate, in V^2 (full scale = V_REF)."""
    spec = np.fft.fft(y)
    f = np.arange(p) * ds.F_OUT / p
    sel = (f > 0) & (f <= ds.BW)
    return float((2 * np.abs(spec[sel]) ** 2).sum() / p ** 2 * model.V_REF_V ** 2)


def grade(bits, taps):
    p = len(bits)
    spec_fold = ds.folded_spectrum(bits, taps=taps, oob_only=True)
    y = np.fft.rfft(bits.astype(float))
    freq = np.arange(len(y)) * model.FS_HZ / p
    y_oob = np.where(freq <= ds.BW, 0.0, y)
    oob = np.fft.irfft(y_oob, n=p)
    direct_fold = band_power(direct_decimate(oob, taps), p)
    direct_total = band_power(direct_decimate(bits.astype(float), taps), p)
    # the spectral grade is decimator_selection.output_lines with the RTL tap integers:
    # unwindowed lines above 8 kHz times the complex chain response, folded at the strobes
    return {"period": p, "spectral_v2": spec_fold, "direct_v2": direct_fold,
            "total_direct_v2": direct_total, "total_reference_v2": ds.folded_spectrum(bits, taps=taps)}


def cases(quick):
    nom, stress = ds.exact_coef(model.COEF), ds.stress_coef(ds.R_STRESS)
    out = [(f"{s * l} V_REF, r=3/10", s * l, stress, 2 * b + 16) for l, b in ds.COUNTEREXAMPLES for s in (1, -1)]
    out.append((f"{ds.EDGE_ORBIT[0]} V_REF, r=3/10", ds.EDGE_ORBIT[0], stress, 2 * ds.EDGE_ORBIT[1] + 16))
    out += [(f"{l} V_REF, nominal", l, nom, 4064) for l in (Fraction(12, 125), Fraction(37, 169), Fraction(90, 127), Fraction(-90, 127))]
    out.append((f"{Fraction(-90, 113)} V_REF, nominal (worst of the 2,129)", Fraction(-90, 113), nom, 2000))
    if not quick:
        for q in (125, 127, 169):
            for k in range(-4 * q // 5, 4 * q // 5 + 1):
                l = Fraction(k, q)
                if abs(l) <= model.DC_MAX:
                    out.append((f"{l} V_REF, nominal", l, nom, 16 * q))
        for k in range(-64, 65):
            out.append((f"{Fraction(k, 80)} V_REF, nominal", Fraction(k, 80), nom, 8192))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="the DR-0003 table orbits and the worst orbit only")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    taps = fm.load_coefs()
    assert taps == list(ds.TAPS), "RTL taps differ from the committed DR-0003 integers"
    rows, pending, ok = [], [], True
    for name, level, coef, bound in cases(a.quick):
        bits, _, period = ds.periodic_orbit(level, coef, bound)
        if bits is None:
            pending.append(name)
            continue
        r = grade(bits, taps)
        agree = abs(r["direct_v2"] - r["spectral_v2"]) <= 1e-6 * max(r["spectral_v2"], 1e-30)
        agree_total = abs(r["total_direct_v2"] - r["total_reference_v2"]) <= 1e-6 * r["total_reference_v2"]
        r.update({"case": name, "agree": bool(agree and agree_total), "pass": r["spectral_v2"] <= LIMIT})
        ok &= r["agree"] and r["pass"]
        rows.append(r)
    worst = max(rows, key=lambda r: r["spectral_v2"])
    res = {"graded": len(rows), "pending": pending, "limit_v2": LIMIT, "worst_case": worst["case"], "worst_v2": worst["spectral_v2"],
           "worst_period": worst["period"], "margin_db": 10 * math.log10(LIMIT / worst["spectral_v2"]), "rows": rows, "pass": bool(ok and not pending)}
    if a.json:
        print(json.dumps(res, indent=1, sort_keys=True))
    else:
        print(f"row 3.5 folded noise, {len(rows)} exact periodic DC orbits ({'quick' if a.quick else 'full'} set), "
              f"{len(pending)} without a period inside the bound; limit {LIMIT:.4e} V^2 (2 % of the DR budget)")
        print(f"worst folded power {worst['spectral_v2']:.4e} V^2 at {worst['case']} (period {worst['period']} clocks), "
              f"{res['margin_db']:.1f} dB below the limit; spectral grade, direct decimation of the out-of-band "
              f"waveform and the behavioural reference agree to 1e-6 relative on every orbit: "
              f"{'PASS' if ok else 'FAIL'}")
        for r in rows[:16]:
            print(f"  {r['case']}: period {r['period']}, spectral {r['spectral_v2']:.3e}, direct {r['direct_v2']:.3e}, "
                  f"total in band {r['total_direct_v2']:.3e} V^2")
        print(f"overall: {'PASS' if res['pass'] else 'FAIL'} (proposed row; ideal loop, quantization-only; "
              f"non-ideal bitstreams from #3 pending)")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
