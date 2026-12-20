"""Certify ideal-loop orbits at the specified drives with a nearby tone phase.

At each 4096-clock input period the two open-loop integrations contribute
zero and integer K respectively. The feedback coordinates then live on the
same lattice at the next period. An exact repeat of both integers proves an
orbit. Directed interval arithmetic certifies each comparator threshold.
"""

from fractions import Fraction

import modulator_check as model
import numpy as np
import proposal_check as proposal
import recursive_decimator as filt
from check_recursive_decimator import fold
from mpmath import iv, mp

PERIOD = 4096


def tone_template(components, gain):
    # components give harmonic number and complex peak (real-part convention).
    rate = 2 * iv.pi / PERIOD
    gain_iv = iv.mpf(gain.numerator) / gain.denominator
    basis = []
    for harmonic, amplitude in components:
        omega = harmonic * rate
        z = iv.mpc(iv.cos(omega), iv.sin(omega))
        basis.append((harmonic, z, gain_iv * amplitude / (1 - z)))
    moment = PERIOD * sum(c for _, _, c in basis)
    k = int(float(moment.real.mid))
    sign = 1 if moment.imag > 0 else -1
    rotation = iv.mpc(k, sign * iv.sqrt(abs(moment) ** 2 - k * k)) / moment
    # The rotated driving moment is exactly K by construction. V[0]=V[1]=0.
    values = [iv.mpf(0), iv.mpf(0)]
    for j in range(2, PERIOD):
        v = iv.mpf(j) * k / PERIOD
        for harmonic, z, c in basis:
            angle = (j * harmonic % PERIOD) * rate
            sample = iv.mpc(iv.cos(angle), iv.sin(angle))
            v -= (rotation * c * (1 - sample) / (1 - z)).real
        values.append(v)
    return k, values, float(iv.arg(rotation).mid)


def orbit(k, values, ratio):
    a, b = ratio.numerator, ratio.denominator
    thresholds = []
    for v in values:
        scaled = a * v
        lower = int(mp.floor(mp.mpf(scaled.a)))
        upper = int(mp.floor(mp.mpf(scaled.b)))
        if lower != upper:
            raise ValueError("ambiguous comparator threshold")
        thresholds.append(lower)
    y_sum = weighted = 0
    seen = {}
    bits = []
    while (y_sum, weighted) not in seen:
        if len(seen) >= 256:
            raise ValueError("no proven orbit within 256 drive periods")
        seen[y_sum, weighted] = len(bits)
        for threshold in thresholds:
            bit = 1 if a * weighted + b * y_sum <= threshold else -1
            weighted += y_sum
            y_sum += bit
            bits.append(bit)
        weighted -= k
    prefix = seen[y_sum, weighted]
    return prefix, bits[prefix:]


def check():
    iv.dps = 50
    mp.prec = iv.prec + 16
    lo, hi = Fraction(3, 8) * Fraction(81, 110), Fraction(3, 8) * Fraction(121, 90)
    ratios = sorted({lo + (hi - lo) * i / 8 for i in range(9)} | {Fraction(3, 8)})
    error = filt.error_bounds(filt.SETTLE_SAMPLES)[0]
    max_phase = worst = count = max_period = 0
    for name, amp in (("0.8", iv.mpf("0.8")), ("-3 dBFS", iv.mpf(10) ** (-iv.mpf(3) / 20))):
        for g in (Fraction(i, 40) for i in range(38, 43)):
            k, template, phase = tone_template([(1, iv.mpc(0, -amp))], g)
            max_phase = max(max_phase, abs(phase))
            for r in ratios:
                prefix, bits = orbit(k, template, r)
                scale = model.V_REF_V * max(1.0, 1 / float(g))
                p = fold(bits, prefix, scale)[-1]
                bound = (np.sqrt(p) + scale * error) ** 2
                if bound > worst:
                    worst, case = bound, (name, g, r, prefix, len(bits))
                count += 1
                max_period = max(max_period, len(bits))
    print(
        f"{count} exact free-running tone cycles, max period {max_period} clocks, "
        f"max phase adjustment {max_phase:.8g} rad, worst {worst:.9e} V², {case}",
        flush=True,
    )
    assert worst <= proposal.FOLD_LIMIT
    for sign in (1, -1):

        def peak(amplitude, phase):
            return iv.mpf(amplitude) / 2 * iv.exp(iv.mpc(0, iv.mpf(phase)))

        tones = [
            (1, iv.mpc(0, -iv.mpf(".8"))),
            (15, peak(".0026342015927499356", "-2.035592505524126")),
            (17, sign * peak(".004974662533492532", "-2.7258838600724618")),
        ]
        k, template, phase = tone_template(tones, Fraction(1))
        prefix, bits = orbit(k, template, Fraction(3, 8))
        p = fold(bits, prefix, model.V_REF_V)[-1]
        bound = (np.sqrt(p) + model.V_REF_V * error) ** 2
        print(
            f"15/17 kHz sign {sign:+d}: phase adjustment {phase:.8g} rad, prefix {prefix}, "
            f"period {len(bits)}, upper power {bound:.9e} V²",
            flush=True,
        )
        assert bound <= proposal.FOLD_LIMIT


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("the grading checks require Python assertions")
    check()
