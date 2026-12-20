#!/usr/bin/env python3
"""Grade rows 3.4 and 3.5 on the integer FIR candidate with a DC input."""
import argparse
import cmath
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import math

import alias_grade
import modulator_check as model
import proposal_check as proposal


DC = Fraction(12, 125)
PERIOD = 500
FREQUENCY = model.FS_HZ / PERIOD
PLANNING_DBFS = proposal.mask_db(FREQUENCY) - 78 - 1.75
CLOCKS = (256000, 1024000)
PHASE_COUNT = 24
EXTRA_DB = (0, 1, 3, 6, 12)
SETTINGS = (
    (1.0, proposal.R_NOM),
    (proposal.MATCH_GAIN[-1], proposal.R_NOM),
    (proposal.MATCH_GAIN[0], proposal.R_MIN),
    (proposal.MATCH_GAIN[0], proposal.R_MAX),
    (proposal.MATCH_GAIN[-1], proposal.R_MIN),
    (proposal.MATCH_GAIN[-1], proposal.R_MAX),
)


def dc_cycle():
    """Prove recurrence of the nominal ideal loop under exact DC excitation."""
    b1, a1, c1, a2 = (Fraction(model.COEF[key]) for key in model.RATIO_NAMES)
    x1 = x2 = Fraction(0)
    bits = []
    for _ in range(PERIOD):
        y = 1 if x2 >= 0 else -1
        bits.append(y)
        x1, x2 = x1 + b1 * DC - a1 * y, x2 + c1 * x1 - a2 * y
    if (x1, x2) != (0, 0) or Fraction(sum(bits), PERIOD) != DC:
        raise ValueError("the DC period or its mean has changed")
    return bits


def folded_dc_powers(taps=proposal.TAPS):
    """Return transition, stopband, signed cross term and serial total in V²."""
    bits = dc_cycle()
    if model.FS_HZ / PERIOD <= model.BW_HZ:
        raise ValueError("the DC subtraction requires every AC line to lie above the band")
    period_words = math.lcm(PERIOD, model.DECIM) // model.DECIM
    discard = math.ceil(len(taps) / (model.DECIM // proposal.CIC_R)) + 1
    clocks = (discard + period_words) * model.DECIM
    stream = (bits * math.ceil(clocks / PERIOD))[:clocks]
    words = proposal.pcm_words(stream, taps, rounded=False)[discard:]
    # The first AC line is at 8192 Hz. All AC content comes from out of band.
    output = [(word / 32768 - float(DC)) * model.V_REF_V for word in words]

    # Independently synthesize the two bands at the same registered strobes.
    # Word j reads the CIC history ending at input edge j*DECIM - 1.
    transition = [0.0] * period_words
    stop = [0.0] * period_words
    cic_delay = 2 * (proposal.CIC_R - 1) + proposal.CIC_REGISTER_DELAY
    for k in range(1, PERIOD // 2 + 1):
        frequency = k * model.FS_HZ / PERIOD
        omega = math.tau * k / PERIOD
        line = sum(y * cmath.exp(-1j * omega * i) for i, y in enumerate(bits)) / PERIOD
        fir = sum(tap * cmath.exp(-1j * omega * proposal.CIC_R * i)
                  for i, tap in enumerate(taps)) / proposal.FIR_SCALE
        gain = proposal.cic_gain(frequency) * fir
        scale = model.V_REF_V if k == PERIOD // 2 else 2 * model.V_REF_V
        band = transition if frequency < 24000 else stop
        for i in range(period_words):
            edge = (discard + i) * model.DECIM - 1 - cic_delay
            band[i] += scale * (line * gain * cmath.exp(1j * omega * edge)).real
    if max(abs(t + s - y) for t, s, y in zip(transition, stop, output)) > 1e-12:
        raise ValueError("signed spectral sum disagrees with the serial PCM output")
    return (sum(t * t for t in transition) / period_words,
            sum(s * s for s in stop) / period_words,
            2 * sum(t * s for t, s in zip(transition, stop)) / period_words,
            sum(y * y for y in output) / period_words)


def blocker_cases(taps=proposal.TAPS):
    """Paired blocker-on/off records at the first idle-line frequency."""
    frequency = model.FS_HZ / PERIOD
    gain = proposal.MATCH_GAIN[-1]
    dc = float(DC) / gain
    coef = dict(model.COEF, b1=model.COEF['a1'] * gain)
    for clocks in CLOCKS:
        off = model.loop([dc] * clocks, coef)[0]
        for level in (PLANNING_DBFS, PLANNING_DBFS - 1):
            amplitude = 10 ** (level / 20)
            drive = [dc + amplitude * math.sin(math.tau * frequency / model.FS_HZ * i
                                               + math.pi / 6) for i in range(clocks)]
            on = model.loop(drive, coef)[0]
            grades = [alias_grade.complete_alias_dbfs(on, frequency, rounded=rounded,
                                                      wanted_only_bits=off, taps=taps)
                      for rounded in (False, True)]
            yield clocks, level, *grades


def sweep_setting(job):
    """Sweep all sampled levels for one ratio setting and blocker phase."""
    gain, r, phase_index = job
    clk = CLOCKS[-1]
    dc = float(DC) / gain
    coef = dict(model.COEF, b1=model.COEF['a1'] * gain,
                c1=r * model.COEF['a2'] / model.COEF['a1'])
    phase = math.tau * phase_index / PHASE_COUNT
    sine = [math.sin(math.tau * i / PERIOD + phase) for i in range(PERIOD)]

    def words(drive):
        bits = model.loop(drive, coef)[0]
        return proposal.pcm_words(bits, rounded=False)

    def round_words(samples):
        # The full MAC converted to PCM counts is an exact binary fraction.
        return [proposal.rounded_pcm(round(word * (1 << 22))) for word in samples]

    off = words([dc] * clk)
    off_pcm = round_words(off)
    grades = []
    for extra in EXTRA_DB:
        amplitude = 10 ** ((PLANNING_DBFS - extra) / 20)
        on = words([dc + amplitude * s for s in sine] * (clk // PERIOD))
        on_pcm = round_words(on)
        for clocks in CLOCKS:
            end = clocks // model.DECIM
            start = alias_grade.retained_word_start(clocks, end)
            before, after = (
                alias_grade.component_dbfs([a - b for a, b in zip(
                    signal[start:end], baseline[start:end])], FREQUENCY)
                for signal, baseline in ((on, off), (on_pcm, off_pcm))
            )
            grades.append((extra, end - start, before, after, gain, r, phase_index))
    return grades


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sweep', action='store_true', help='Include the phase, level and ratio grid')
    parser.add_argument('--workers', type=int, default=1, help='Parallel workers for the grid')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")

    print(f'Row 3.5 at DC = {DC} V_REF, nominal ratios, {PERIOD} clocks per period')
    failed = False
    for label, taps, expected_pass in (('original', proposal.ORIGINAL_TAPS, False),
                                       ('revised', proposal.TAPS, True)):
        transition, stop, cross, total = folded_dc_powers(taps)
        passes = total <= proposal.FOLD_LIMIT
        failed |= passes != expected_pass
        print(f'{label}: transition {transition:.9e}, stopband {stop:.9e}, cross {cross:+.9e} V²')
        print(f'{label}: folded {total:.9e} V², limit {proposal.FOLD_LIMIT:.9e} V², '
              f'{"PASS" if passes else "FAIL"}', flush=True)

    print('Row 3.4 at 8192 Hz, g = 1.05, nominal r, DC = (12/125)/g V_REF, phase π/6')
    print('FIR        Words   Pin dBFS   Before dBFS  Rounded dBFS   Grade', flush=True)
    for label, taps in (('original', proposal.ORIGINAL_TAPS), ('revised', proposal.TAPS)):
        for clocks, level, before, after in blocker_cases(taps):
            passes = max(before, after) <= alias_grade.LIMIT_DBFS
            expected_pass = label == 'revised' or level < PLANNING_DBFS
            failed |= passes != expected_pass
            print(f'{label:8} {clocks // (2 * model.DECIM):7}  {level:9.4f}  '
                  f'{before:12.6f}  {after:12.6f}   {"PASS" if passes else "FAIL"}', flush=True)

    if args.sweep:
        jobs = [(g, r, phase) for g, r in SETTINGS for phase in range(PHASE_COUNT)]
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            grades = [row for result in executor.map(sweep_setting, jobs) for row in result]
        print(f'\nRevised FIR: {len(grades)} paired grades, {len(SETTINGS)} ratio settings, '
              f'{PHASE_COUNT} phases, {len(EXTRA_DB)} pin levels and {len(CLOCKS)} record lengths.')
        print('Each maximum is followed by (g, r, phase index), phase = index × 2π/24.')
        for extra in EXTRA_DB:
            for clocks in CLOCKS:
                length = clocks // (2 * model.DECIM)
                rows = [row for row in grades if row[:2] == (extra, length)]
                before = max(rows, key=lambda row: row[2])
                after = max(rows, key=lambda row: row[3])
                passes = max(before[2], after[3]) <= alias_grade.LIMIT_DBFS
                failed |= not passes
                print(f'{PLANNING_DBFS - extra:9.4f} dBFS, {length:4} words: '
                      f'{before[2]:.6f} before {before[4:]}, {after[3]:.6f} rounded {after[4:]}, '
                      f'{"PASS" if passes else "FAIL"}')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
