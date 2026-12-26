#!/usr/bin/env python3
"""Decimator selection check behind spec/decision-records/0003 (issue #1).

Grades the selected chain at a 32 kS/s output: a fourth-order CIC with
R = 32 (4.096 MHz to 128 kS/s) and a 53-tap symmetric FIR decimating by 4.
Every frequency from f_out - f_B = 24 kHz upward folds into 0-8 kHz; the
8-24 kHz transition band does not fold.

Gates (exit status 1 when any fails):
  regen     the committed integer FIR equals the regenerated design
  response  passband ripple <= 0.1 dB, exact unity DC gain, and whole-chain
            attenuation >= 80 dB from 24 kHz to 2.048 MHz on a <= 50 Hz grid
  model     the vectorized chain equals the serial register-level schedule
            word for word and strobe for strobe, including across a reset
  dc        exact periodic DC orbits: out-of-band content folded into
            0-8 kHz <= 2 % of the DR budget (row 3.5)
  control   the eight counterexample orbits and the 511/261631 orbit, decimated
            to 16 kS/s, exceed that limit
  tone      the -2 dBFS 1 kHz tone: planning fold from the bitstream PSD and
            the in-band noise of the decimated output
  blocker   a 25 kHz blocker at -20 dBFS and a 15 kHz blocker at -20 dBFS
            over a -3 dBFS 1 kHz wanted tone (full run only)

Quantization-only numbers are never total SNDR.

    python3 -B sim/behavioral/decimator_selection.py [--quick] [--write-record PATH]

NumPy and SciPy are required.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from fractions import Fraction

import numpy as np

import modulator_check as model

CIC_R = 32
FIR_D = 4
FRAME = CIC_R * FIR_D
CIC_RATE = model.FS_HZ / CIC_R
F_OUT = CIC_RATE / FIR_D
DECIM = FRAME
BW = model.BW_HZ
FIRST_FOLD = F_OUT - BW
STOP_DB = 80.0
RIPPLE_DB = 0.1
ALIAS_DBFS = -78.0
FOLD_LIMIT = model.ALIAS_MAX_FRAC_OF_BUDGET * model.P_N_TOTAL
FIR_SCALE = 1 << 18
SAMPLE_MASK = (1 << 21) - 1
HALF = (4, 13, 16, -8, -67, -126, -98, 92, 400, 589, 333, -495, -1525, -1902,
        -794, 1787, 4473, 4964, 1516, -5292, -11799, -12499, -3026, 16703,
        41283, 61709, 69642)
TAPS = HALF + HALF[::-1][1:]
R_STRESS = Fraction(3, 10)
COUNTEREXAMPLES = ((Fraction(3, 1535), 1535), (Fraction(4, 2047), 24564),
                   (Fraction(3, 3071), 3071), (Fraction(6, 3071), 12284))
EDGE_ORBIT = (Fraction(511, 261631), 784893)
LONG_WORDS = 1 << 17  # DR-0001 section 4 long record
EDGE_REACH_HZ = 4 * F_OUT / LONG_WORDS  # main lobe of the 4-term window
QUANT_SHARE_V2 = model.SHARE["quantization"] * model.P_N_TOTAL


def design_fir(n=53, weight=0.01, stop=FIRST_FOLD, pieces=16):
    from scipy.signal import firls
    kn = np.linspace(0, BW, pieces + 1)
    droop = 1.0 / cic_gain(kn)
    bands, desired, weights = [], [], []
    for i in range(pieces):
        bands += [kn[i], kn[i + 1]]
        desired += [droop[i], droop[i + 1]]
        weights.append(1.0)
    bands += [stop, CIC_RATE / 2]
    desired += [0.0, 0.0]
    weights.append(weight)
    h = firls(n, bands, desired, weight=weights, fs=CIC_RATE)
    half = (n + 1) // 2
    c = np.round(h[:half] * FIR_SCALE).astype(np.int64)
    c[-1] += FIR_SCALE - (2 * c[:-1].sum() + c[-1])
    return tuple(int(v) for v in np.concatenate([c, c[::-1][1:]]))


def cic_gain(f):
    f = np.asarray(f, dtype=float)
    out = np.ones_like(f)
    nz = f != 0
    x = np.pi * f[nz] / model.FS_HZ
    out[nz] = (np.sin(CIC_R * x) / (CIC_R * np.sin(x))) ** 4
    return out


def fir_zero_phase(f, taps=TAPS):
    w = math.tau * np.asarray(f, dtype=float) / CIC_RATE
    taps = np.asarray(taps, dtype=float)
    center = (len(taps) - 1) // 2
    k = np.arange(center)
    return (taps[center]
            + 2 * (taps[:center] * np.cos(np.outer(w, center - k))).sum(axis=1)) / FIR_SCALE


def chain_db(f, taps=TAPS):
    f = np.asarray(f, dtype=float)
    fa = np.abs((f + CIC_RATE / 2) % CIC_RATE - CIC_RATE / 2)
    return 20 * np.log10(np.maximum(cic_gain(f) * np.abs(fir_zero_phase(fa, taps)), 1e-300))


def folding_set(f):
    f = np.asarray(f, dtype=float)
    r = np.abs((f + F_OUT / 2) % F_OUT - F_OUT / 2)
    return (f > BW) & ((r <= BW) | (r >= FIRST_FOLD))


def response_check():
    fp = np.arange(0, BW + 1, 2.0)
    g = chain_db(fp)
    grid = np.arange(0, model.FS_HZ / 2 + 1, 50.0)
    att = -chain_db(grid)
    fold = folding_set(grid)
    k = np.flatnonzero(fold)[att[fold].argmin()]
    fine = np.arange(max(BW, grid[k] - 100), min(model.FS_HZ / 2, grid[k] + 100) + 0.5, 1.0)
    fine = fine[folding_set(fine)]
    fatt = -chain_db(fine)
    other = att[(grid >= FIRST_FOLD) & ~fold]
    trans = np.arange(9000, FIRST_FOLD, 1000.0)
    return {"ripple_db": float(g.max() - g.min()), "passband_min_db": float(g.min()),
            "passband_max_db": float(g.max()), "dc_gain_db": float(g[0]),
            "stopband_min_db": float(fatt.min()), "stopband_min_at_hz": float(fine[fatt.argmin()]),
            "nonfolding_min_db": float(other.min()), "nonfolding_min_at_hz": float(grid[(grid >= FIRST_FOLD) & ~fold][other.argmin()]),
            "grid_hz": 50.0, "transition_hz": [float(v) for v in trans],
            "transition_db": [float(v) for v in -chain_db(trans)],
            "fir_max_abs": int(max(abs(t) for t in TAPS)), "tap_sum": int(sum(TAPS)), "taps": len(TAPS)}


def kernel():
    k = np.ones(1)
    for _ in range(4):
        k = np.convolve(k, np.ones(CIC_R))
    return k[::-1] / 2 ** 20


def chain_response(freq, taps=TAPS):
    freq = np.asarray(freq, dtype=float)
    ht = np.asarray(taps, dtype=float)[::-1] / FIR_SCALE
    # The closed-form boxcar response preserves deep CIC nulls where summing
    # the complex impulse response loses precision. Include the register delay.
    w = math.tau * freq / model.FS_HZ
    cic = cic_gain(freq) * np.exp(-1j * w * (5 + 4 * (CIC_R - 1) / 2))
    out = np.empty(len(freq), dtype=complex)
    step = 65536
    for a in range(0, len(freq), step):
        batch = slice(a, a + step)
        fir = (np.exp(-1j * np.outer(w[batch], CIC_R * np.arange(len(ht)))) * ht).sum(axis=1)
        out[batch] = cic[batch] * fir
    return out


def periodic_orbit(level, coef, bound):
    b1, a1, c1, a2 = (Fraction(coef[k]) for k in ("b1", "a1", "c1", "a2"))
    lcm = math.lcm(b1.denominator, a1.denominator, c1.denominator, a2.denominator)
    scale = lcm * lcm * level.denominator
    su = scale * b1.numerator * level.numerator // (b1.denominator * level.denominator)
    sa1 = scale * a1.numerator // a1.denominator
    sa2 = scale * a2.numerator // a2.denominator
    x1 = x2 = 0
    seen = {}
    bits = []
    for i in range(bound):
        state = (x1, x2)
        if state in seen:
            return np.array(bits[seen[state]:i], dtype=np.int8), seen[state], i - seen[state]
        seen[state] = i
        if x2 >= 0:
            bits.append(1)
            x2 += x1 * c1.numerator // c1.denominator - sa2
            x1 += su - sa1
        else:
            bits.append(-1)
            x2 += x1 * c1.numerator // c1.denominator + sa2
            x1 += su + sa1
    return None, bound, 0


def output_lines(bits_period, taps=TAPS, out_decim=DECIM, oob_only=False):
    """Frequencies and two-sided bin powers (V^2) of the decimated periodic record."""
    p = len(bits_period)
    y = np.fft.rfft(bits_period.astype(float))
    ks = np.arange(len(y))
    freq = ks * model.FS_HZ / p
    if oob_only:
        y = np.where(freq <= BW, 0.0, y)
    lines = y * chain_response(freq, taps)
    m = (out_decim * ks) % p
    out = np.zeros(p, dtype=complex)
    np.add.at(out, m[1:], lines[1:])
    np.add.at(out, (-m[1:]) % p, np.conj(lines[1:]))
    out[m[0]] += lines[0]
    fm = np.arange(p) * model.FS_HZ / (out_decim * p)
    return fm, np.abs(out) ** 2 / p ** 2 * model.V_REF_V ** 2


def folded_spectrum(bits_period, taps=TAPS, out_decim=DECIM, oob_only=False):
    p = len(bits_period)
    fm, power = output_lines(bits_period, taps, out_decim, oob_only)
    nyquist = model.FS_HZ / (2 * out_decim)
    pos = (fm > 0) & (fm <= BW) & (fm < nyquist)
    total = 2 * float(power[pos].sum())
    if p % 2 == 0 and nyquist <= BW:
        total += float(power[p // 2])
    if oob_only:
        # With the wanted input removed, output DC holds only content folded
        # from above 8 kHz (DR-0002 section 3). One bin, so counted once.
        total += float(power[0])
    return total


def estimator_fraction(freq, words=LONG_WORDS):
    """Share of a line's windowed power that the DR-0001 section 4 sum (bins <= L/4) keeps."""
    n = np.arange(words)
    a = math.tau * n / words
    window = 0.35875 - 0.48829 * np.cos(a) + 0.14128 * np.cos(2 * a) - 0.01168 * np.cos(3 * a)
    power = np.abs(np.fft.fft(window * np.exp(1j * math.tau * freq / F_OUT * n))) ** 2
    return float(power[:words // 4 + 1].sum() / power.sum())


def near_edge_cases(quick):
    """DC levels p/(512 h p - m), whose h-th idle-line harmonic lies just above 8 kHz."""
    ps = (63, 511) if quick else (63, 127, 255, 511, 1023)
    hms = ((1, 1),) if quick else ((1, 1), (1, 2), (1, 3), (2, 1))
    levels = sorted({Fraction(p, 512 * h * p - m) for p in ps for h, m in hms})
    return [(sign * level, name) for level in levels for sign in (1, -1) for name in ("nominal", "r=3/10")]


def near_edge_check(quick):
    """Lines above 8 kHz that stay there (not folded) but are within the estimator's reach."""
    rows, pending = [], []
    for level, name in near_edge_cases(quick):
        coef = stress_coef(R_STRESS) if name == "r=3/10" else exact_coef(model.COEF)
        bits, _, period = periodic_orbit(level, coef, 8 * level.denominator + 16)
        if bits is None:
            pending.append(f"{level} V_REF, {name}")
            continue
        fm, power = output_lines(bits)
        idx = np.flatnonzero((fm > BW) & (fm <= BW + EDGE_REACH_HZ))
        if not len(idx):
            continue
        k = idx[power[idx].argmax()]
        rows.append({"case": f"{level} V_REF, {name}", "period": period, "line_hz": float(fm[k]),
                     "line_v2": 2 * float(power[k]), "above_8k_v2": 2 * float(power[idx].sum())})
    rows.sort(key=lambda r: -r["above_8k_v2"])
    worst = rows[0]
    share = estimator_fraction(worst["line_hz"])
    return {"searched": len(near_edge_cases(quick)), "pending": pending, "reach_hz": EDGE_REACH_HZ,
            "with_line": len(rows), "worst": worst, "estimator_fraction": share,
            "estimator_v2": share * worst["line_v2"], "rows": rows[:8],
            "over_fold_limit": sum(r["above_8k_v2"] > FOLD_LIMIT for r in rows),
            "quantization_share_v2": QUANT_SHARE_V2}


def decimate(bits, taps=TAPS, rounded=True):
    d = (np.asarray(bits) > 0).astype(np.uint32)
    i1 = np.cumsum(d, dtype=np.uint32)
    i2 = np.concatenate([[0], np.cumsum(i1, dtype=np.uint32)[:-1]])
    i3 = np.concatenate([[0], np.cumsum(i2, dtype=np.uint32)[:-1]])
    i4 = np.concatenate([[0], np.cumsum(i3, dtype=np.uint32)[:-1]])
    n = len(d)
    imax = (n - 31) // CIC_R
    pt = np.zeros(imax + 5, dtype=np.int64)
    pt[4:] = i4[CIC_R * np.arange(imax + 1) + 30].astype(np.int64) & SAMPLE_MASK
    x = pt[4:] - 4 * pt[3:-1] + 6 * pt[2:-2] - 4 * pt[1:-3] + pt[:-4]
    x = (x & SAMPLE_MASK) - (1 << 19)
    jmax = (n - len(taps)) // FRAME
    if jmax < 0:
        return np.zeros(0, dtype=np.int64)
    j = np.arange(jmax + 1)
    mac = np.zeros(jmax + 1, dtype=np.int64)
    for k, c in enumerate(taps):
        xi = FRAME // CIC_R * j - 1 - k
        mac += c * np.where(xi >= 0, x[np.maximum(xi, 0)], 0)
    if rounded:
        return np.clip((mac + (1 << 21)) >> 22, -32768, 32767)
    return mac


def serial_edges(bits, taps=TAPS, reset_edges=(), rounded=True):
    strobe_fc = len(taps)  # upstream: dout loads one clock after the last product
    for edge, bit in enumerate(bits):
        reset = edge in reset_edges
        if edge == 0 or reset:
            fc = mac = dout = 0
            i1 = i2 = i3 = i4 = 0
            combs = [0] * 4
            history = [0] * (len(taps) + (len(taps) - 1) // CIC_R)
        if reset:
            yield dout, False
            continue
        if fc < len(taps):
            sample = history[fc + fc // CIC_R]
            mac = taps[fc] * sample if fc == 0 else mac + taps[fc] * sample
        valid = fc == strobe_fc
        if valid:
            dout = int(max(-32768, min(32767, (mac + (1 << 21)) >> 22))) if rounded else mac
        if fc % CIC_R == CIC_R - 1:
            value = i4
            for stage in range(4):
                value, combs[stage] = (value - combs[stage]) & SAMPLE_MASK, value
            history = [value - (1 << 19)] + history[:-1]
        i1, i2, i3, i4 = ((i1 + (bit > 0)) & SAMPLE_MASK, (i2 + i1) & SAMPLE_MASK,
                          (i3 + i2) & SAMPLE_MASK, (i4 + i3) & SAMPLE_MASK)
        fc = (fc + 1) % FRAME
        yield dout, valid


def model_check():
    rng = np.random.default_rng(20261224)
    bits = np.where(rng.random(8192) < 0.5, 1, -1)
    serial = [(e, d, v) for e, (d, v) in enumerate(serial_edges(bits))]
    words = [d for _, d, v in serial if v]
    edges = [e for e, _, v in serial if v]
    fast = decimate(bits).tolist()
    strobe = edges[:4] == [53, 181, 309, 437] and all(b - a == FRAME for a, b in zip(edges, edges[1:]))
    steps = decimate(np.concatenate([np.full(4096, 1), np.full(4096, -1)]))
    pattern = np.tile(np.concatenate([np.ones(9), np.zeros(7)]), 256)
    code_hi = int(decimate(pattern)[-1])
    code_lo = int(decimate(1 - pattern)[-1])
    impulse = decimate(np.concatenate([[1], np.zeros(4095, dtype=int)]), rounded=False) - decimate(np.zeros(4096, dtype=int), rounded=False)
    touched = int(np.flatnonzero(impulse != 0).max()) + 1
    reset = [(e, d) for e, (d, v) in enumerate(serial_edges(bits, reset_edges=(3000,))) if v and e > 3000]
    fresh = decimate(bits[3001:]).tolist()
    level = Fraction(12, 125)
    orbit, _, period = periodic_orbit(level, exact_coef(model.COEF), 4000)
    tiled = np.tile(orbit, 150)
    tail = decimate(tiled, rounded=False)[-period:].astype(float) / 2 ** 37
    spec = 2 * np.abs(np.fft.rfft(tail)) ** 2 / period ** 2 * model.V_REF_V ** 2
    fm = np.arange(len(spec)) * F_OUT / period
    timedomain = float(spec[(fm > 0) & (fm < BW)].sum())
    spectral = folded_spectrum(orbit)
    return {"spectrum_vs_time_v2": [spectral, timedomain], "orbit_period": period,
            "words_equal": words == fast, "strobe_ok": bool(strobe), "first_strobe_edge": edges[0],
            "strobe_period_edges": FRAME, "words": len(words),
            "step_codes": [int(steps.max()), int(steps[-1])], "pattern_codes": [code_hi, code_lo],
            "impulse_last_word": touched, "reset_restarts": [d for _, d in reset] == fresh,
            "serial_unrounded_equal": [d for d, v in serial_edges(bits[:1024], rounded=False) if v]
            == decimate(bits[:1024], rounded=False).tolist()}


def exact_coef(coef):
    return {k: Fraction(v).limit_denominator(10 ** 6) for k, v in coef.items()}


def stress_coef(ratio):
    coef = exact_coef(model.COEF)
    coef["c1"] = ratio * coef["a2"] / coef["a1"]
    return coef


def dc_cases(quick):
    cases = []
    for level, bound in COUNTEREXAMPLES:
        for sign in (1, -1):
            cases.append((f"{sign * level} V_REF, r=3/10", sign * level, stress_coef(R_STRESS), 2 * bound + 16, True))
    cases.append((f"{EDGE_ORBIT[0]} V_REF, r=3/10", EDGE_ORBIT[0], stress_coef(R_STRESS), 2 * EDGE_ORBIT[1] + 16, True))
    for level, bound in ((Fraction(12, 125), 4000), (Fraction(37, 169), 4064),
                         (Fraction(90, 127), 4064), (Fraction(-90, 127), 4064)):
        cases.append((f"{level} V_REF, nominal", level, exact_coef(model.COEF), bound, True))
    dens = (125, 127, 169) if quick else (113, 116, 125, 127, 169, 511)
    for q in dens:
        for p in range(-4 * q // 5, 4 * q // 5 + 1):
            level = Fraction(p, q)
            if abs(level) <= model.DC_MAX:
                cases.append((f"{level} V_REF, nominal", level, exact_coef(model.COEF), 16 * q, False))
    for k in range(-64, 65):
        for ratio, name in ((None, "nominal"), (R_STRESS, "r=3/10")):
            cases.append((f"{Fraction(k, 80)} V_REF, {name}", Fraction(k, 80),
                          exact_coef(model.COEF) if ratio is None else stress_coef(ratio), 8192, False))
    return cases


def dc_check(quick):
    cases = dc_cases(quick)
    worst = (0.0, None, 0)
    rows = []
    pending = []
    controls = []
    for name, level, coef, bound, key in cases:
        bits, start, period = periodic_orbit(level, coef, bound)
        if bits is None:
            pending.append(name)
            continue
        fold = folded_spectrum(bits, oob_only=True)
        total = folded_spectrum(bits)
        control = folded_spectrum(bits, out_decim=2 * DECIM)
        if fold > worst[0]:
            worst = (fold, name, period)
        if key:
            rows.append((name, start, period, fold, total, control))
            controls.append(control)
    return {"worst_fold_v2": worst[0], "worst_case": worst[1], "worst_period": worst[2],
            "graded": len(cases) - len(pending), "pending": pending, "rows": rows,
            "control_worst_v2": max(controls), "control_min_v2": min(controls), "limit_v2": FOLD_LIMIT,
            "pass": worst[0] <= FOLD_LIMIT and not pending}


def tone_check(quick):
    n = 1 << (14 if quick else 18)
    u = model.tone(0.8, n // 4096, n)
    bits, *_ = model.loop(u, model.COEF)
    psd_raw = model.spectrum(bits)
    psd = np.array(psd_raw) * model.V_REF_V ** 2
    df = model.bin_width(psd_raw)
    freqs = np.arange(len(psd)) * df
    gain = 10 ** (chain_db(freqs) / 20)
    fold = freqs >= FIRST_FOLD
    planning = float((psd[fold] * gain[fold] ** 2).sum())
    k0 = round(model.F_TONE_HZ * n / model.FS_HZ)
    pq = model.sqnr(psd_raw, k0)[1] * model.V_REF_V ** 2
    lsb = (model.V_REF_V / 32768) ** 2 / 12
    words = decimate(bits)[16:]
    nkeep = min(4096, 32 * (len(words) // 32))
    if nkeep < 32:
        raise ValueError("not enough output words")
    keep = words[-nkeep:].astype(float) / 32768
    spec = np.fft.rfft(keep)
    m = np.arange(len(spec))
    fm = m * F_OUT / len(keep)
    tone_bin = nkeep // 32
    inband = (fm > 0) & (fm < BW) & (np.abs(m - tone_bin) > 2)
    power = 2 * np.abs(spec) ** 2 / len(keep) ** 2 * model.V_REF_V ** 2
    out_noise = float(power[inband].sum())
    return {"n_clocks": n, "planning_fold_v2": planning, "p_q_v2": pq, "pcm_lsb_v2": lsb,
            "output_inband_noise_v2": out_noise, "output_inband_bins": int(inband.sum()), "pcm_lsb_inband_v2": lsb / 2,
            "output_tone_amplitude": float(2 * abs(spec[tone_bin]) / len(keep)), "limit_v2": FOLD_LIMIT,
            "pass": planning <= FOLD_LIMIT and abs(out_noise - pq - lsb / 2) <= 0.25 * (pq + lsb / 2) + FOLD_LIMIT}


def run_adc(u):
    bits, *_ = model.loop(u, model.COEF)
    return decimate(bits)


def blocker_check():
    words = 4096
    clocks = 2 * words * FRAME
    idx = np.arange(clocks)
    wanted = 10 ** (-3 / 20) * np.sin(math.tau * 256 * idx / clocks)
    b25 = 10 ** (-20 / 20) * np.sin(math.tau * 6400 * idx / clocks)
    b15 = 10 ** (-20 / 20) * np.sin(math.tau * 3840 * idx / clocks)
    cases = (("25 kHz blocker only", b25), ("15 kHz blocker only", b15), ("wanted only", wanted),
             ("25 kHz blocker + wanted", wanted + b25), ("15 kHz blocker + wanted", wanted + b15))
    out = {name: run_adc(sig)[words:] for name, sig in cases}
    fm = np.arange(words // 2 + 1) * F_OUT / words
    inband = (fm > 0) & (fm < BW) & (np.abs(fm - 1000) > 1e-6)
    res = {}
    for name in out:
        amp = 2 * np.abs(np.fft.rfft(out[name].astype(float) / 32768)) / words
        row = {"inband_peak_dbfs": float(20 * np.log10(amp[inband].max())),
               "tone_dbfs": float(20 * np.log10(amp[128])), "line_7k_dbfs": float(20 * np.log10(amp[896])),
               "line_15k_dbfs": float(20 * np.log10(amp[1920]))}
        if name.endswith("+ wanted"):
            diff = out[name].astype(float) - out["wanted only"].astype(float)
            damp = 2 * np.abs(np.fft.rfft(diff / 32768)) / words
            row["paired_inband_peak_dbfs"] = float(20 * np.log10(damp[inband].max()))
            row["paired_7k_dbfs"] = float(20 * np.log10(damp[896]))
        res[name] = row
    alias25 = max(res["25 kHz blocker only"]["inband_peak_dbfs"],
                  res["25 kHz blocker + wanted"]["paired_inband_peak_dbfs"])
    alias15 = res["15 kHz blocker + wanted"]["paired_inband_peak_dbfs"]
    return {"cases": res, "words": words, "alias_25k_dbfs": alias25, "alias_15k_dbfs": alias15,
            "limit_dbfs": ALIAS_DBFS, "pass": max(alias25, alias15) <= ALIAS_DBFS}


def sci(v):
    return f"{v:.4e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--write-record")
    args = ap.parse_args()
    t0 = datetime.datetime.now(datetime.timezone.utc)
    out = []
    def say(s=""):
        out.append(s)
    res = {"generated_utc": t0.strftime("%Y-%m-%dT%H:%M:%SZ"), "quick": args.quick,
           "python": platform.python_version(), "numpy": np.__version__}
    try:
        import scipy
        res["scipy"] = scipy.__version__
    except ImportError:
        scipy = None
    gates = {}
    kind = "quick" if args.quick else "full"
    say(f"# Decimator selection check — {kind} run, {res['generated_utc']}")
    say()
    say(f"Chain: CIC order 4, R = {CIC_R} ({CIC_RATE / 1e3:g} kS/s), {len(TAPS)}-tap symmetric FIR "
        f"decimating by {FIR_D} to {F_OUT / 1e3:g} kS/s. Total ratio {DECIM}. Passband 0-{BW / 1e3:g} kHz. "
        f"First folding frequency {FIRST_FOLD / 1e3:g} kHz. Folded-noise limit {sci(FOLD_LIMIT)} V².")
    say()
    regen = design_fir() if scipy else None
    gates["regen"] = regen is None or regen == TAPS
    say(f"- regen: {'PASS' if gates['regen'] else 'FAIL'} (scipy {res.get('scipy', 'missing')}; the regenerated "
        f"taps {'equal' if regen == TAPS else 'differ from'} the committed integers)")
    resp = response_check()
    gates["response"] = (resp["ripple_db"] <= RIPPLE_DB and resp["dc_gain_db"] == 0.0
                         and resp["stopband_min_db"] >= STOP_DB)
    say(f"- response: {'PASS' if gates['response'] else 'FAIL'} ripple {resp['ripple_db']:.4f} dB "
        f"({resp['passband_min_db']:.4f} to {resp['passband_max_db']:.4f} dB), DC gain {resp['dc_gain_db']:.1f} dB, "
        f"whole-chain attenuation minimum {resp['stopband_min_db']:.2f} dB at {resp['stopband_min_at_hz']:.0f} Hz "
        f"over every folding frequency ({FIRST_FOLD / 1e3:g} kHz offset from each 0 or {F_OUT / 1e3:g} kHz multiple) "
        f"to 2.048 MHz; non-folding minimum {resp['nonfolding_min_db']:.2f} dB at {resp['nonfolding_min_at_hz'] / 1e3:.1f} kHz")
    say(f"  transition-band chain attenuation (dB): " + ", ".join(
        f"{f / 1e3:g} kHz {a:.2f}" for f, a in zip(resp["transition_hz"], resp["transition_db"])))
    say(f"  coefficients: {len(TAPS)} taps, {len(HALF)} distinct, max |c| = {resp['fir_max_abs']} at scale 2^-18 "
        f"(18-bit signed), sum {resp['tap_sum']} = 2^18")
    mod = model_check()
    gates["model"] = (abs(mod["spectrum_vs_time_v2"][0] - mod["spectrum_vs_time_v2"][1]) <= 1e-6 * mod["spectrum_vs_time_v2"][1]
                      and mod["words_equal"] and mod["strobe_ok"] and mod["serial_unrounded_equal"]
                      and mod["step_codes"] == [32767, -32768] and mod["pattern_codes"] == [4096, -4096]
                      and mod["reset_restarts"] and mod["impulse_last_word"] == 15)
    say(f"- model: {'PASS' if gates['model'] else 'FAIL'} vectorized = serial on {mod['words']} words; first strobe "
        f"edge {mod['first_strobe_edge']}, one every {mod['strobe_period_edges']} clocks; all-ones/all-zeros "
        f"{mod['step_codes']}; nine-of-sixteen patterns {mod['pattern_codes']}; edge-0 impulse last affects word "
        f"{mod['impulse_last_word']}; reset restarts the schedule: {mod['reset_restarts']}; spectral = time-domain "
        f"in-band power on the 12/125 V_REF orbit: {sci(mod['spectrum_vs_time_v2'][0])} vs {sci(mod['spectrum_vs_time_v2'][1])} V²")
    dc = dc_check(args.quick)
    gates["dc"] = dc["pass"]
    gates["control"] = dc["control_min_v2"] > FOLD_LIMIT
    say(f"- dc: {'PASS' if gates['dc'] else 'FAIL'} {dc['graded']} exact periodic orbits graded, "
        f"{len(dc['pending'])} without a period inside the bound; worst folded {sci(dc['worst_fold_v2'])} V² at "
        f"{dc['worst_case']} (period {dc['worst_period']} clocks) vs limit {sci(FOLD_LIMIT)} V²")
    say(f"- control: {'PASS' if gates['control'] else 'FAIL'} the counterexample orbits decimated to 16 kS/s fold "
        f"{sci(dc['control_min_v2'])} to {sci(dc['control_worst_v2'])} V², above the limit")
    say()
    say("| Orbit | Transient (clocks) | Period (clocks) | Folded into 0-8 kHz at 32 kS/s (V²) | "
        "Total 0-8 kHz excl. DC at 32 kS/s (V²) | Folded into 0-8 kHz at 16 kS/s (V²) |")
    say("|---|---:|---:|---:|---:|---:|")
    for name, start, period, fold, total, control in dc["rows"]:
        say(f"| {name} | {start} | {period} | {sci(fold)} | {sci(total)} | {sci(control)} |")
    say()
    edge = near_edge_check(args.quick)
    say(f"- near-edge (reported, not a gate): {edge['searched']} targeted DC cases, {len(edge['pending'])} without a "
        f"period inside the bound; {edge['with_line']} have a line in (8000, {BW + edge['reach_hz']:.3f}] Hz. It is not "
        f"folded, so row 3.5 does not count it. Largest: {sci(edge['worst']['line_v2'])} V² at "
        f"{edge['worst']['line_hz']:.4f} Hz, {edge['worst']['case']}; the DR-0001 section 4 sum (bins <= L/4, "
        f"L = 2^17) keeps {edge['estimator_fraction']:.3f} of it, {sci(edge['estimator_v2'])} V², against a "
        f"quantization share of {sci(edge['quantization_share_v2'])} V². {edge['over_fold_limit']} cases exceed "
        f"{sci(FOLD_LIMIT)} V² above 8 kHz. The search is targeted and gives no bound.")
    say()
    say("| Near-edge case | Period (clocks) | Line (Hz) | Power in (8000 Hz, +reach] (V²) |")
    say("|---|---:|---:|---:|")
    for r in edge["rows"]:
        say(f"| {r['case']} | {r['period']} | {r['line_hz']:.4f} | {sci(r['above_8k_v2'])} |")
    say()
    tone = tone_check(args.quick)
    gates["tone"] = tone["pass"]
    say(f"- tone: {'PASS' if gates['tone'] else 'FAIL'} -2 dBFS 1 kHz, {tone['n_clocks']} clocks: planning fold from "
        f"the bitstream PSD {sci(tone['planning_fold_v2'])} V²; in-band quantization noise of the bitstream "
        f"{sci(tone['p_q_v2'])} V²; 16-bit rounding noise {sci(tone['pcm_lsb_v2'])} V² over 0-16 kHz, "
        f"{sci(tone['pcm_lsb_inband_v2'])} V² in band; decimated output in-band noise excluding the tone "
        f"{sci(tone['output_inband_noise_v2'])} V² over {tone['output_inband_bins']} bins; "
        f"output tone amplitude {tone['output_tone_amplitude']:.5f}. Quantization only: no thermal noise.")
    if not args.quick:
        blk = blocker_check()
        gates["blocker"] = blk["pass"]
        say(f"- blocker: {'PASS' if gates['blocker'] else 'FAIL'} worst 25 kHz complete alias "
            f"{blk['alias_25k_dbfs']:.2f} dBFS; 15 kHz blocker-induced in-band error {blk['alias_15k_dbfs']:.2f} dBFS; "
            f"limit {ALIAS_DBFS:.0f} dBFS; {blk['words']} retained words per capture")
        say()
        say("| Case | In-band peak (dBFS) | 1 kHz tone (dBFS) | 7 kHz bin, the 25 kHz alias (dBFS) | 15 kHz line (dBFS) | "
            "Paired in-band error (dBFS) |")
        say("|---|---:|---:|---:|---:|---:|")
        for name, r in blk["cases"].items():
            say(f"| {name} | {r['inband_peak_dbfs']:.2f} | {r['tone_dbfs']:.2f} | {r['line_7k_dbfs']:.2f} | "
                f"{r['line_15k_dbfs']:.2f} | {r.get('paired_inband_peak_dbfs', float('nan')):.2f} |")
        res["blocker"] = blk
    res.update({"gates": gates, "pass": all(gates.values()), "response": resp, "model": mod, "dc": dc,
                "tone": tone, "near_edge": edge, "f_out_hz": F_OUT, "decim": DECIM, "first_fold_hz": FIRST_FOLD,
                "taps": list(TAPS), "discard_words": mod["impulse_last_word"],
                "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
                "modulator_check_sha256": hashlib.sha256(open(model.__file__, "rb").read()).hexdigest()})
    say()
    say("```json")
    say(json.dumps(res, indent=1, sort_keys=True, default=str))
    say("```")
    text = "\n".join(out) + "\n"
    sys.stdout.write(text)
    if args.write_record:
        try:
            head = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], capture_output=True,
                                  text=True, check=True).stdout.strip()
        except Exception:
            head = "nogit"
        rid = f"{t0.strftime('%Y%m%d-%H%M%S')}-{head}"
        path = args.write_record
        if not path.endswith(".md"):
            os.makedirs(path, exist_ok=True)
            path = os.path.join(path, f"{rid}.md")
        body = text.replace(
            f"# Decimator selection check — {kind} run, {res['generated_utc']}",
            f"# Decimator selection check {rid}\n\n- **Record id**: {rid} (git short SHA of HEAD when run; the "
            f"script's own sha256 is in the JSON block)\n- **Kind**: characterization, behavioral model, ideal loop\n"
            f"- **Run**: {kind}, {res['generated_utc']}\n- **Reproduce**: `uv run --no-project --with numpy=="
            f"{np.__version__} --with scipy=={res.get('scipy', 'X')} python -B "
            f"sim/behavioral/decimator_selection.py{' --quick' if args.quick else ''}`\n"
            f"- **Verdict**: {'PASS' if res['pass'] else 'FAIL'}")
        with open(path, "x", encoding="utf-8") as fh:
            fh.write(body)
        sys.stderr.write(f"record written: {path}\n")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
