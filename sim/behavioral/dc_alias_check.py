#!/usr/bin/env python3
"""Grade rows 3.4 and 3.5 on the integer FIR candidate with a DC input."""
import argparse
import cmath
import hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import math

import alias_grade
import modulator_check as model
import proposal_check as proposal


DC = Fraction(12, 125)
PERIOD = 500
NOMINAL_R = Fraction(proposal.R_NOM)
DC_DENOMINATORS = (113, 116, 127, 169)
DC_RATIO_STRESS = Fraction(3, 10)
CYCLE_SEARCH_CLOCKS = 1025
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


def exact_cycle(dc, r=NOMINAL_R, *, max_clocks=CYCLE_SEARCH_CLOCKS):
    """Return the transient and exact repeating decisions, or None at the search bound.

    With unity input/DAC gain, normalize x1 by a1 and x2 by a2.
    Multiply those states by dc.denominator and dc.denominator*r.denominator
    respectively so the recurrence and comparator tie rule use integers.
    """
    x1 = x2 = 0
    seen = {}
    bits = []
    d = dc.denominator
    while (x1, x2) not in seen:
        if len(bits) == max_clocks:
            return None
        seen[x1, x2] = len(bits)
        y = 1 if x2 >= 0 else -1
        bits.append(y)
        x1, x2 = (x1 + dc.numerator - d * y,
                  x2 + r.numerator * x1 - r.denominator * d * y)
    start = seen[x1, x2]
    cycle = bits[start:]
    if Fraction(sum(cycle), len(cycle)) != dc:
        raise ValueError("the exact cycle does not have the requested mean")
    return bits[:start], cycle


def dc_cycle():
    """Prove recurrence of the original nominal DC control from reset."""
    prefix, bits = exact_cycle(DC)
    if prefix or len(bits) != PERIOD:
        raise ValueError("the original DC cycle has changed")
    return bits


def settled_dc_cycle(dc, r=NOMINAL_R):
    result = exact_cycle(dc, r)
    if result is None or model.FS_HZ / len(result[1]) <= model.BW_HZ:
        raise ValueError("DC subtraction requires a demonstrated cycle with every AC line above the band")
    return result


def settled_word_index(taps, prefix_length):
    # First retained frame must read only decisions in the proven period.
    discard = math.ceil(len(taps) / (model.DECIM // proposal.CIC_R)) + 1
    history_span = (len(taps) - 1) * proposal.CIC_R + 4 * (proposal.CIC_R - 1)
    history_span += proposal.CIC_REGISTER_DELAY
    return max(discard, math.ceil((prefix_length + history_span + 1) / model.DECIM))


def folded_dc_powers(taps=proposal.TAPS, dc=DC, r=NOMINAL_R):
    """Return transition, stopband, signed cross term and serial total in V²."""
    prefix, bits = settled_dc_cycle(dc, r)
    period = len(bits)
    period_words = period // math.gcd(period, model.DECIM)
    discard = settled_word_index(taps, len(prefix))
    clocks = (discard + period_words) * model.DECIM
    stream = (prefix + bits * math.ceil(clocks / period))[:clocks]
    words = proposal.pcm_words(stream, taps, rounded=False)[discard:]
    output = [(word / 32768 - float(dc)) * model.V_REF_V for word in words]

    # Independently synthesize the two bands at the same registered strobes.
    # Word j reads the CIC history ending at input edge j*DECIM - 1.
    transition = [0.0] * period_words
    stop = [0.0] * period_words
    cic_delay = 2 * (proposal.CIC_R - 1) + proposal.CIC_REGISTER_DELAY
    for k in range(1, period // 2 + 1):
        frequency = k * model.FS_HZ / period
        omega = math.tau * k / period
        line = sum(y * cmath.exp(-1j * omega * i) for i, y in enumerate(bits)) / period
        fir = sum(tap * cmath.exp(-1j * omega * proposal.CIC_R * i)
                  for i, tap in enumerate(taps)) / proposal.FIR_SCALE
        gain = proposal.cic_gain(frequency) * fir
        scale = model.V_REF_V if 2 * k == period else 2 * model.V_REF_V
        band = transition if frequency < 24000 else stop
        for i in range(period_words):
            edge = (discard + i) * model.DECIM - 1 - cic_delay - len(prefix)
            band[i] += scale * (line * gain * cmath.exp(1j * omega * edge)).real
    if max(abs(t + s - y) for t, s, y in zip(transition, stop, output)) > 1e-12:
        raise ValueError("signed spectral sum disagrees with the serial PCM output")
    return (sum(t * t for t in transition) / period_words,
            sum(s * s for s in stop) / period_words,
            2 * sum(t * s for t, s in zip(transition, stop)) / period_words,
            sum(y * y for y in output) / period_words)


def circular_cic(bits):
    """Four causal, unnormalized boxcars on an exact periodic bipolar stream."""
    period = len(bits)
    filtered = bits
    for _ in range(4):
        rolling = sum(filtered[-i % period] for i in range(proposal.CIC_R))
        result = [rolling]
        for i in range(1, period):
            rolling += filtered[i] - filtered[(i - proposal.CIC_R) % period]
            result.append(rolling)
        filtered = result
    return filtered


def circular_dc_power(taps, dc, prefix, bits):
    """Independent circular CIC/FIR convolution, at the fixed registered phase."""
    period = len(bits)
    words = period // math.gcd(period, model.DECIM)
    discard = settled_word_index(taps, len(prefix))
    cic = circular_cic(bits)
    scale = proposal.CIC_R**4 * proposal.FIR_SCALE
    coefficients = [0] * period
    for i, tap in enumerate(taps):
        coefficients[(i * proposal.CIC_R) % period] += tap
    coefficients = [(i, tap) for i, tap in enumerate(coefficients) if tap]
    squares = []
    for j in range(discard, discard + words):
        edge = j * model.DECIM - 1 - proposal.CIC_REGISTER_DELAY - len(prefix)
        mac = sum(tap * cic[(edge - i) % period] for i, tap in coefficients)
        error = (mac / scale - float(dc)) * model.V_REF_V
        squares.append(error * error)
    return sum(squares) / words


def dc_families():
    """Review denominators, the original control, and the r=0.30 swing grid."""
    levels = {DC}
    for denominator in DC_DENOMINATORS:
        levels.update(Fraction(n, denominator) for n in range(-denominator, denominator + 1)
                      if abs(Fraction(n, denominator)) <= Fraction(4, 5)
                      and math.gcd(n, denominator) == 1)
    yield NOMINAL_R, sorted(levels)
    yield DC_RATIO_STRESS, [Fraction(n, 80) for n in range(-64, 65)]


def grade_dc_family(taps=proposal.TAPS):
    """Return graded cases and ungraded counts per ratio setting."""
    for r, levels in dc_families():
        rows = []
        no_cycle = in_band = 0
        for dc in levels:
            result = exact_cycle(dc, r)
            if result is None:
                no_cycle += 1
                continue
            prefix, bits = result
            if model.FS_HZ / len(bits) <= model.BW_HZ:
                in_band += 1
                continue
            power = circular_dc_power(taps, dc, prefix, bits)
            rows.append((dc, len(prefix), len(bits), power))
        yield r, rows, no_cycle, in_band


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

    for path in (Path(__file__), Path(model.__file__), Path(proposal.__file__),
                 Path(__file__).with_name("fir_taps.py"), Path(alias_grade.__file__)):
        print(f'SHA-256 `{path.name}`: `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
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

    print('\nExact periodic DC family (unity input/DAC gain, candidate FIR):')
    for r, rows, no_cycle, in_band in grade_dc_family():
        failures = [row for row in rows if row[-1] > proposal.FOLD_LIMIT]
        failed |= bool(failures)
        print(f'r = {r}: {len(rows)} graded, {len(failures)} FAIL, '
              f'{no_cycle} no repeat within {CYCLE_SEARCH_CLOCKS} clocks, '
              f'{in_band} with AC at or below 8 kHz (both ungraded).', flush=True)
        for dc, prefix, period, power in failures:
            print(f'  {dc!s:>8}, prefix {prefix:4}, period {period:4}, '
                  f'{power:.9e} V² FAIL')
        # Cross-check all observed failures, and retain the original passing
        # control, with serial PCM and signed spectral reconstruction.
        checks = [row for row in rows if row[-1] > proposal.FOLD_LIMIT
                  or (r == NOMINAL_R and row[0] == DC)]
        for dc, _, _, circular in checks:
            transition, stop, cross, total = folded_dc_powers(dc=dc, r=r)
            if not math.isclose(total, circular, rel_tol=1e-8, abs_tol=1e-18):
                raise ValueError("circular and serial DC power disagree")
            print(f'  Serial and spectral cross-check {dc}: transition {transition:.9e}, '
                  f'stopband {stop:.9e}, cross {cross:+.9e}, total {total:.9e} V²')
        if rows:
            worst = max(rows, key=lambda row: row[-1])
            print(f'  Worst: {worst[0]} V_REF, {worst[-1]:.9e} V².', flush=True)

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
