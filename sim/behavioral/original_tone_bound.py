"""Long-time folded RMS of the original ideal drives (DR-0002, row 3.5).

Lift the loop by one drive period. Its fractional integrated drive rotates
on a circle. Enclose the integer feedback states on that circle, resolve
the strongest candidate harmonics, and bound the rest by total variation.
"""

import math
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import partial
from itertools import pairwise

import modulator_check as model
import numpy as np
import proposal_check as proposal
import recursive_decimator as filt
from mpmath import iv, mp

P = 4096
UNIT = 1 << 128
CIRCLE = 2 * UNIT
MODES = 256
TAIL_TERMS = 262144
MIN_DEN = 10**14
# The sharper quantized sections have smaller denominators at the band edge.
# induced_gains() checks this absolute allowance against the section bounds.
RESPONSE_ERROR = 2e-7


def ticks(x):
    """Outward fixed-point enclosure, including exact comparator ties."""
    scaled = x * UNIT
    return int(mp.floor(mp.mpf(scaled.a))), int(mp.ceil(mp.mpf(scaled.b)))


def drive(components, gain):
    """V[j] is the double cumulative sum of the original gain-scaled input."""
    rate = 2 * iv.pi / P
    terms = []
    for harmonic, amplitude in components:
        z = iv.exp(iv.mpc(0, harmonic * rate))
        c = (gain.numerator * amplitude / gain.denominator) / (1 - z)
        terms.append((harmonic, c, c / (1 - z)))
    slope = sum(c.real for _, c, _ in terms)
    roots = [iv.exp(iv.mpc(0, j * rate)) for j in range(P)]
    values = [(0, 0), (0, 0)]
    for j in range(2, P):
        v = j * slope - sum((d * (1 - roots[(h * j) % P])).real for h, _, d in terms)
        values.append(ticks(v))
    moment = ticks(P * slope)
    # Subsequent floating evaluation uses the lower endpoint. Even after
    # TAIL_TERMS rotations its angular error is below binary64 precision.
    assert max(hi - lo for lo, hi in [*values, moment]) <= 2
    # Every rational rotation in this enclosure has a large period. This
    # avoids assuming irrationality of any particular amplitude or phase.
    mid = Fraction(sum(moment), 2 * CIRCLE)
    closest = mid.limit_denominator(MIN_DEN)
    assert abs(mid - closest) > Fraction(moment[1] - moment[0], 2 * CIRCLE)
    return values, moment


def merged(spans):
    """Union closed circle-coordinate intervals with identical feedback state."""
    result = []
    for y, w, lo, hi in sorted(spans):
        if result and result[-1][:2] == (y, w) and lo <= result[-1][3]:
            result[-1] = (y, w, result[-1][2], max(hi, result[-1][3]))
        else:
            result.append((y, w, lo, hi))
    return result


def period(states, values, moment, ratio, observe=None):
    a, b = ratio.numerator, ratio.denominator
    for j, (v_lo, v_hi) in enumerate(values):
        if observe:
            observe(j, states, v_lo)
        advanced = []
        for y, w, lo, hi in states:
            # +1 iff t >= W + Y/r - V[j]. Keep both paths in the
            # outward-rounded cut, including its two endpoints.
            numer = y * b * UNIT
            cut_lo = w * UNIT + numer // a - v_hi
            cut_hi = w * UNIT - ((-numer) // a) - v_lo
            if lo <= cut_hi:
                advanced.append((y - 1, w + y, lo, min(hi, cut_hi)))
            if hi >= cut_lo:
                advanced.append((y + 1, w + y, max(lo, cut_lo), hi))
        states = merged(advanced)
    rotated = []
    for y, w, lo, hi in states:
        lo += moment[0]
        hi += moment[1]
        for turn in range(lo // CIRCLE, hi // CIRCLE + 1):
            rotated.append(
                (
                    y,
                    w - 2 * turn,
                    max(0, lo - CIRCLE * turn),
                    min(CIRCLE, hi - CIRCLE * turn),
                )
            )
    return merged(rotated)


def state_graph(values, moment, ratio):
    # Include reset at t=0, then close a finite set of period-boundary states.
    pairs = {(0, 0)}
    while len(pairs) <= 32:
        image = period([(y, w, 0, CIRCLE) for y, w in pairs], values, moment, ratio)
        reached = {(y, w) for y, w, _, _ in image}
        if reached <= pairs:
            return image
        pairs |= reached
    raise ValueError("unable to enclose period-boundary states")


def harmonics(values, moment, ratio):
    """Fourier coefficients of an enclosed normalized second-integrator state."""
    r = float(ratio)
    means = np.empty(P)
    jumps = []
    variation = np.empty(P)
    residual_sq = 0.0
    peak = 0.0

    def observe(j, states, v_lo):
        nonlocal residual_sq, peak
        cuts = sorted({x for _, _, lo, hi in states for x in (lo, hi)})
        assert cuts[0] == 0 and cuts[-1] == CIRCLE
        # The common affine slope is 2r on the unit circle. Compute the
        # offset before converting to float to avoid large-sum cancellation.
        offsets = [
            (lo, hi, float(ratio * Fraction(v_lo - w * UNIT, UNIT) - y)) for y, w, lo, hi in states
        ]
        pieces = []
        for lo, hi in pairwise(cuts):
            active = [c for left, right, c in offsets if left <= lo and right >= hi]
            c = min(active)
            if not pieces or c != pieces[-1][1]:
                pieces.append((lo / CIRCLE, c))
            width = (hi - lo) / CIRCLE
            residual_sq += (width + 2 / MIN_DEN) * (max(active) - c) ** 2
        # A rational orbit can land exactly on a cut with a different
        # tie outcome. Each cut occupies at most 1/D of that orbit.
        height = max(abs(c) + 2 * r for _, _, c in offsets) + 1e-12
        residual_sq += len(cuts) * (2 * height) ** 2 / MIN_DEN
        peak = max(peak, height)
        mean = r
        row = []
        previous = pieces[-1][1] + 2 * r
        for i, (at, c) in enumerate(pieces):
            end = pieces[i + 1][0] if i + 1 < len(pieces) else 1.0
            mean += (end - at) * c
            row.append((at, c - previous))
            previous = c
        means[j] = mean
        variation[j] = 2 * r + sum(abs(delta) for _, delta in row) + 1e-10
        jumps.append(row)

    image = state_graph(values, moment, ratio)
    period(image, values, moment, ratio, observe)
    # Either uniform circle measure or the uniform measure of a D-point
    # rotation. Variation/D bounds the quadrature error on that lattice.
    assert peak < 16 and max(variation) < 128
    gap = math.sqrt(residual_sq / P) + 1e-10
    locations = np.zeros((max(map(len, jumps)), P))
    sizes = np.zeros_like(locations)
    for j, row in enumerate(jumps):
        for i, (at, delta) in enumerate(row):
            locations[i, j], sizes[i, j] = at, delta
    return means, locations, sizes, np.mean(variation**2), peak, gap


def induced_gains():
    """Upper RMS gains from second-integrator error, by rotation frequency.

    Enclose each 1 Hz cell. The digital response repeats at 64 kHz. Bound
    numerator and denominator variations of each section on a complex disk.
    Then sum squares across the 256 aliases of each output, before maximizing.
    """
    f = np.arange(filt.RATE // 2) + 0.5
    q = np.exp(-2j * np.pi * f / filt.RATE)
    radius = np.pi / filt.RATE + 1e-12
    response = np.ones(len(q), complex)
    spread = np.zeros(len(q))
    evaluation_error = 0.0
    for b0, b1, a1, a2 in np.array(filt.SECTIONS) / filt.Q:
        den = 1 + a1 * q + a2 * q * q
        term = (1 - q) * (b0 + b1 * q) / den
        dd = radius * (abs(a1 + 2 * a2 * q) + abs(a2) * radius) + 1e-13
        dn = radius * (abs(b1 - b0 - 2 * b1 * q) + abs(b1) * radius) + 1e-13
        assert np.all(abs(den) > dd)
        spread += (dn + abs(term) * dd) / (abs(den) - dd)
        response += term
        # A 1e-12 disk also covers binary64 evaluation of q on all CIC
        # images. Bound the resulting quotient error for resolved lines.
        den_min = min(abs(den) - dd)
        term_max = 2 * (abs(b0) + abs(b1)) / den_min
        evaluation_error += (
            (4 * (abs(b0) + abs(b1)) + term_max * (1 + abs(a1) + 2 * abs(a2))) * 1e-12 / den_min
        )
    eq = sum(t * q**i for i, t in enumerate(filt.EQUALIZER)) / 256
    eq_spread = radius * sum(i * abs(t) for i, t in enumerate(filt.EQUALIZER)) / 256
    digital = (abs(response) + spread + 1e-10) * (abs(eq) + eq_spread + 1e-12)

    # FIR gain <= sum(abs(taps))/256. Allow another 1e-8 for the CIC,
    # strobe phase and FIR arithmetic above the 8 kHz edge.
    assert evaluation_error * sum(map(abs, filt.EQUALIZER)) / 256 + 1e-8 < RESPONSE_ERROR
    lo = np.arange(int(model.FS_HZ) // 2)
    hi = lo + 1
    angle = np.pi / model.FS_HZ
    cic = (
        np.minimum(
            1,
            (abs(np.sin(np.pi * (lo + 0.5) / filt.RATE)) + radius / 2 + 1e-12)
            / (filt.R * np.maximum(np.sin(angle * lo) - 1e-12, 1e-30)),
        )
        ** filt.ORDER
    )
    # |exp(iw)-1+r|² = r² + (1-r)|exp(iw)-1|², minimized over the ratio grid.
    d_lo = np.maximum(0, 2 * np.sin(angle * lo) - 1e-12)
    r = np.clip(d_lo**2 / 2, proposal.R_MIN - 1e-12, proposal.R_MAX + 1e-12)
    shape = (2 * np.sin(angle * hi) + 1e-12) ** 2 / np.sqrt(r * r + (1 - r) * d_lo * d_lo)
    idx = lo % filt.RATE
    amp = digital[np.minimum(idx, filt.RATE - 1 - idx)] * cic * shape + 1e-12
    amp[:8000] = 0
    signed = np.concatenate((amp, amp[::-1]))
    return np.sqrt((signed.reshape(model.DECIM, 16, 1000) ** 2).sum(axis=0)).max(axis=0) + 1e-12


def mode_bounds(moment, gains):
    """Resolve the harmonics with the largest a priori RMS bounds."""
    strengths = np.empty(TAIL_TERMS)
    for m in range(1, TAIL_TERMS + 1):
        left = m * moment[0] * 1000 // CIRCLE
        right = m * moment[1] * 1000 // CIRCLE
        gain = gains[left % 1000]
        if right != left:
            gain = max(gains[i % 1000] for i in range(left, right + 1))
        strengths[m - 1] = gain / m
    selected = np.argpartition(strengths, -MODES)[-MODES:]
    strengths[selected] = 0
    # For irrational rotation |z_m| <= TV/(2*pi*m). For a D-point
    # rotation summation by parts gives TV/(2D*sin(pi*m/D)).
    # Use sin(x)>=x(1-x²/6) through TAIL_TERMS, and >=2x/pi up to D/2.
    denominator = 2 * math.pi * (1 - (math.pi * TAIL_TERMS / MIN_DEN) ** 2 / 6)
    remainder = 2 * np.dot(strengths, strengths) / denominator**2
    remainder += max(gains) ** 2 / (8 * TAIL_TERMS)
    return [0, *(int(i) + 1 for i in sorted(selected))], remainder


def folded_mode(z, frac, ratio, gain, components):
    """Signed aliases of one period-to-period harmonic at the actual strobe."""
    k = np.arange(P)
    spectrum = np.fft.fft(z * np.exp(-2j * np.pi * frac * k / P)) / P
    f = 1000 * (np.where(k >= P // 2, k - P, k) + frac)
    delta = np.expm1(2j * np.pi * f / model.FS_HZ)
    bits = -(delta**2) / (float(ratio) + delta) * spectrum
    for h, amplitude in components:
        b = amplitude * float(gain) / 2
        bits[h] += float(ratio) * b / (float(ratio) + delta[h])
        bits[-h] = bits[h].conjugate()
    # Actual CIC capture at 255 + 256j, followed by 64 processing clocks.
    transfer = filt.response(f) * np.exp(2j * np.pi * f * 255 / model.FS_HZ)
    mask = (k > 8) & (k < P - 8) if frac == 0 else (k >= 8) & (k < P - 8)
    out = (bits * transfer * mask).reshape(model.DECIM, 16).sum(axis=0)
    return out, np.linalg.norm(bits[mask])


def upper_power(values, moment, ratio, gain, components, gains, modes, remainder):
    means, at, jumps, tv2, peak, gap = harmonics(values, moment, ratio)
    # Fractional turns and the distance to the 8 kHz cut are decided in
    # integer arithmetic. A bin crossing without an enclosure fails closed.
    gmax = max(gains)
    low_power = 0.0
    for m in modes:
        remainder_ticks = m * moment[0] % CIRCLE
        upper_ticks = remainder_ticks + m * (moment[1] - moment[0])
        assert m == 0 or (remainder_ticks > 0 and upper_ticks < CIRCLE)
        frac = remainder_ticks / CIRCLE
        assert m == 0 or 0 < frac < 1
        if m:
            z = (jumps * np.exp(-2j * np.pi * m * at)).sum(axis=0) / (2j * np.pi * m)
        else:
            z = means
        out, bit_norm = folded_mode(z, frac, ratio, gain, components if m == 0 else ())
        # Quadrature of z(t)*exp(-2pi*i*m*t) differs on a rational orbit by
        # at most (TV + 2pi*m*peak)/D, including the m=0 coefficient.
        err = gmax * (math.sqrt(tv2) + 2 * math.pi * m * peak) / MIN_DEN
        err += math.sqrt(model.DECIM) * RESPONSE_ERROR * bit_norm + 1e-10
        low_power += (1 if m == 0 else 2) * (np.linalg.norm(out) + err) ** 2

    tail = tv2 * remainder
    rms = math.sqrt(low_power + tail) + gmax * gap + filt.error_bounds(filt.SETTLE_SAMPLES)[0]
    scale = model.V_REF_V * max(1, 1 / float(gain))
    return (scale * rms) ** 2


def tone_cases():
    lo, hi = Fraction(3, 8) * Fraction(81, 110), Fraction(3, 8) * Fraction(121, 90)
    ratios = sorted({lo + i * (hi - lo) / 8 for i in range(9)} | {Fraction(3, 8)})
    cases = []
    for name, amp in (
        ("0.8", iv.mpf(".8")),
        ("-3dBFS", iv.mpf(10) ** (-iv.mpf(3) / 20)),
    ):
        for gain in (Fraction(i, 40) for i in range(38, 43)):
            cases.append((name, [(1, iv.mpc(0, -amp))], gain, ratios))
    for sign in (1, -1):
        tones = [(1, iv.mpc(0, -iv.mpf(".8")))]
        for h, a, p, s in (
            (15, ".0026342015927499356", "-2.035592505524126", 1),
            (17, ".004974662533492532", "-2.7258838600724618", sign),
        ):
            tones.append((h, s * iv.mpf(a) * iv.exp(iv.mpc(0, iv.mpf(p))) / 2))
        cases.append((f"15/17 sign {sign:+d}", tones, Fraction(1), [Fraction(3, 8)]))
    return cases


def worst_qualified(rows):
    if len({(name, g, r) for _, name, g, r in rows}) != 102:
        raise ValueError("expected bounds for 102 distinct original-phase inputs")
    for power, name, gain, ratio in rows:
        if not 0 <= power <= proposal.FOLD_LIMIT:
            raise ValueError(f"insufficient bound {power} V² for {name}, g={gain}, r={ratio}")
    return max(rows)


def check_original_tones(workers=1):
    iv.dps = 60
    mp.prec = iv.prec + 16
    gains = induced_gains()
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name, tones, gain, grid in tone_cases():
            values, moment = drive(tones, gain)
            modes, remainder = mode_bounds(moment, gains)
            amplitudes = [(h, complex(float(z.real.mid), float(z.imag.mid))) for h, z in tones]
            grade = partial(
                upper_power,
                values,
                moment,
                gain=gain,
                components=amplitudes,
                gains=gains,
                modes=modes,
                remainder=remainder,
            )
            group = list(zip(pool.map(grade, grid), grid, strict=True))
            power, ratio = max(group)
            print(
                f"{name}, g={gain}: {len(group)} bounds, worst {power:.9e} V² at r={ratio}",
                flush=True,
            )
            rows.extend((p, name, gain, r) for p, r in group)
    power, name, gain, ratio = worst_qualified(rows)
    print(
        f"{len(rows)} original free-running inputs: worst upper power {power:.9e} V² "
        f"({name}, g={gain}, r={ratio}), limit {proposal.FOLD_LIMIT:.9e} V²",
        flush=True,
    )
