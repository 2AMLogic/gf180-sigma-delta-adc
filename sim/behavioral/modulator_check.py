#!/usr/bin/env python3
"""Behavioral check behind spec/decision-records/0001 and 0002 (issue #1).

Ideal second-order single-bit switched-capacitor loop: two delaying
integrators, the 1-bit DAC fed back into both of them, coefficients (b1, a1,
c1, a2) in units of the differential DAC reference V_REF = V_REFP - V_REFN:

    x1[n+1] = x1[n] + b1*u[n] - a1*y[n]
    x2[n+1] = x2[n] + c1*x1[n] - a2*y[n]
    y[n]    = +1 if x2[n] >= 0 else -1

u and the states are normalized to V_REF; y = +1 is decimator din = 1.

Gates (exit status 1 when any fails):
  swing  2*max|x|*V_REF / VDD <= 0.70 for both integrators at a -2 dBFS
         1 kHz tone starting at a zero crossing or either peak, and 129 DC
         levels in [-0.8, +0.8]. Grade from reset at nominal ratios, eight
         single-ratio changes and all 16 joint +-10 % endpoints.
  OTA    max|x|*V_REF / assumed per-node linear range <= 0.70 in the same cases
  SQNR   brick-wall in-band quantization-limited SQNR over 0..8 kHz
         (coherent 1 kHz tone, Hann window) > 82 dB at -3 dBFS and -2 dBFS
  selftest  the SQNR estimator reproduces a synthetic tone-in-white-noise

Also prints the kT/C and noise-budget arithmetic of record 0001 and the
folded-noise arithmetic of record 0002. Quantization-only numbers are never
total SNDR: thermal noise is budgeted separately in the same report.

    python3 -I sim/behavioral/modulator_check.py [--quick] [--write-record PATH]

--write-record names a file, or a directory to receive <UTC stamp>-<git short
sha>.md; it never overwrites an existing record.

Standard library only.
"""
import argparse
import cmath
import datetime
import hashlib
import itertools
import json
import math
import os
import platform
import random
import subprocess
import sys

FS_HZ = 4.096e6
BW_HZ = 8e3
F_OUT_HZ = 16e3
DECIM = 256
F_TONE_HZ = 1e3
V_REF_V = 2.0
VDD_V = 3.3
VDD_MIN_V = 2.97
OTA_LINEAR_VPP = 1.4  # assumed symmetric, single-ended range about VCM (DR-0001)
FS_VDD = V_REF_V * V_REF_V / 2
COEF = {"b1": 1 / 16, "a1": 1 / 16, "c1": 3 / 32, "a2": 1 / 64}
RATIO_NAMES = ("b1", "a1", "c1", "a2")
SWING_MAX = 0.70
SQNR_MIN_DB = 82.0
COEF_TOL = 0.10
DC_MAX = 0.8
DC_STEP = 0.0125
K_B = 1.380649e-23
T_K = 398.15
CS_F = 1e-12
CL_EFF_F = 1.7e-12
# Second stage planning capacitors per side (DR-0001 D2 and section 4).
CS_X1_F = 0.75e-12
CS_DAC2_F = 0.125e-12
CI2_F = 8e-12
DR_MIN_DB = 78.0
SNDR_MIN_DB = 74.0
P_N_TOTAL = FS_VDD / 10 ** (DR_MIN_DB / 10)
SHARE = {"quantization": 0.10, "ktc": 0.05, "ota_thermal": 0.25, "flicker": 0.10,
         "stage2": 0.01, "other": 0.15}
ALIAS_MAX_FRAC_OF_BUDGET = 0.02


def loop(u, coef, skip=0):
    b1, a1, c1, a2 = coef["b1"], coef["a1"], coef["c1"], coef["a2"]
    n = len(u)
    y = [0.0] * n
    x1 = x2 = 0.0
    m1 = m2 = 0.0
    s1 = s2 = 0.0
    for i in range(n):
        if x2 >= 0.0:
            yn = 1.0
        else:
            yn = -1.0
        y[i] = yn
        x2 += c1 * x1 - a2 * yn
        x1 += b1 * u[i] - a1 * yn
        if i >= skip:
            ax1 = x1 if x1 >= 0.0 else -x1
            ax2 = x2 if x2 >= 0.0 else -x2
            if ax1 > m1:
                m1 = ax1
            if ax2 > m2:
                m2 = ax2
            s1 += x1 * x1
            s2 += x2 * x2
    m = n - skip
    return y, m1, m2, math.sqrt(s1 / m), math.sqrt(s2 / m)


def dc_peaks(level, coef, n, skip=0):
    return loop([level] * n, coef, skip)[1:3]


def tone(amp, cycles, n):
    w = 2 * math.pi * cycles / n
    return [amp * math.sin(w * i) for i in range(n)]


def fft_radix2(a):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    tw_step = []
    length = 2
    while length <= n:
        ang = -2 * math.pi / length
        tw_step.append(cmath.exp(1j * ang))
        length <<= 1
    length = 2
    s = 0
    while length <= n:
        half = length >> 1
        for start in range(0, n, length):
            w = 1 + 0j
            wl = tw_step[s]
            k2 = start + half
            for k in range(start, k2):
                v = a[k + half] * w
                t = a[k]
                a[k] = t + v
                a[k + half] = t - v
                w *= wl
        length <<= 1
        s += 1
    return a


def rfft_mag2(x):
    n = len(x)
    h = n // 2
    z = [complex(x[2 * i], x[2 * i + 1]) for i in range(h)]
    fft_radix2(z)
    tw_step = cmath.exp(-2j * math.pi / n)
    w = tw_step  # first interior bin is k = 1
    out = [0.0] * (h + 1)
    zh = z[0]
    out[0] = (zh.real + zh.imag) ** 2
    out[h] = (zh.real - zh.imag) ** 2
    for k in range(1, h):
        ze = z[k]
        zo = z[h - k].conjugate()
        X = 0.5 * (ze + zo) - 0.5j * (ze - zo) * w
        w *= tw_step
        out[k] = X.real ** 2 + X.imag ** 2
    return out


def spectrum(x):
    """One-sided Hann-windowed power per bin (DAC units^2)."""
    n = len(x)
    w = [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]
    s2 = sum(v * v for v in w)
    mag = rfft_mag2([x[i] * w[i] for i in range(n)])
    # Only interior bins have a negative-frequency partner.
    mag[0] *= 0.5
    mag[-1] *= 0.5
    norm = 2 / (n * s2)
    return [m * norm for m in mag]


def bin_width(psd):
    return FS_HZ / (2 * (len(psd) - 1))


def sqnr(psd, k0):
    last_in_band = math.floor(BW_HZ / bin_width(psd))
    sig = psd[k0 - 1] + psd[k0] + psd[k0 + 1]
    noise = sum(psd[2:k0 - 1]) + sum(psd[k0 + 2:last_in_band + 1])
    return sig, noise


def measure(amp, coef, n):
    k0 = round(F_TONE_HZ * n / FS_HZ)
    u = tone(amp, k0, n)
    y, m1, m2, r1, r2 = loop(u, coef)
    psd = spectrum(y)
    sig, noise = sqnr(psd, k0)
    return {"amp": amp, "max_x1": m1, "max_x2": m2, "rms_x1": r1, "rms_x2": r2,
            "p_sig": sig, "p_noise": noise,
            "sqnr_db": 10 * math.log10(sig / noise), "k0": k0, "psd": psd}


def sensitivity_factors():
    endpoints = (1 - COEF_TOL, 1 + COEF_TOL)
    for index in range(len(RATIO_NAMES)):
        for f in endpoints:
            factors = [1.0] * len(RATIO_NAMES)
            factors[index] = f
            yield tuple(factors)
    yield from itertools.product(endpoints, repeat=len(RATIO_NAMES))


def selftest(n):
    # Bins 0..edge inclusive, less DC and its neighbor and three tone bins.
    noise_bins = math.floor(BW_HZ * n / FS_HZ) + 1 - 2 - 3
    expected = (0.5 ** 2 / 2) / (1e-6 * noise_bins / n * 2)
    got = []
    for seed in range(4):
        rng = random.Random(seed)
        k0 = round(F_TONE_HZ * n / FS_HZ)
        x = [0.5 * math.sin(2 * math.pi * k0 * i / n) + rng.gauss(0, 1e-3) for i in range(n)]
        sig, noise = sqnr(spectrum(x), k0)
        got.append(10 * math.log10(sig / noise))
    ref = 10 * math.log10(expected)
    return {"sqnr_db": sum(got) / len(got), "expected_db": ref, "readings_db": got,
            "pass": abs(sum(got) / len(got) - ref) <= 1.0}


def budget(sqnr_m2_db):
    osr_n = FS_HZ / (2 * BW_HZ)
    kt = K_B * T_K
    per_sample = 4 * kt / CS_F
    p_ktc = per_sample / osr_n
    cs_min = 4 * kt / (osr_n * SHARE["ktc"] * P_N_TOTAL)
    p_ota = (4 / 3) * (kt / CL_EFF_F) * (1 / COEF["a1"] + 2) ** 2 / osr_n
    p_sig_m2 = (0.8 * V_REF_V) ** 2 / 2
    p_q = p_sig_m2 / 10 ** (sqnr_m2_db / 10)
    p_lsb = (V_REF_V / 32768) ** 2 / 12
    # Second-integrator noise referred to the input pins. Eliminating x1 from
    # the loop updates gives an input amplitude |z-1|/(b1*c1) times an additive
    # step at the x2 update. For white per-clock step variance s2 (V^2), the
    # in-band input-referred power is mult * s2.
    bc = COEF["b1"] * COEF["c1"]
    xx = math.pi / osr_n
    st2_mult = 2 * (1 - math.sin(xx) / xx) / (osr_n * bc ** 2)
    st2_alloc = SHARE["stage2"] * P_N_TOTAL
    st2_sigma_allow = math.sqrt(st2_alloc / st2_mult)
    # Each side samples the x1 and DAC capacitors once. Sum the four
    # independent charge variances kT*C, then divide by C_I2 squared.
    st2_var_samp = 2 * kt * (CS_X1_F + CS_DAC2_F) / CI2_F ** 2
    st2_sigma_samp = math.sqrt(st2_var_samp)
    st2_sigma_ota = math.sqrt(max(st2_sigma_allow ** 2 - st2_var_samp, 0.0))
    alloc = {k: SHARE[k] * P_N_TOTAL for k in SHARE}
    est = {"quantization": p_q, "ktc": p_ktc, "ota_thermal": p_ota, "flicker": alloc["flicker"],
           "stage2": alloc["stage2"], "other": alloc["other"]}
    p_est = sum(est.values())
    return {"osr_n": osr_n, "kt_j": kt, "p_fs_v2": FS_VDD, "p_n_total_v2": P_N_TOTAL,
            "n_total_rms_uv": math.sqrt(P_N_TOTAL) * 1e6,
            "ktc_per_sample_v2": per_sample, "ktc_inband_v2": p_ktc,
            "ktc_inband_rms_uv": math.sqrt(p_ktc) * 1e6,
            "ktc_snr_db": 10 * math.log10(FS_VDD / p_ktc),
            "cs_min_f": cs_min, "ota_thermal_plan_v2": p_ota,
            "ota_thermal_plan_rms_uv": math.sqrt(p_ota) * 1e6,
            "st2_mult": st2_mult, "st2_mult_db": 10 * math.log10(st2_mult),
            "st2_sigma_allow_v": st2_sigma_allow, "st2_sigma_samp_v": st2_sigma_samp,
            "st2_sigma_ota_v": st2_sigma_ota,
            "st2_inband_samp_v2": st2_mult * st2_var_samp,
            "p_q_m2_v2": p_q, "p_lsb_v2": p_lsb,
            "alloc_v2": alloc, "est_v2": est, "p_est_v2": p_est,
            "dr_est_db": 10 * math.log10(FS_VDD / p_est),
            "sndr_est_db": 10 * math.log10(p_sig_m2 / p_est),
            "reserve_frac": 1 - sum(SHARE.values())}


def fir_model(f_alias, att_db, f_stop):
    if f_alias <= BW_HZ:
        return 1.0
    if f_alias >= f_stop:
        return 10 ** (-att_db / 20)
    return 10 ** (-att_db / 20 * (f_alias - BW_HZ) / (f_stop - BW_HZ))


def chain_gain(f, kind, att_db):
    x = math.pi * f / FS_HZ
    s = math.sin(x)
    base = 1.0 if abs(s) < 1e-12 else math.sin(kind["r"] * x) / (kind["r"] * s)
    if kind["r"] == DECIM:
        return abs(base) ** 3
    rate = FS_HZ / kind["r"]
    fa = f % rate
    fa = min(fa, rate - fa)
    return abs(base) ** 4 * fir_model(fa, att_db, kind["f_stop"])


def folded_noise(psd, kind, att_db):
    df = bin_width(psd)
    first_folded = math.floor(BW_HZ / df) + 1
    f_stop = kind.get("f_stop", BW_HZ)
    trans = stop = 0.0
    for k in range(first_folded, len(psd)):
        freq = k * df
        p = psd[k] * chain_gain(freq, kind, att_db) ** 2
        if freq < f_stop:
            trans += p
        else:
            stop += p
    return trans, stop


def psd_table(psd, freqs):
    df = bin_width(psd)
    out = {}
    for f in freqs:
        k = round(f / df)
        half = max(20, round(0.02 * k))
        lo = max(2, k - half)
        hi = min(len(psd), k + half + 1)
        out[f] = sum(psd[lo:hi]) / (hi - lo) * V_REF_V * V_REF_V / df
    return out


def sci(v):
    return f"{v:.3e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--write-record", metavar="PATH")
    args = ap.parse_args()
    n_main = 1 << (16 if args.quick else 20)
    n_sweep = 1 << (14 if args.quick else 18)
    n_dc = 1 << (12 if args.quick else 14)
    t_start = datetime.datetime.now(datetime.timezone.utc)
    out = []
    say = out.append
    st = selftest(1 << 16)
    m2 = measure(0.8, COEF, n_main)
    m3 = measure(10 ** (-3 / 20), COEF, n_main)
    levels = [round(-DC_MAX + i * DC_STEP, 4) for i in range(int(round(2 * DC_MAX / DC_STEP)) + 1)]
    sens = []
    for factors in sensitivity_factors():
        coef = {name: COEF[name] * f for name, f in zip(RATIO_NAMES, factors)}
        r = measure(0.8, coef, n_sweep)
        del r["psd"]
        r["factors"] = factors
        r["label"] = " / ".join(f"{f:.1f}" for f in factors)
        dc = [(level, *dc_peaks(level, coef, n_dc)) for level in levels]
        for i in (1, 2):
            worst = max(dc, key=lambda row: row[i])
            r[f"dc_max_x{i}"] = worst[i]
            r[f"dc_level_x{i}"] = worst[0]
        sens.append(r)
    sweep = [measure(a, COEF, n_sweep) for a in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)]
    alts = []
    for name, c in (("upstream 0.5 / 0.5 / 0.5 / 0.5", {"b1": 0.5, "a1": 0.5, "c1": 0.5, "a2": 0.5}),
                    ("r = 1/4", {"b1": 1 / 8, "a1": 1 / 8, "c1": 1 / 4, "a2": 1 / 8}),
                    ("previous 1/8 / 1/8 / 3/8 / 1/8", {"b1": 1 / 8, "a1": 1 / 8, "c1": 3 / 8, "a2": 1 / 8}),
                    ("r = 1/3", {"b1": 1 / 8, "a1": 1 / 8, "c1": 1 / 3, "a2": 1 / 8}),
                    ("r = 7/16", {"b1": 1 / 8, "a1": 1 / 8, "c1": 7 / 16, "a2": 1 / 8}),
                    ("r = 1/2", {"b1": 1 / 8, "a1": 1 / 8, "c1": 1 / 2, "a2": 1 / 8}),
                    ("r = 11/20", {"b1": 1 / 8, "a1": 1 / 8, "c1": 11 / 20, "a2": 1 / 8})):
        rows = [dc_peaks(lv, c, n_dc) for lv in levels]
        r_ = measure(0.8, c, n_sweep)
        r_.update({"name": name, "dc_max_x1": max(v[0] for v in rows), "dc_max_x2": max(v[1] for v in rows)})
        alts.append(r_)
    dc_rows = [dc_peaks(lv, COEF, n_dc) for lv in levels]
    dc_w1 = max(range(len(levels)), key=lambda i: dc_rows[i][0])
    dc_w2 = max(range(len(levels)), key=lambda i: dc_rows[i][1])
    beyond = [(lv, dc_peaks(lv, COEF, n_dc, skip=n_dc // 2)) for lv in (0.85, 0.9, 0.95, 1.0)]
    sw = lambda x: 2 * x * V_REF_V / VDD_V
    sw_min = lambda x: 2 * x * V_REF_V / VDD_MIN_V
    # x is differential. With balanced outputs each node's symmetric
    # peak-to-peak envelope is half the differential peak-to-peak envelope.
    ota_cases = {
        "tone": (m2["max_x1"], m2["max_x2"]),
        "coefficient corners": (max(r["max_x1"] for r in sens), max(r["max_x2"] for r in sens)),
        "DC at coefficient corners": (max(r["dc_max_x1"] for r in sens), max(r["dc_max_x2"] for r in sens)),
        "nominal DC levels": (dc_rows[dc_w1][0], dc_rows[dc_w2][1]),
    }
    # Start at both tone extrema because the comparator chooses +1 at reset.
    # Grade the updated states on every edge, including the first one.
    peak_start_rows = []
    for sign in (1, -1):
        samples = [sign * DC_MAX * math.cos(2 * math.pi * F_TONE_HZ * i / FS_HZ)
                   for i in range(n_sweep)]
        rows = []
        for factors in [(1.0,) * 4, *sensitivity_factors()]:
            coef = {name: COEF[name] * f for name, f in zip(RATIO_NAMES, factors)}
            x1, x2 = loop(samples, coef)[1:3]
            rows.append({"initial_input": samples[0], "factors": factors,
                         "max_x1": x1, "max_x2": x2})
        ota_cases[f"tone starting at {samples[0]:+.1f} reference"] = [
            max(row[key] for row in rows) for key in ("max_x1", "max_x2")]
        peak_start_rows.extend(rows)
    ota_fractions = {case: [x * V_REF_V / OTA_LINEAR_VPP for x in maxima]
                     for case, maxima in ota_cases.items()}
    peak = max(sweep, key=lambda r: r["sqnr_db"])
    up = {"b1": 0.5, "a1": 0.5, "c1": 0.5, "a2": 0.5}
    dn = {"b1": 1 / 8, "a1": 1 / 8, "c1": 1 / 2, "a2": 1 / 8}
    n_inv = 1 << 14
    u_inv = tone(0.8, n_inv // 4096, n_inv)
    ya, xa1, xa2, _, _ = loop(u_inv, up)
    yb, xb1, xb2, _, _ = loop(u_inv, dn)
    invariant = ya == yb
    gates = {
        "selftest": st["pass"],
        "invariance": invariant,
        "swing_ota": all(max(pair) <= SWING_MAX for pair in ota_fractions.values()),
        "swing_m2": max(sw(m2["max_x1"]), sw(m2["max_x2"])) <= SWING_MAX,
        "swing_sens": max(max(sw(r["max_x1"]), sw(r["max_x2"])) for r in sens) <= SWING_MAX,
        "swing_peak_start": all(sw(r[key]) <= SWING_MAX for r in peak_start_rows
                                for key in ("max_x1", "max_x2")),
        "swing_dc": all(sw(x) <= SWING_MAX for case in ("nominal DC levels", "DC at coefficient corners")
                        for x in ota_cases[case]),
        "sqnr_m3": m3["sqnr_db"] > SQNR_MIN_DB,
        "sqnr_m2": m2["sqnr_db"] > SQNR_MIN_DB,
    }
    bud = budget(m2["sqnr_db"])
    models = {"sinc3_256": ({"r": DECIM}, 0.0), "cic4_r32_fir8_att80_wide": ({"r": 32, "f_stop": 24e3}, 80.0),
              "cic4_r32_fir8_att80_steep": ({"r": 32, "f_stop": 8.5e3}, 80.0),
              "cic4_r64_fir4_att80_wide": ({"r": 64, "f_stop": 24e3}, 80.0)}
    for att in (30.0, 31.0, 40.0, 50.0, 60.0, 70.0, 90.0):
        models[f"cic4_r32_fir8_att{int(att)}_wide"] = ({"r": 32, "f_stop": 24e3}, att)
    p_q_v = m2["p_noise"] * V_REF_V * V_REF_V
    alias = {}
    for kn, (kind, att) in models.items():
        tr, stp = folded_noise(m2["psd"], kind, att)
        alias[kn] = {"transition_v2": tr * V_REF_V * V_REF_V, "stopband_v2": stp * V_REF_V * V_REF_V,
                     "total_v2": (tr + stp) * V_REF_V * V_REF_V}
    alias_min = min(alias, key=lambda k: alias[k]["total_v2"])
    tab = psd_table(m2["psd"], [2e3, 4e3, 8e3, 16e3, 32e3, 64e3, 128e3, 256e3, 512e3, 1.024e6, 2.0e6])
    res = {
        "generated_utc": t_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "params": {"fs_hz": FS_HZ, "bw_hz": BW_HZ, "f_out_hz": F_OUT_HZ, "decim": DECIM, "v_ref_v": V_REF_V,
                   "vdd_v": VDD_V, "vdd_min_v": VDD_MIN_V, "ota_linear_vpp_per_node": OTA_LINEAR_VPP, "coef": COEF, "loop_ratio_r": COEF["a1"] * COEF["c1"] / COEF["a2"],
                   "swing_max": SWING_MAX, "sqnr_min_db": SQNR_MIN_DB, "window": "Hann",
                   "n_main": n_main, "n_sweep": n_sweep, "n_dc": n_dc, "quick": args.quick},
        "selftest": st,
        "invariance": {"bitstreams_identical": invariant, "upstream_max": [xa1, xa2], "scaled_max": [xb1, xb2], "clocks": n_inv},
        "minus2dbfs": {k: v for k, v in m2.items() if k != "psd"},
        "swing_frac_ota": ota_fractions,
        "minus2dbfs_swing_frac_vdd": [sw(m2["max_x1"]), sw(m2["max_x2"])],
        "minus2dbfs_swing_frac_vddmin": [sw_min(m2["max_x1"]), sw_min(m2["max_x2"])],
        "minus3dbfs": {k: v for k, v in m3.items() if k != "psd"},
        "peak": {k: v for k, v in peak.items() if k != "psd"},
        "amplitude_sweep": [{k: v for k, v in r.items() if k != "psd"} for r in sweep],
        "sensitivity": [{k: v for k, v in r.items() if k != "psd"} for r in sens],
        "alternatives": [{k: v for k, v in r.items() if k != "psd"} for r in alts],
        "peak_start_tones": peak_start_rows,
        "dc_from_reset": {"levels": len(levels), "step": DC_STEP,
                            "worst_x1": [levels[dc_w1], dc_rows[dc_w1][0]],
                            "worst_x2": [levels[dc_w2], dc_rows[dc_w2][1]]},
        "dc_beyond_range": [[lv, v[0], v[1]] for lv, v in beyond],
        "budget": bud,
        "noise_psd_v2_per_hz": tab,
        "inband_q_noise_v2": p_q_v,
        "alias": alias,
        "gates": gates,
        "pass": all(gates.values()),
    }
    say(f"# Modulator behavioral check — {'quick' if args.quick else 'full'} run, {res['generated_utc']}")
    say("")
    say(f"Script sha256 `{res['script_sha256']}`, Python {res['python']}, {res['platform']}.")
    say("")
    say("## Gates")
    say("")
    say("| Gate | Value | Limit | Result |")
    say("|---|---|---|---|")
    say(f"| Estimator self-test (tone in white noise) | {st['sqnr_db']:.2f} dB | {st['expected_db']:.2f} dB ± 1.0 | {'PASS' if st['pass'] else 'FAIL'} |")
    say(f"| Loop invariance: upstream 0.5/0.5/0.5/0.5 and 1/8/1/8/1/2/1/8 (both r = 1/2) give the same bitstream over {n_inv} clocks | {'identical' if invariant else 'DIFFERENT'}, max\\|x\\| ratio {xa1 / xb1:.3f} : {xa2 / xb2:.3f} | identical, 4 : 4 | {'PASS' if invariant else 'FAIL'} |")
    say(f"| Swing at −2 dBFS, 1 kHz: integrator 1 / 2 | {sw(m2['max_x1']) * 100:.1f} % / {sw(m2['max_x2']) * 100:.1f} % of VDD | ≤ {SWING_MAX * 100:.0f} % | {'PASS' if gates['swing_m2'] else 'FAIL'} |")
    for case, (first, second) in ota_fractions.items():
        verdict = "PASS" if max(first, second) <= SWING_MAX else "FAIL"
        say(f"| OTA swing, {case}, integrator 1 / 2 | {first:.1%} / {second:.1%} of {OTA_LINEAR_VPP:.2f} Vpp per node | ≤ {SWING_MAX:.0%} | {verdict} |")
    w_s = max(sens, key=lambda r: max(sw(r["max_x1"]), sw(r["max_x2"])))
    say(f"| Swing, worst ±10 % tone corner (b1 / a1 / c1 / a2 × {w_s['label']}) | integrator 1 / 2 {sw(w_s['max_x1']) * 100:.1f} % / {sw(w_s['max_x2']) * 100:.1f} % | ≤ {SWING_MAX * 100:.0f} % | {'PASS' if gates['swing_sens'] else 'FAIL'} |")
    peak_max = [max(row[key] for row in peak_start_rows) for key in ("max_x1", "max_x2")]
    say(f"| Swing, worst peak-start 1 kHz tone across all tested ratios | {sw(peak_max[0]):.1%} / {sw(peak_max[1]):.1%} of VDD | ≤ {SWING_MAX:.0%} | {'PASS' if gates['swing_peak_start'] else 'FAIL'} |")
    dc_max = [max(ota_cases["nominal DC levels"][i], ota_cases["DC at coefficient corners"][i]) for i in (0, 1)]
    say(f"| Swing, worst DC from reset across all tested ratios and levels | {sw(dc_max[0]):.1%} / {sw(dc_max[1]):.1%} of VDD | ≤ {SWING_MAX:.0%} | {'PASS' if gates['swing_dc'] else 'FAIL'} |")
    say(f"| Ideal quantization-limited SQNR, 0–8 kHz, −3 dBFS | {m3['sqnr_db']:.2f} dB | > {SQNR_MIN_DB:.0f} dB | {'PASS' if gates['sqnr_m3'] else 'FAIL'} |")
    say(f"| Ideal quantization-limited SQNR, 0–8 kHz, −2 dBFS | {m2['sqnr_db']:.2f} dB | > {SQNR_MIN_DB:.0f} dB | {'PASS' if gates['sqnr_m2'] else 'FAIL'} |")
    say("")
    say(f"Swing fraction = 2·max|x|·V_REF / VDD with V_REF = {V_REF_V} V, VDD = {VDD_V} V: the differential peak-to-peak envelope over the rail. Each balanced output node requires half that voltage. At −2 dBFS the two integrators require {m2['max_x1'] * V_REF_V:.3f} and {m2['max_x2'] * V_REF_V:.3f} Vpp per node. At VDD,min = {VDD_MIN_V} V the −2 dBFS figures read {sw_min(m2['max_x1']) * 100:.1f} % / {sw_min(m2['max_x2']) * 100:.1f} %.")
    say("")
    say(f"**Overall: {'PASS' if res['pass'] else 'FAIL'}** — exit status {0 if res['pass'] else 1}.")
    say("")
    say("## Conditions")
    say("")
    say(f"- Loop coefficients b1 = {COEF['b1']:.6f}, a1 = {COEF['a1']:.6f}, c1 = {COEF['c1']:.6f}, a2 = {COEF['a2']:.6f}; loop ratio r = a1·c1/a2 = {res['params']['loop_ratio_r']:.6f}.")
    say(f"- Coherent 1 kHz tone, Hann window, {n_main} clocks ({m2['k0']} tone cycles, {FS_HZ / n_main:.6f} Hz per bin), bins 0 through {math.floor(BW_HZ * n_main / FS_HZ)} in 0–8 kHz inclusive. Noise excludes bins 0–1 and the tone bin ±1. Folded power starts at the next bin above 8 kHz and includes Nyquist. Tone main lobe recovers the signal power to {abs(m2['p_sig'] - 0.32) / 0.32 * 100:.3f} % of A²/2.")
    say(f"- −2 dBFS is the ±1.60 V differential row (A = 0.8·V_REF); −3 dBFS is A = 10^(−3/20)·V_REF = 1.416 V. 1 LSB at the output is V_REF/32768 = {V_REF_V / 32768 * 1e6:.2f} µV.")
    say(f"- Sensitivity: {len(sens)} ratio sets (eight one-at-a-time changes and 16 joint endpoints, in b1 / a1 / c1 / a2 order), {n_sweep} clocks each. DC: {len(levels)} levels for each set and nominal, step {DC_STEP}, {n_dc} clocks each. All in-range swing tests start at x1 = x2 = 0 and include the state update on edge 0. Amplitude sweep: {len(sweep)} amplitudes, {n_sweep} clocks each.")
    say("")
    say("## Integrator swing")
    say("")
    say("| Case | max\\|x1\\| | max\\|x2\\| | swing 1 / 2 (% VDD) |")
    say("|---|---|---|---|")
    say(f"| −2 dBFS tone | {m2['max_x1']:.4f} | {m2['max_x2']:.4f} | {sw(m2['max_x1']) * 100:.1f} / {sw(m2['max_x2']) * 100:.1f} |")
    say(f"| −3 dBFS tone | {m3['max_x1']:.4f} | {m3['max_x2']:.4f} | {sw(m3['max_x1']) * 100:.1f} / {sw(m3['max_x2']) * 100:.1f} |")
    for r in sens:
        say(f"| × {r['label']}, −2 dBFS | {r['max_x1']:.4f} | {r['max_x2']:.4f} | {sw(r['max_x1']) * 100:.1f} / {sw(r['max_x2']) * 100:.1f} |")
    say(f"| worst DC in [−0.8, 0.8], from reset | {dc_rows[dc_w1][0]:.4f} (u = {levels[dc_w1]:+.4f}) | {dc_rows[dc_w2][1]:.4f} (u = {levels[dc_w2]:+.4f}) | {sw(dc_rows[dc_w1][0]) * 100:.1f} / {sw(dc_rows[dc_w2][1]) * 100:.1f} |")
    for lv, v in beyond:
        say(f"| DC u = {lv:+.2f} (beyond range, second half, reported only) | {v[0]:.4f} | {v[1]:.4f} | {sw(v[0]) * 100:.1f} / {sw(v[1]) * 100:.1f} |")
    say("")
    say("Alternative coefficients, zero-crossing tone and DC from reset (reported only):")
    say("")
    say("| Coefficients b1 / a1 / c1 / a2 | swing at −2 dBFS, 1 / 2 (% VDD) | swing, worst DC in [−0.8, 0.8] (% VDD) | SQNR at −2 dBFS (dB) |")
    say("|---|---|---|---|")
    say(f"| {COEF['b1']:.4g} / {COEF['a1']:.4g} / {COEF['c1']:.4g} / {COEF['a2']:.4g} (chosen) | {sw(m2['max_x1']) * 100:.1f} / {sw(m2['max_x2']) * 100:.1f} | {sw(dc_rows[dc_w1][0]) * 100:.1f} / {sw(dc_rows[dc_w2][1]) * 100:.1f} | {m2['sqnr_db']:.2f} |")
    for r in alts:
        c = r["name"]
        say(f"| {c} | {sw(r['max_x1']) * 100:.1f} / {sw(r['max_x2']) * 100:.1f} | {sw(r['dc_max_x1']) * 100:.1f} / {sw(r['dc_max_x2']) * 100:.1f} | {r['sqnr_db']:.2f} |")
    say("")
    say(f"Alternative rows use {n_sweep} clocks for the tone and the same DC scan as the gates; the chosen row's SQNR is the {n_main}-clock reading.")
    say("")
    say("## Ideal quantization-limited SQNR (0–8 kHz)")
    say("")
    say("| Amplitude (×V_REF) | dBFS | SQNR (dB) | in-band noise (V²) |")
    say("|---|---|---|---|")
    rows = sorted([m2, m3] + sweep, key=lambda r: r["amp"])
    seen = set()
    for r in rows:
        key = round(r["amp"], 6)
        if key in seen:
            continue
        seen.add(key)
        say(f"| {r['amp']:.4f} | {20 * math.log10(r['amp']):+.2f} | {r['sqnr_db']:.2f} | {sci(r['p_noise'] * V_REF_V * V_REF_V)} |")
    say("")
    say(f"Peak SQNR {peak['sqnr_db']:.2f} dB at A = {peak['amp']:.2f}·V_REF ({20 * math.log10(peak['amp']):+.2f} dBFS). Sensitivity-corner SQNR at −2 dBFS spans {min(r['sqnr_db'] for r in sens):.2f} to {max(r['sqnr_db'] for r in sens):.2f} dB. These are quantization-only figures for the ideal loop: they are not SNDR and not total noise.")
    say("")
    say("## Noise budget (record 0001), T = 398.15 K")
    say("")
    say(f"- kT = {sci(bud['kt_j'])} J. First-integrator sampled noise per clock, input-referred differential, two sides × (input + DAC) sampling capacitors: 4kT/Cs = {sci(bud['ktc_per_sample_v2'])} V² at Cs = {CS_F * 1e12:.1f} pF. In-band over 0–8 kHz: ÷ (fs/2/BW) = ÷ {bud['osr_n']:.0f} → {sci(bud['ktc_inband_v2'])} V² ({bud['ktc_inband_rms_uv']:.2f} µV rms), {bud['ktc_snr_db']:.1f} dB below the 0 dBFS sine power {bud['p_fs_v2']:.2f} V².")
    say(f"- kT/C floor for a {SHARE['ktc'] * 100:.0f} % share of the DR budget: Cs ≥ {bud['cs_min_f'] * 1e12:.4f} pF.")
    say(f"- Second-integrator noise referral: an additive step at the x2 update reaches the input as |z−1|/(b1·c1) = {20 * math.log10(1 / (COEF['b1'] * COEF['c1'])):.2f} dB of gain times a differentiator. For white per-clock step variance, in-band input-referred power = {bud['st2_mult']:.8f} × step variance ({bud['st2_mult_db']:.2f} dB), at N = {bud['osr_n']:.0f}. The {SHARE['stage2'] * 100:.0f} % allocation {sci(bud['alloc_v2']['stage2'])} V² therefore allows {bud['st2_sigma_allow_v'] * 1e6:.1f} µV rms per clock, differential, at the C_I2 output step.")
    say(f"- Second-stage sampling kT/C (C_S,x1 = {CS_X1_F * 1e12:.3f} pF, C_S,dac2 = {CS_DAC2_F * 1e12:.3f} pF, C_I2 = {CI2_F * 1e12:.0f} pF, two sides, 2kT·(C_S,x1 + C_S,dac2)/C_I2²): {bud['st2_sigma_samp_v'] * 1e6:.2f} µV rms per clock, {sci(bud['st2_inband_samp_v2'])} V² in band. Residual white OTA allowance at that step: {bud['st2_sigma_ota_v'] * 1e6:.1f} µV rms per clock, differential.")
    say(f"- Total in-band noise allowed for DR ≥ {DR_MIN_DB:.0f} dB: {sci(bud['p_n_total_v2'])} V² ({bud['n_total_rms_uv']:.1f} µV rms).")
    say("")
    say("| Term | Allocation (V²) | Share | Planning value (V²) | Planning share |")
    say("|---|---|---|---|---|")
    names = {"quantization": "Quantization, ideal loop at −2 dBFS (measured above)", "ktc": "kT/C, first-integrator sampling (4kT/Cs)", "ota_thermal": "OTA thermal, first integrator ((4/3)·kT/C_L,eff·(1/a1+2)²/(fs/2/BW), C_L,eff = 1.7 pF)", "flicker": "OTA flicker, first integrator", "stage2": "Second-integrator sampling and OTA noise (ceiling; referral in the bullets above)", "other": "Jitter, reference, charge injection, settling, decimator rounding and aliasing"}
    for k in SHARE:
        say(f"| {names[k]} | {sci(bud['alloc_v2'][k])} | {SHARE[k] * 100:.0f} % | {sci(bud['est_v2'][k])} | {bud['est_v2'][k] / P_N_TOTAL * 100:.2f} % |")
    say(f"| **Total** | {sci(sum(bud['alloc_v2'].values()))} | {sum(SHARE.values()) * 100:.0f} % | {sci(bud['p_est_v2'])} | {bud['p_est_v2'] / P_N_TOTAL * 100:.2f} % |")
    say("")
    say(f"Unallocated reserve {bud['reserve_frac'] * 100:.0f} % of the budget. Planning-value total gives DR ≈ {bud['dr_est_db']:.1f} dB and, at −2 dBFS signal power {sci((0.8 * V_REF_V) ** 2 / 2)} V², SNDR ≈ {bud['sndr_est_db']:.1f} dB before distortion. 16-bit output rounding alone is {sci(bud['p_lsb_v2'])} V² ({bud['p_lsb_v2'] / P_N_TOTAL * 100:.2f} % of budget).")
    say("")
    say("## Decimator folded noise (record 0002)")
    say("")
    say("Ideal-loop bitstream noise PSD at −2 dBFS (V²/Hz; mean over ±2 % of each frequency, at least ±20 bins):")
    say("")
    say("| Frequency | PSD (V²/Hz) |")
    say("|---|---|")
    for f, v in tab.items():
        say(f"| {f / 1e3:g} kHz | {sci(v)} |")
    say("")
    say(f"In-band quantization noise P_q = {sci(res['inband_q_noise_v2'])} V². Row DEC-5 bound: total folded noise ≤ {ALIAS_MAX_FRAC_OF_BUDGET * 100:.0f} % of the DR budget = {sci(ALIAS_MAX_FRAC_OF_BUDGET * P_N_TOTAL)} V².")
    say("")
    say("| Chain model | Transition band 8 kHz to f_stop (V²) | Stopband (V²) | Total folded (V²) | vs P_q | % of DR budget |")
    say("|---|---|---|---|---|---|")
    for k, v in alias.items():
        say(f"| {k} | {sci(v['transition_v2'])} | {sci(v['stopband_v2'])} | {sci(v['total_v2'])} | {10 * math.log10(v['total_v2'] / res['inband_q_noise_v2']):+.1f} dB | {v['total_v2'] / P_N_TOTAL * 100:.2f} % |")
    say("")
    say(f"Decimator models: sinc³ at ratio {DECIM}; CIC order 4 with R = 32 (128 kS/s) then an FIR decimating by 8 to {F_OUT_HZ / 1e3:g} kS/s, and CIC order 4 with R = 64 (64 kS/s) then an FIR decimating by 4. The FIR model is unity to {BW_HZ / 1e3:g} kHz, falls linearly in dB to the stated attenuation at f_stop, and holds it; its response repeats every CIC output rate. Every frequency above {BW_HZ / 1e3:g} kHz folds into 0–{BW_HZ / 1e3:g} kHz at the {F_OUT_HZ / 1e3:g} kS/s output. Lowest folded noise: {alias_min}.")
    say("")
    say("```json")
    say(json.dumps(res, indent=1, sort_keys=True))
    say("```")
    text = "\n".join(out) + "\n"
    sys.stdout.write(text)
    if args.write_record:
        head = ""
        try:
            head = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        except Exception:
            head = "nogit"
        rid = f"{t_start.strftime('%Y%m%d-%H%M%S')}-{head}"
        if not args.write_record.endswith(".md"):
            os.makedirs(args.write_record, exist_ok=True)
            args.write_record = os.path.join(args.write_record, f"{rid}.md")
        body = text.replace(f"# Modulator behavioral check — {'quick' if args.quick else 'full'} run, {res['generated_utc']}",
                            f"# Modulator behavioral check {rid}\n\n- **Record id**: {rid} (git short SHA of HEAD when run; the script's own sha256 is below)\n- **Kind**: characterization, behavioral model, ideal loop\n- **Run**: {'quick' if args.quick else 'full'}, {res['generated_utc']}\n- **Reproduce**: `python3 -I sim/behavioral/modulator_check.py{' --quick' if args.quick else ''}`\n- **Verdict**: {'PASS' if res['pass'] else 'FAIL'}")
        with open(args.write_record, "x", encoding="utf-8") as fh:
            fh.write(body)
        sys.stderr.write(f"record written: {args.write_record}\n")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
