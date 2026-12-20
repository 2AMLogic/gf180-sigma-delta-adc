#!/usr/bin/env python3
"""Grade rows 3.4 and 3.5 on the integer FIR candidate with a DC input."""
import cmath
from fractions import Fraction
import math

import alias_grade
import modulator_check as model
import proposal_check as proposal


DC = Fraction(12, 125)
PERIOD = 500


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


def folded_dc_powers():
    """Return transition, stopband, signed cross term and serial total in V²."""
    bits = dc_cycle()
    if model.FS_HZ / PERIOD <= model.BW_HZ:
        raise ValueError("the DC subtraction requires every AC line to lie above the band")
    period_words = math.lcm(PERIOD, model.DECIM) // model.DECIM
    discard = math.ceil(len(proposal.TAPS) / (model.DECIM // proposal.CIC_R)) + 1
    clocks = (discard + period_words) * model.DECIM
    stream = (bits * math.ceil(clocks / PERIOD))[:clocks]
    words = proposal.pcm_words(stream, rounded=False)[discard:]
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
                  for i, tap in enumerate(proposal.TAPS)) / proposal.FIR_SCALE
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


def blocker_cases():
    """Paired blocker-on/off records at the first idle-line frequency."""
    frequency = model.FS_HZ / PERIOD
    gain = proposal.MATCH_GAIN[-1]
    dc = float(DC) / gain
    coef = dict(model.COEF, b1=model.COEF['a1'] * gain)
    planning_level = proposal.mask_db(frequency) - 78 - 1.75
    for clocks in (256000, 1024000):
        off = model.loop([dc] * clocks, coef)[0]
        for level in (planning_level, planning_level - 1):
            amplitude = 10 ** (level / 20)
            drive = [dc + amplitude * math.sin(math.tau * frequency / model.FS_HZ * i
                                               + math.pi / 6) for i in range(clocks)]
            on = model.loop(drive, coef)[0]
            grades = [alias_grade.complete_alias_dbfs(on, frequency, rounded=rounded,
                                                      wanted_only_bits=off)
                      for rounded in (False, True)]
            yield clocks, level, *grades


def main():
    transition, stop, cross, total = folded_dc_powers()
    print(f'Row 3.5 at DC = {DC} V_REF, nominal coefficients, {PERIOD} clocks per period')
    print(f'Transition {transition:.9e}, stopband {stop:.9e}, cross {cross:+.9e} V²')
    print(f'Folded {total:.9e} V², limit {proposal.FOLD_LIMIT:.9e} V²')
    failed = total > proposal.FOLD_LIMIT
    print('Row 3.5', 'FAIL' if failed else 'PASS')
    print('Row 3.4 at 8192 Hz, g = 1.05, nominal r, DC = (12/125)/g V_REF, phase π/6')
    print('Clocks   Pin dBFS    Before dBFS   Rounded dBFS   Grade')
    for clocks, level, before, after in blocker_cases():
        passes = max(before, after) <= alias_grade.LIMIT_DBFS
        print(f'{clocks:7}  {level:9.4f}  {before:12.6f}  {after:12.6f}   '
              f'{"PASS" if passes else "FAIL"}')
        failed |= not passes
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
