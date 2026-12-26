#!/usr/bin/env python3
"""Row 3.5 of the proposed target table on the implemented chain: pre-rounding
folded power from content strictly above 8 kHz into 0-8 kHz inclusive (output
DC counted once), on demonstrated periodic inputs.

Each case is an exact periodic DC orbit of the ideal loop (integer state
recurrence, `decimator_selection.periodic_orbit`), graded two ways with the
implemented sample and strobe phases (CIC sample s holds input clocks
32*s - 97 .. 32*s + 27; word j = sum_k taps[k] * x[4*j - 1 - k], strobed at
edge 128*j + 53):

  spectral   the unwindowed DFT lines above 8 kHz times the complex chain
             response of the RTL tap integers, folded at the strobes
  direct     the isolated out-of-band waveform passed through a real-valued
             copy of that schedule with fixed strobes, then an unwindowed DFT

Both keep the orbit at the edge where the loop enters it after reset.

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

import numpy as np

HERE = str(pathlib.Path(__file__).resolve().parent)
sys.path.insert(0, HERE)
sys.path.insert(0, str(pathlib.Path(HERE).parents[1] / "sim" / "behavioral"))

import decimator_selection as ds  # noqa: E402
import modulator_check as model  # noqa: E402
import model as fm  # noqa: E402

LIMIT = ds.FOLD_LIMIT


def periodic_filter(x, taps):
    """Apply a causal FIR over one period, including its history from the previous period(s)."""
    indices = np.arange(1 - len(taps), len(x)) % len(x)
    return np.convolve(x[indices], taps, mode="valid")


def direct_decimate(x, taps):
    """Apply the implemented phases to a periodic input, with full scale = 1."""
    p = len(x)
    # Use one output period so the FFT has only the reachable frequency bins.
    cic_indices = np.arange(p // math.gcd(p, ds.CIC_R))
    pcm_indices = np.arange(p // math.gcd(p, ds.FRAME))
    # CIC sample s ends at input clock 32s+27. Word j uses FIR sample 4j-1.
    cic = periodic_filter(x, ds.kernel())[(ds.CIC_R * cic_indices + 27) % p]
    fir = periodic_filter(cic, np.asarray(taps) / ds.FIR_SCALE)
    return fir[(ds.FIR_D * pcm_indices - 1) % len(cic)]


def band_power(y, include_dc=False):
    """Two-sided power in 0 < f <= 8 kHz of a P-word record at the output rate, in V^2 (full scale = V_REF).

    `include_dc` adds the DC bin, once: for a record of out-of-band content, DC is folded power."""
    p = len(y)
    spec = np.fft.rfft(y)
    f = np.arange(len(spec)) * ds.F_OUT / p
    sel = (f > 0) & (f <= ds.BW)
    total = (2 * np.abs(spec[sel]) ** 2).sum()
    if include_dc:
        total += np.abs(spec[0]) ** 2
    return float(total / p ** 2 * model.V_REF_V ** 2)


def align_to_reset(orbit, start):
    """One period of the orbit indexed by decimator edge: the loop enters it at
    edge `start` after reset, so edge n carries orbit[(n - start) % period]."""
    return np.roll(orbit, start % len(orbit))


def grade(orbit, taps, start=0):
    bits = align_to_reset(orbit, start)
    p = len(bits)
    spec_fold = ds.folded_spectrum(bits, taps=taps, oob_only=True)
    # Preserve tiny folded components in the time-domain comparison, including
    # when a DC component many orders of magnitude larger is present.
    x = bits.astype(np.longdouble)
    y = np.fft.rfft(x)
    freq = np.arange(len(y)) * model.FS_HZ / p
    y_oob = np.where(freq <= ds.BW, 0.0, y)
    oob = np.fft.irfft(y_oob, n=p)
    direct_fold = band_power(direct_decimate(oob, taps), include_dc=True)
    direct_total = band_power(direct_decimate(x, taps))
    # the spectral grade is decimator_selection.output_lines with the RTL tap integers:
    # unwindowed lines above 8 kHz times the complex chain response, folded at the strobes
    return {"period": p, "spectral_v2": spec_fold, "direct_v2": direct_fold,
            "total_direct_v2": direct_total, "total_reference_v2": ds.folded_spectrum(bits, taps=taps)}


def cases(quick):
    full = ds.dc_cases(quick=False)
    if quick:
        return [case for case in full if case[-1] or case[0] == "-90/113 V_REF, nominal"]
    return full


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="the DR-0003 table orbits and the worst orbit only")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    taps = fm.load_coefs()
    assert taps == list(ds.TAPS), "RTL taps differ from the committed DR-0003 integers"
    rows, pending, ok = [], [], True
    for name, level, coef, bound, _ in cases(a.quick):
        bits, start, _ = ds.periodic_orbit(level, coef, bound)
        if bits is None:
            pending.append(name)
            continue
        r = grade(bits, taps, start)
        agree = abs(r["direct_v2"] - r["spectral_v2"]) <= 1e-6 * max(r["spectral_v2"], 1e-30)
        agree_total = abs(r["total_direct_v2"] - r["total_reference_v2"]) <= 1e-6 * r["total_reference_v2"]
        r.update({"case": name, "start": start, "agree": bool(agree and agree_total), "pass": r["spectral_v2"] <= LIMIT})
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
