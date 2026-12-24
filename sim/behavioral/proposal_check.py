#!/usr/bin/env python3
"""Supplemental specification feasibility check for the loop and decimator.

Use the ideal loop and one candidate symmetric integer FIR. The checks give
planning evidence for issues #2 and #3; they have no circuit or RTL model.
"""
import cmath
import hashlib
import math
from pathlib import Path

import modulator_check as model

from fir_taps import FIR_SCALE, ORIGINAL_TAPS, TAPS

CIC_R = 32
CIC_REGISTER_DELAY = 4  # three interstage registers and the pre-edge comb read
FIR_RATE = model.FS_HZ / CIC_R
MATCH_GAIN = (0.95, 0.975, 1.0, 1.025, 1.05)
R_NOM = model.COEF['a1'] * model.COEF['c1'] / model.COEF['a2']
R_MIN = R_NOM * 0.9 * 0.9 / 1.1
R_MAX = R_NOM * 1.1 * 1.1 / 0.9
R_GRID = sorted({R_MIN + (R_MAX - R_MIN) * i / 8 for i in range(9)} | {R_NOM})
Q_LIMIT = model.SHARE['quantization'] * model.P_N_TOTAL
FOLD_LIMIT = model.ALIAS_MAX_FRAC_OF_BUDGET * model.P_N_TOTAL
N_CLOCKS = 1 << 18


def cic_gain(f):
    if f == 0:
        return 1.0
    x = math.pi * f / model.FS_HZ
    return (math.sin(CIC_R * x) / (CIC_R * math.sin(x))) ** 4


def fir_gain(f, taps=TAPS):
    # Use the zero-phase response of the symmetric coefficients.
    w = math.tau * f / FIR_RATE
    center = (len(taps) - 1) / 2
    half = len(taps) // 2
    gain = 2 * sum(taps[k] * math.cos(w * (center - k)) for k in range(half))
    if len(taps) % 2:
        gain += taps[half]
    return abs(gain) / FIR_SCALE


def gain_db(gain):
    return 20 * math.log10(max(gain, 1e-300))


def mask_db(f):
    return min(80.0, -0.1 + 80.1 * (f - model.BW_HZ) / 16000)


def margin_db(f):
    return -gain_db(cic_gain(f) * fir_gain(f)) - mask_db(f)


def response_check():
    """Five-hertz grid, then refine local extrema and the mask boundaries."""
    step = 5
    period = int(FIR_RATE / step)
    fir = [fir_gain(i * step) for i in range(period // 2 + 1)]
    edge = int(model.BW_HZ / step)
    stop = int(24000 / step)
    last = int(model.FS_HZ / 2 / step)
    passband = [gain_db(cic_gain(i * step) * fir[i]) for i in range(edge + 1)]
    pb_min, pb_max = min(passband), max(passband)
    for i in range(1, edge):
        if (passband[i] <= min(passband[i - 1], passband[i + 1]) or
                passband[i] >= max(passband[i - 1], passband[i + 1])):
            values = [gain_db(cic_gain(f) * fir_gain(f))
                      for f in (i * step + k / 10 for k in range(-50, 51))]
            pb_min = min(pb_min, min(values))
            pb_max = max(pb_max, max(values))
    margins = []
    for i in range(edge, last + 1):
        f = i * step
        j = i % period
        db = gain_db(cic_gain(f) * fir[min(j, period - j)])
        margins.append(-db - mask_db(f))
    worst = min((value, (i + edge) * step) for i, value in enumerate(margins))
    # Include the right-hand limit at 8 kHz, the join at 24 kHz, and Nyquist.
    candidates = {edge, stop, last}
    for i in range(1, len(margins) - 1):
        if margins[i] <= min(margins[i - 1], margins[i + 1]):
            candidates.add(i + edge)
    for i in sorted(candidates):
        for k in range(-50, 51):
            f = i * step + k / 10
            if model.BW_HZ <= f <= model.FS_HZ / 2:
                worst = min(worst, (margin_db(f), f))
    return pb_min, pb_max, worst


def windowed_bins(samples):
    """One-sided complex DFT bins with unit-RMS periodic Hann normalization."""
    n = len(samples)
    w = math.tau / n
    scale = 1 / (n * math.sqrt(3 / 8))
    bins = model.fft_radix2([
        complex(sample * (0.5 - 0.5 * math.cos(w * i)))
        for i, sample in enumerate(samples)
    ])
    return [value * scale for value in bins[:n // 2 + 1]]


def periodic_bins(samples):
    """One-sided complex DFT bins of a periodic record, no window.

    Exact for a record that is a whole number of periods of its content, so
    a line at bin k lands only in bin k and the 8 kHz edge is unambiguous.
    """
    n = len(samples)
    if n < model.DECIM or n & (n - 1):
        raise ValueError("the periodic record must contain a power of two clocks and at least one PCM frame")
    bins = model.fft_radix2([complex(sample) for sample in samples])
    return [value / n for value in bins[:n // 2 + 1]]


def fold_response(n, taps=TAPS):
    """Quantized chain response, including the phase of the output strobe."""
    if n < model.DECIM or n & (n - 1):
        raise ValueError("the periodic record must contain a power of two clocks and at least one PCM frame")
    size = n // CIC_R
    # Circular filtering wraps every tap into the CIC period. A periodic
    # replay can be shorter than the FIR, so accumulate overlapping taps.
    circular = [0j] * size
    for index, tap in enumerate(taps):
        circular[index % size] += tap / FIR_SCALE
    fir = model.fft_radix2(circular)
    # The pinned register order delays the four moving averages by another
    # four input clocks. The FIR uses the last CIC sample of the preceding
    # frame; circularly retaining indices DECIM-1, 2*DECIM-1, ... gives that
    # sequence, advanced by one output word relative to the serial strobe.
    cic_delay = 2 * (CIC_R - 1) + CIC_REGISTER_DELAY
    phase_step = math.tau * (model.DECIM - 1 - cic_delay) / n
    return [cic_gain(k * model.FS_HZ / n) * fir[k % size] * cmath.exp(1j * phase_step * k)
            for k in range(n // 2 + 1)]


def folded_powers(bins, response):
    """Return total, transition-only and stopband-only powers in DAC units².

    For an exact periodic record, keep bins strictly above 8 kHz. A
    windowed record can redistribute power and phase across the band edge;
    these sums alone do not establish a bound on its physical fold.
    """
    n = 2 * (len(bins) - 1)
    output_size = n // model.DECIM
    first_fold = math.floor(model.BW_HZ * n / model.FS_HZ) + 1
    first_stop = math.ceil(24000 * n / model.FS_HZ)
    transition = [0j] * output_size
    stop = [0j] * output_size
    for k in range(first_fold, len(bins)):
        band = transition if k < first_stop else stop
        value = bins[k] * response[k]
        band[k % output_size] += value
        # A real-input interior bin also contributes its conjugate, even
        # when both land at the same output bin (DC or output Nyquist).
        if k < n // 2:
            band[-k % output_size] += value.conjugate()
    return (sum(abs(a + b) ** 2 for a, b in zip(transition, stop)),
            sum(abs(a) ** 2 for a in transition), sum(abs(b) ** 2 for b in stop))


def folded_verdict(power, *, periodic_record):
    """Grade exact periodic evidence; an unsupported finite record is pending."""
    if not periodic_record:
        return 'PENDING'
    return 'PASS' if power <= FOLD_LIMIT else 'FAIL'


def coherent_alias_cases(taps=TAPS):
    """Judge's two-tone reproduction through the nominal 1-bit loop."""
    period = round(model.FS_HZ / 1000)
    wanted = model.tone(0.8, 1, period)
    blocker_15k = [0.0026342015927499356 / model.V_REF_V *
                   math.cos(math.tau * 15000 * i / model.FS_HZ - 2.035592505524126)
                   for i in range(period)]
    blocker_17k = [0.004974662533492532 / model.V_REF_V *
                   math.cos(math.tau * 17000 * i / model.FS_HZ - 2.7258838600724618)
                   for i in range(period)]
    settle = 32768
    response = fold_response(N_CLOCKS, taps)
    first_fold = math.floor(model.BW_HZ * N_CLOCKS / model.FS_HZ) + 1
    for name, sign in (('reinforcing', 1), ('cancelling', -1)):
        drive = [a + b + sign * c for a, b, c in zip(wanted, blocker_15k, blocker_17k)]
        stream = model.loop(drive * ((settle + N_CLOCKS) // period + 1), model.COEF)[0][settle:]
        bits = stream[:N_CLOCKS]
        first_difference = next(
            (i for i, decision in enumerate(stream[N_CLOCKS:]) if decision != bits[i]), None
        )
        # Replay the retained clocks periodically as an explicit test input.
        # This exact circular grade is for the replay; the free-running loop
        # is not established to repeat this record.
        replays = [(name, bits)]
        if name == 'reinforcing':
            # The review's counterexample holds the strobes fixed and
            # circularly delays the bitstream by 97 input clocks.
            replays.append(('reinforcing, rotated right 97 clocks', bits[-97:] + bits[:-97]))
        for replay_name, replay in replays:
            bins = periodic_bins(replay)
            # The independent-bin estimate drops cross terms between aliases.
            independent = (abs(bins[-1] * response[-1]) ** 2 +
                           2 * sum(abs(bins[k] * response[k]) ** 2
                                   for k in range(first_fold, len(bins) - 1)))
            total, _, _ = folded_powers(bins, response)
            yield replay_name, independent * model.V_REF_V ** 2, total * model.V_REF_V ** 2, first_difference


def sampled_spectral_check():
    response = fold_response(N_CLOCKS)
    tone_bin = round(model.F_TONE_HZ * N_CLOCKS / model.FS_HZ)
    worst_sqnr = (math.inf, None)
    worst_q = (0.0, None)
    worst_fold = (0.0, None, 0.0, 0.0)
    nominal = None
    first_differences = []
    tone_period = round(model.FS_HZ / model.F_TONE_HZ)
    for amp in (0.8, 10 ** (-3 / 20)):
        # Continue the same oscillator and states for one extra tone period.
        # A differing decision disproves repetition of the captured block.
        drive = model.tone(amp, tone_bin + 1, N_CLOCKS + tone_period)
        for g in MATCH_GAIN:
            for r in R_GRID:
                # x1/a1 and x2/a2 make the bitstream depend only on g and r.
                # Hold the state scales fixed here; the separate swing stress
                # test in modulator_check.py exercises the physical ratios.
                coef = dict(model.COEF, b1=model.COEF['a1'] * g,
                            c1=r * model.COEF['a2'] / model.COEF['a1'])
                stream = model.loop(drive, coef)[0]
                bits = stream[:N_CLOCKS]
                for offset, decision in enumerate(stream[N_CLOCKS:]):
                    if decision != bits[offset]:
                        first_differences.append(offset)
                        break
                bins = windowed_bins(bits)
                psd = [2 * abs(value) ** 2 for value in bins]
                psd[0] *= 0.5
                psd[-1] *= 0.5
                signal, noise = model.sqnr(psd, tone_bin)
                key = (amp, g, r)
                scale = (model.V_REF_V / g) ** 2
                q_power = noise * scale
                # Grade the larger of pin-referred and PCM-referred noise
                # so neither reference convention can hide a failed fold limit.
                fold_scale = max(scale, model.V_REF_V ** 2)
                # The Hann spectrum above is for SQNR only. For the fold,
                # define a periodic replay of this finite captured block.
                replay_bins = periodic_bins(bits)
                folded, transition, stop = (p * fold_scale for p in folded_powers(replay_bins, response))
                worst_sqnr = min(worst_sqnr, (10 * math.log10(signal / noise), key))
                worst_q = max(worst_q, (q_power, key))
                worst_fold = max(worst_fold, (folded, key, transition, stop))
                if amp == 0.8 and g == 1.0 and r == R_NOM:
                    nominal = (folded, transition, stop)
    return worst_sqnr, worst_q, worst_fold, nominal, first_differences


def rounded_pcm(mac):
    return max(-32768, min(32767, (mac + (1 << 21)) >> 22))


def pcm_edges(bits, taps=TAPS, reset_edges=(), *, rounded=True):
    """Yield (dout, dout_valid) after each rising edge of the serial FIR/CIC.

    Start in the reset state. At indices in reset_edges the synchronous
    reset takes priority over the input, MAC and output strobe. With
    rounded=False, dout is the full MAC in PCM counts before saturation.
    """
    if not 1 <= len(taps) <= 2 * model.DECIM:
        raise ValueError("the FIR must fit in one output frame")
    paired = len(taps) > model.DECIM
    if paired and taps != taps[::-1]:
        raise ValueError("paired FIR coefficients must be symmetric")
    mac_clocks = (len(taps) + 1) // 2 if paired else len(taps)
    last_mac = mac_clocks - 1
    history_size = len(taps) + last_mac // CIC_R
    modulus_mask = (1 << 21) - 1
    for edge, bit in enumerate(bits):
        reset = edge in reset_edges
        if edge == 0 or reset:
            fc = mac = dout = 0
            i1 = i2 = i3 = i4 = 0
            comb_delays = [0] * 4
            history = [0] * history_size
        if reset:
            yield dout, False
            continue

        if fc < mac_clocks:
            # Read both samples from the frame-start history, even on a CIC shift edge.
            shift = fc // CIC_R
            sample = history[fc + shift]
            partner = len(taps) - 1 - fc
            if paired and partner != fc:
                sample += history[partner + shift]
            product = taps[fc] * sample
            mac = product if fc == 0 else mac + product
        valid = fc == last_mac
        if valid:
            dout = rounded_pcm(mac) if rounded else mac / (1 << 22)
        if fc % CIC_R == CIC_R - 1:
            value = i4
            for stage in range(4):
                value, comb_delays[stage] = (value - comb_delays[stage]) & modulus_mask, value
            history = [value - (1 << 19)] + history[:-1]
        i1, i2, i3, i4 = (
            (i1 + int(bit > 0)) & modulus_mask,
            (i2 + i1) & modulus_mask,
            (i3 + i2) & modulus_mask,
            (i4 + i3) & modulus_mask,
        )
        fc = (fc + 1) % model.DECIM
        yield dout, valid


def pcm_words(bits, taps=TAPS, *, rounded=True):
    return [word for word, valid in pcm_edges(bits, taps, rounded=rounded) if valid]


def peak_amplitude(samples, rate, frequency):
    w = 2 * math.pi * frequency / rate
    real = sum(x * math.cos(w * i) for i, x in enumerate(samples))
    imag = sum(x * math.sin(w * i) for i, x in enumerate(samples))
    return 2 * math.hypot(real, imag) / len(samples)


def blocker_check():
    level = -44.81
    amp = 10 ** (level / 20)
    bits_length = 1 << 18
    input_tone = model.tone(amp, 15000 * bits_length / model.FS_HZ, bits_length)
    worst_gain = (-math.inf, None)
    worst_pcm = (-math.inf, None)
    for factors in [(1.0,) * 4, *model.sensitivity_factors()]:
        coef = {name: model.COEF[name] * f for name, f in zip(model.RATIO_NAMES, factors)}
        bits = model.loop(input_tone, coef)[0]
        # Grade coherent windows from the settled second half.
        gain = gain_db(peak_amplitude(bits[bits_length // 2:], model.FS_HZ, 15000) / amp)
        pcm = pcm_words(bits)[-512:]
        alias = gain_db(peak_amplitude(pcm, model.F_OUT_HZ, 1000) / 32768)
        worst_gain = max(worst_gain, (gain, factors))
        worst_pcm = max(worst_pcm, (alias, factors))
    return level, worst_gain, worst_pcm


def main():
    assert len(TAPS) == 512 and sum(TAPS) == FIR_SCALE and max(map(abs, TAPS)) < 65536
    print('# Supplemental ideal-loop and integer-filter feasibility', flush=True)
    print('\nCommand: `python3 -B sim/behavioral/proposal_check.py`')
    for path in (Path(__file__), Path(model.__file__), Path(__file__).with_name("fir_taps.py")):
        print(f'\nSHA-256 `{path.name}`: `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
    print('\nThis run revises the FIR from the [255-tap matching run](20261220-162357-7df4599.md). '
          'Free-running folded power still requires periodicity or a conservative bound.')
    print('\nAll results are behavioral. The filter results below cover sampled response and tone cases. '
          'The exact periodic DC family is graded separately by dc_alias_check.py.')
    pb_min, pb_max, (margin, f) = response_check()
    print(f'\nCandidate: {len(TAPS)} taps, sum {sum(TAPS)}, coefficient extrema {min(TAPS)} to {max(TAPS)}.')
    print(f'Passband {pb_min:+.6f} to {pb_max:+.6f} dB, ripple {pb_max - pb_min:.6f} dB.')
    print(f'Minimum alias-mask margin {margin:+.6f} dB at {f:.1f} Hz; '
          f'15 kHz attenuation {-gain_db(cic_gain(15000) * fir_gain(15000)):.6f} dB.', flush=True)
    print(f'\nMatching sweep: {len(MATCH_GAIN)} gain values {MATCH_GAIN}; '
          f'{len(R_GRID)} r values {[round(r, 8) for r in R_GRID]}; '
          f'two drives (0.8 and -3 dBFS), {N_CLOCKS} clocks per capture.', flush=True)
    sqnr, q, folded, nominal, first_differences = sampled_spectral_check()
    print(f'\nWorst ideal SQNR {sqnr[0]:.4f} dB at (amplitude, g, r) = {sqnr[1]}.')
    print(f'Worst input-referred in-band quantization noise {q[0]:.6e} V² at {q[1]} '
          f'(allocation {Q_LIMIT:.6e} V²).')
    print(f'\nWorst periodic-replay folded noise (larger of pin- and PCM-referred) '
          f'{folded[0]:.6e} V² at {folded[1]} (allocation {FOLD_LIMIT:.6e} V²).')
    for label, (total, transition, stop) in (
        ('Worst case', (folded[0], folded[2], folded[3])), ('Nominal 0.8-reference case', nominal)
    ):
        print(f'{label}: total {total:.6e}, transition alone {transition:.6e}, '
              f'stopband alone {stop:.6e}, cross term {total - transition - stop:+.6e} V².')
    case_count = 2 * len(MATCH_GAIN) * len(R_GRID)
    print(f'Matching periodic replays: {folded_verdict(folded[0], periodic_record=True)}; '
          f'free-running matching cases (all {case_count}): '
          f'{folded_verdict(folded[0], periodic_record=False)}.')
    print(f'Of the {case_count} free-running matching streams, {len(first_differences)} differ '
          f'from the replay within the next 1 kHz tone period (4096 clocks).')
    if first_differences:
        print(f'First differing bit, zero-based from the end of the capture: '
              f'{min(first_differences)} to {max(first_differences)} clocks.')
    print('\nCoherent 15 and 17 kHz aliases on the nominal 1 kHz drive '
          '(periodic replay, pre-rounding):')
    alias_verdicts = {}
    for name, independent, total, first_difference in coherent_alias_cases():
        replay_verdict = folded_verdict(total, periodic_record=True)
        alias_verdicts[name] = replay_verdict
        print(f'- {name}: independent-bin estimate {independent:.6e} V², '
              f'phase-preserving {total:.6e} V² ({replay_verdict} for the replay).', flush=True)
        if 'rotated' not in name:
            comparison = (f'first differing bit at offset {first_difference}'
                          if first_difference is not None else 'no difference in the next 4096 clocks')
            print(f'  Free-running case {folded_verdict(total, periodic_record=False)}; {comparison}.')
    level, blocker_gain, pcm = blocker_check()
    print(f'\n15 kHz blocker at {level:.2f} dBFS, all 25 wide-stress ratio sets, '
          f'worst bitstream fundamental gain {blocker_gain[0]:+.4f} dB at {blocker_gain[1]}.')
    print(f'Worst 1 kHz rounded PCM alias {pcm[0]:.4f} dBFS at {pcm[1]}.', flush=True)
    dc = [pcm_words(([1] * ones + [-1] * (16 - ones)) * 1100)[-1] for ones in (0, 7, 9, 16)]
    # Exact values at the rounding stage, independent of the CIC (mac = value * 2^37).
    encoder = [rounded_pcm(sign * (1 << 34)) for sign in (1, -1)]
    ties = [rounded_pcm(mac) for mac in (-(1 << 21) - 1, -(1 << 21), (1 << 21) - 1, 1 << 21)]
    print(f'\nSettled DC PCM (0, 7, 9, 16 ones per 16 bits): {dc}.')
    print(f'Output encoder at exact +0.125 and -0.125: {encoder}.')
    print(f'Rounding around negative and positive half-LSB ties: {ties}.')
    gates = {
        'passband ripple': pb_max - pb_min <= 0.1,
        'alias mask': margin >= 0,
        'sampled matching SQNR': sqnr[0] > model.SQNR_MIN_DB,
        'quantization allocation': q[0] <= Q_LIMIT,
        'periodic-replay folded noise allocation': folded_verdict(folded[0], periodic_record=True) == 'PASS',
        'two-tone periodic replays': all(value == 'PASS' for value in alias_verdicts.values()),
        'sampled blocker gain': blocker_gain[0] <= 1.75,
        'rounded blocker alias': pcm[0] <= -78,
        'DC and rounding': dc == [-32768, -4096, 4096, 32767] and ties == [-1, 0, 0, 1],
        'direct output encoder': encoder == [4096, -4096],
    }
    print('\n## Gates\n')
    for name, passed in gates.items():
        print(f'- {name}: {"PASS" if passed else "FAIL"}')
    return 0 if all(gates.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
