"""Grade the DR-0002 recursive decimator candidate."""

import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction

import alias_grade
import dc_alias_check as dc
import modulator_check as model
import numpy as np
import proposal_check as proposal
import recursive_decimator as filt
from scipy.optimize import minimize_scalar

NEAR_EDGE_DC = Fraction(51, 511)
# Periods near 512 clocks put the first line at the band edge. The smaller
# denominators also produce doubled periods, and the longer ones test higher
# harmonics even when the fundamental is in band.
NEAR_EDGE_DENOMINATORS = (*range(249, 257), *range(500, 516), 767, 769, 1023, 1025)
# At unity gain and r=3/10, the reset orbit has these periods at both signs.
REVIEW_DC = (
    (Fraction(3, 1535), 1535),
    (Fraction(4, 2047), 24564),
    (Fraction(3, 3071), 3071),
    (Fraction(6, 3071), 12284),
)


def check_response():
    # The digital part is periodic at 64 kHz. At each of its images, the
    # CIC numerator repeats and its denominator grows up to modulator Nyquist.
    # From 24 kHz the mask is constant, so [24,88] kHz covers the worst image.
    frequencies = np.arange(0, 88001, 1.0)

    def db(f):
        return 20 * np.log10(np.maximum(np.abs(filt.response(f)), 1e-250))

    def margin(f):
        return -db(f) - np.minimum(80.0, -0.1 + 80.1 * (f - 8000) / 16000)

    def minimum(f, fun):
        y = fun(f)
        values = [y[0], y[-1]]
        for i in np.flatnonzero((y[1:-1] <= y[:-2]) & (y[1:-1] < y[2:])) + 1:
            values.append(minimize_scalar(fun, bounds=(f[i - 1], f[i + 1]), method="bounded").fun)
        return min(values)

    pb = frequencies[:8001]
    ripple = -minimum(pb, lambda f: -db(f)) - minimum(pb, db)
    mask = min(minimum(frequencies[8000:24001], margin), minimum(frequencies[24000:], margin))
    print(f"Response: {ripple:.8f} dB pp; minimum mask margin {mask:+.8f} dB", flush=True)
    assert abs(filt.response(0) - 1) < 1e-14 and ripple <= 0.1 and mask >= 0


def periodic_bands(bits, prefix):
    """Return in-band, transition and stopband coefficients at the output phase."""
    n = len(bits)
    bins = np.fft.fft(bits) / n
    k = np.arange(n)
    signed = np.where(2 * k <= n, k, k - n)
    f = signed * model.FS_HZ / n
    # Last CIC sample before the result at edge 319+256*j comes from
    # edge 255+256*j. Include the alignment of the proven orbit after reset.
    bins *= filt.response(f) * np.exp(2j * np.pi * signed * (255 - prefix) / n)
    stride = math.gcd(n, model.DECIM)
    words = n // stride
    index = (k * (model.DECIM // stride)) % words
    bands = []
    # Compare the exact input bin frequencies to the edges before rounding.
    hz_times_period = abs(signed) * int(model.FS_HZ)
    inband = hz_times_period <= 8000 * n
    stopband = hz_times_period >= 24000 * n
    for mask in (inband, ~(inband | stopband), stopband):
        out = np.zeros(words, complex)
        np.add.at(out, index[mask], bins[mask])
        bands.append(out)
    return bands


def fold(bits, prefix, scale):
    _, transition, stop = periodic_bands(bits, prefix)
    powers = [scale**2 * np.vdot(a, a).real for a in (transition, stop, transition + stop)]
    return (*powers[:2], powers[2] - sum(powers[:2]), powers[2])


def near_edge_dc_families():
    """Cover both input polarities across the proposed ±0.8 reference range."""
    levels = [
        Fraction(numerator, denominator)
        for denominator in NEAR_EDGE_DENOMINATORS
        for numerator in range(-(4 * denominator // 5), 4 * denominator // 5 + 1)
        if math.gcd(numerator, denominator) == 1
    ]
    for ratio in (dc.NOMINAL_R, dc.DC_RATIO_STRESS):
        yield ratio, levels


def grade_dc_families(name, families, expected_count):
    scale = model.V_REF_V
    error = scale * filt.error_bounds(filt.SETTLE_SAMPLES)[0]
    worst = (0.0,)
    total = 0
    for ratio, levels in families:
        for level in levels:
            result = dc.exact_cycle(level, ratio, max_clocks=16384)
            assert result is not None, (level, ratio)
            prefix, bits = result
            transition, stop, cross, power = fold(bits, len(prefix), scale)
            bound = (math.sqrt(power) + error) ** 2
            worst = max(worst, (bound, level, ratio, len(bits), transition, stop, cross))
        total += len(levels)
        print(f"{name} DC r={ratio}: {len(levels)} exact cycles", flush=True)
    bound, level, ratio, period, transition, stop, cross = worst
    print(
        f"{name} DC worst upper power {bound:.9e} V² at {level} V_REF, r={ratio}, "
        f"period {period} (transition={transition:.9e}, stop={stop:.9e}, cross={cross:.9e} V²)",
        flush=True,
    )
    assert total == expected_count and bound <= proposal.FOLD_LIMIT


def check_near_edge_control():
    """Compare the EE counterexample's signed fold with direct fixed PCM."""
    prefix, orbit = dc.settled_dc_cycle(NEAR_EDGE_DC, dc.NOMINAL_R)
    assert not prefix and len(orbit) == 511
    scale = model.V_REF_V
    error, tail, _ = filt.error_bounds(filt.SETTLE_SAMPLES)
    spectral = fold(orbit, 0, scale)[-1]
    bound = (math.sqrt(spectral) + scale * error) ** 2
    stream = np.resize(orbit, filt.capture_clocks(len(orbit)))
    words = np.fromiter(filt.pcm_counts(stream), dtype=np.int64)[-len(orbit) :]
    assert len(words) == len(orbit)
    serial = np.var(scale * words / filt.STATE)
    print(
        f"DC {NEAR_EDGE_DC} V_REF, {len(orbit)} clocks: "
        f"signed-fold upper {bound:.9e} V², direct fixed PCM before rounding {serial:.9e} V²",
        flush=True,
    )
    assert max(bound, serial) <= proposal.FOLD_LIMIT
    assert abs(math.sqrt(serial) - math.sqrt(spectral)) <= scale * (error + 2 * tail)


def check_sampled_dc():
    check_near_edge_control()
    grade_dc_families("Original", dc.dc_families(), 850)
    grade_dc_families("Near-edge", near_edge_dc_families(), 28724)


def review_dc_power(level, period):
    """Compare the signed fold with one settled word period of fixed-point MACs."""
    result = dc.exact_cycle(level, dc.DC_RATIO_STRESS, max_clocks=period)
    assert result is not None, level
    prefix, orbit = result
    assert not prefix and len(orbit) == period, level
    inband, transition, stop = periodic_bands(orbit, len(prefix))
    word_period = len(inband)
    stream = np.resize(orbit, filt.capture_clocks(word_period))
    words = np.fromiter(filt.pcm_counts(stream), dtype=np.int64)
    assert len(words) == filt.DISCARD + word_period, level

    def waveform(bins):
        return np.roll(np.fft.ifft(bins).real * word_period, -filt.DISCARD)

    scale = model.V_REF_V
    error, tail, _ = filt.error_bounds(filt.SETTLE_SAMPLES)
    # Longer DC orbits have wanted-band lines. Subtract their filtered
    # waveform at the actual strobe, keeping any aliases that share its bins.
    serial = scale * (words[filt.DISCARD :] / filt.STATE - waveform(inband))
    spectral = scale * waveform(transition + stop)
    assert np.max(np.abs(serial - spectral)) <= scale * (error + 2 * tail), level
    rms = math.sqrt(np.mean(spectral**2))
    return (
        rms**2,
        max(0.0, rms - scale * error) ** 2,
        (rms + scale * error) ** 2,
        float(np.mean(serial**2)),
    )


def check_dc():
    failures = []
    for magnitude, period in REVIEW_DC:
        for level in (-magnitude, magnitude):
            power, lower, upper, serial = review_dc_power(level, period)
            if lower > proposal.FOLD_LIMIT or serial > proposal.FOLD_LIMIT:
                status = "FAIL"
            elif upper <= proposal.FOLD_LIMIT:
                status = "PASS"
            else:
                status = "PENDING"
            print(
                f"{status} DC {level} V_REF, r={dc.DC_RATIO_STRESS}, period {period}: "
                f"fold {power:.9e}, lower {lower:.9e}, upper {upper:.9e}, "
                f"fixed PCM before rounding {serial:.9e} V²",
                flush=True,
            )
            if status != "PASS":
                failures.append(level)
    assert not failures, f"Row 3.5 lacks a passing grade at {', '.join(map(str, failures))} V_REF"


def dc_edge_line():
    """Measure an isolated line 31 mHz above the passband endpoint."""
    level = Fraction(511, 261631)
    period = 784893
    harmonic = 1533
    result = dc.exact_cycle(level, dc.DC_RATIO_STRESS, max_clocks=period)
    if result is None:
        raise ValueError(f"No exact DC orbit for {level} V_REF within {period} clocks")
    prefix, orbit = result
    if prefix or len(orbit) != period or math.gcd(period, model.DECIM) != 1:
        raise ValueError(f"Unexpected reset orbit or alias collisions for {level} V_REF")
    # Downsampling permutes the period's DFT bins. At any fixed strobe,
    # no other input bin can cancel this conjugate pair.
    frequency = harmonic * model.FS_HZ / period
    coefficient = np.fft.rfft(orbit)[harmonic] / period
    pin_rms = math.sqrt(2) * model.V_REF_V * abs(coefficient)
    return frequency, pin_rms


def check_dc_edge():
    frequency, pin_rms = dc_edge_line()
    limit_rms = math.sqrt(proposal.FOLD_LIMIT)
    roundoff_rms = model.V_REF_V * filt.error_bounds(filt.SETTLE_SAMPLES)[0]
    required_db = 20 * math.log10(pin_rms / (limit_rms + roundoff_rms))
    gain = abs(filt.response(frequency))
    lower_power = max(0.0, pin_rms * gain - roundoff_rms) ** 2
    status = "FAIL" if lower_power > proposal.FOLD_LIMIT else "PENDING"
    print(
        f"{status} DC 511/261631 V_REF, r={dc.DC_RATIO_STRESS}: "
        f"line at {frequency:.9f} Hz, {pin_rms * 1e6:.6f} µV RMS before filtering; "
        f"requires {required_db:.6f} dB attenuation with {roundoff_rms * 1e6:.6f} µV "
        f"arithmetic allowance; candidate gives {-20 * math.log10(gain):.6f} dB; "
        f"folded power lower bound {lower_power:.9e} V²",
        flush=True,
    )
    # Even a lower bound within the limit leaves the total unqualified.
    raise SystemExit(1 if status == "FAIL" else 2)


def check_replays(workers=1):
    """Grade each periodic capture and bound its original free-running drive."""
    from original_tone_bound import check_original_tones

    n = proposal.N_CLOCKS
    tone_period = round(model.FS_HZ / 1000)
    worst = count = diverged = 0
    error = filt.error_bounds(filt.SETTLE_SAMPLES)[0]

    def grade(bits, g):
        scale = model.V_REF_V * max(1.0, 1 / g)
        power = fold(bits, 0, scale)[-1]
        return (math.sqrt(power) + scale * error) ** 2

    for amplitude in (0.8, 10 ** (-3 / 20)):
        drive = model.tone(amplitude, n // tone_period + 1, n + tone_period)
        for g in proposal.MATCH_GAIN:
            for r in proposal.R_GRID:
                coef = dict(
                    model.COEF, b1=model.COEF["a1"] * g, c1=r * model.COEF["a2"] / model.COEF["a1"]
                )
                stream = model.loop(drive, coef)[0]
                worst = max(worst, grade(stream[:n], g))
                count += 1
                diverged += stream[:tone_period] != stream[n:]
    phase15, phase17 = -2.035592505524126, -2.7258838600724618
    wanted = model.tone(0.8, 1, tone_period)
    for sign in (1, -1):
        drive = [
            v
            + 0.0026342015927499356 / 2 * math.cos(math.tau * 15000 * i / model.FS_HZ + phase15)
            + sign
            * 0.004974662533492532
            / 2
            * math.cos(math.tau * 17000 * i / model.FS_HZ + phase17)
            for i, v in enumerate(wanted)
        ]
        settle = 32768
        stream = model.loop(drive * ((settle + n) // tone_period + 1), model.COEF)[0][settle:]
        bits = stream[:n]
        diverged += bits[:tone_period] != stream[n:]
        for shift in (0, 97) if sign == 1 else (0,):
            worst = max(worst, grade(bits[-shift:] + bits[:-shift] if shift else bits, 1.0))
            count += 1
    print(
        f"{count} original periodic replays, worst upper power {worst:.9e} V²; "
        f"{diverged} free-running continuations diverge",
        flush=True,
    )
    assert count == 103 and worst <= proposal.FOLD_LIMIT
    check_original_tones(workers)


def check_pcm():
    error, tail, max_state = filt.error_bounds(filt.SETTLE_SAMPLES)
    print(
        f"Fixed arithmetic bound {error:.4e}, omitted history {2 * tail:.4e} FS; "
        f"max section state {max_state:.3f} FS",
        flush=True,
    )
    assert (error + 2 * tail) * 32768 < 1 / 64
    probes = np.random.default_rng(5).choice((-1, 1), size=4096)
    direct = probes
    for _ in range(filt.ORDER):
        direct = np.convolve(direct, np.ones(filt.R, dtype=np.int64))
    capture_edges = np.arange(filt.R - 1, len(probes), filt.R)
    assert np.array_equal(filt.cic_samples(probes), direct[capture_edges - filt.ORDER])
    # Check the digital settling, full-scale rails, signs and half-LSB ties.
    half = 1 << (filt.PCM_SHIFT - 1)
    for value, want in ((-half - 1, -1), (-half, 0), (half - 1, 0), (half, 1)):
        assert filt.pcm16(value) == want
    for ones, want in ((16, 32767), (0, -32768), (9, 4096), (7, -4096)):
        clocks = filt.capture_clocks(3)
        stream = np.resize([1] * ones + [-1] * (16 - ones), clocks)
        result = list(filt.pcm_counts(stream))
        assert len(result) == filt.DISCARD + 3
        assert [filt.pcm16(x) for x in result[-3:]] == [want] * 3
    reset = 1111
    pattern = np.tile([1, -1, 1], 1000)
    strobes = list(filt.strobes(pattern, (reset,), settle_frames=2))
    expected = [319, 575, 831, 1087] + list(range(reset + 320, len(pattern), 256))
    assert [edge for edge, _ in strobes] == expected
    assert all(dict(strobes)[edge] == 0 for edge in (319, 575, reset + 320, reset + 576))
    alternate = pattern.copy()
    alternate[reset + 1 : reset + 513] *= -1
    assert strobes == list(filt.strobes(alternate, (reset,), settle_frames=2))
    controls = [(dc.DC, dc.NOMINAL_R)]
    for ratio, rows, _, _ in dc.grade_dc_family():
        controls.extend(
            (level, ratio) for level, _, _, power in rows if power > proposal.FOLD_LIMIT
        )
    assert len(controls) == 22
    for level, ratio in controls:
        prefix, orbit = dc.settled_dc_cycle(level, ratio)
        length = len(orbit) // math.gcd(len(orbit), 256)
        clocks = filt.capture_clocks(length)
        stream = prefix + list(np.resize(orbit, clocks - len(prefix)))
        words = list(filt.pcm_counts(stream))[-length:]
        _, transition, stop = periodic_bands(orbit, len(prefix))
        waveform = np.fft.ifft(transition + stop).real * length
        target = float(level) + np.roll(waveform, -filt.DISCARD)
        assert np.max(np.abs(np.array(words) / filt.STATE - target)) <= error + 2 * tail, level
    print(
        "Fixed PCM: rails, signed DC, both ties, reset phase and all 22 legacy orbit checks pass",
        flush=True,
    )


def blocker(job):
    frequency, gain, ratio, phase, wanted, levels, lengths = job
    # Preserve the reset trajectory, grade both lengths after the IIR settles.
    skip = filt.DISCARD
    n = filt.capture_clocks(max(lengths))
    clk = np.arange(n)
    dc_level = float(dc.DC) / gain if wanted == "idle" else 0.5 if wanted == "DC" else 0.0
    base = np.full(n, dc_level)
    if wanted == "sine":
        base = 0.5 * np.sin(2 * np.pi * alias_grade.folded_hz(frequency) * clk / model.FS_HZ)
    coef = dict(
        model.COEF, b1=model.COEF["a1"] * gain, c1=ratio * model.COEF["a2"] / model.COEF["a1"]
    )

    def output(drive):
        bits = model.loop(drive.tolist(), coef)[0]
        mac = np.fromiter(filt.pcm_counts(bits), np.int64)[skip:]
        return mac / (1 << filt.PCM_SHIFT), np.array([filt.pcm16(int(x)) for x in mac])

    off = output(base) if wanted != "off" else (0, 0)
    # Original 8192 Hz grid repeats a 500-clock table from reset.
    if wanted == "idle":
        sine = np.resize([math.sin(math.tau * i / 500 + phase) for i in range(500)], n)
    else:
        sine = np.sin((math.tau * frequency / model.FS_HZ) * clk + phase)
    results = []
    for level in levels:
        on = output(base + 10 ** (level / 20) * sine)
        for length in lengths:
            grades = [
                alias_grade.component_dbfs((a - b)[:length], frequency) for a, b in zip(on, off)
            ]
            results.append((*grades, frequency, gain, ratio, phase, wanted, level, length))
    return results


def check_blockers(workers):
    jobs = []
    for gain, ratio in dc.SETTINGS:
        for i in range(dc.PHASE_COUNT):
            jobs.append(
                (
                    8192.0,
                    gain,
                    ratio,
                    math.tau * i / dc.PHASE_COUNT,
                    "idle",
                    [dc.PLANNING_DBFS - d for d in dc.EXTRA_DB],
                    (500, 2000),
                )
            )
    for f in (8062.5, 8093.75, 15000.0):
        levels = [proposal.mask_db(f) - 79.75 - d for d in (0, 1)]
        for gain, ratio in (dc.SETTINGS[0], *dc.SETTINGS[2:]):
            for phase in (0, math.pi / 2, 13 / 3) if f == 8093.75 else (0, math.pi / 2):
                for wanted in ("off", "DC", "sine"):
                    jobs.append((f, gain, ratio, phase, wanted, levels, (512,)))
    # Include the CIC images, aliases at DC and Nyquist, and the earlier
    # unity-gain 150 kHz and wide-stress 8062.5 Hz tests. DC/Nyquist need
    # multiple blocker phases even for a fixed pin level.
    for f in (8062.5, 8125.0, 16000.0, 24000.0, 56000.0, 64000.0, 127000.0, 150000.0):
        level = min(proposal.gain_db(model.DC_MAX), proposal.mask_db(f) - 79.75)
        for gain, ratio in (
            (1.0, proposal.R_NOM),
            (1.0, proposal.R_MAX),
            (1.1 / 0.9, proposal.R_NOM * 0.9 * 1.1 / 0.9),
        ):
            for phase in (0.0, math.pi / 2):
                jobs.append((f, gain, ratio, phase, "off", (level, level - 1), (512,)))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = [row for group in pool.map(blocker, jobs) for row in group]
    for f in sorted({r[2] for r in rows}):
        group = [r for r in rows if r[2] == f]
        for i, label in enumerate(("unrounded", "PCM16")):
            worst = max(group, key=lambda r: r[i])
            print(f"{f:g} Hz {len(group)} grades, worst {label}: {worst}", flush=True)
    assert len(rows) == 1746 and max(max(row[:2]) for row in rows) <= alias_grade.LIMIT_DBFS


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("the grading checks require Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "checks", nargs="+", choices=("response", "dc", "dc-edge", "dc-samples", "pcm", "replays", "blockers")
    )
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    for check in args.checks:
        if check == "blockers":
            check_blockers(args.workers)
        elif check == "replays":
            check_replays(args.workers)
        else:
            {
                "response": check_response,
                "dc": check_dc,
                "dc-edge": check_dc_edge,
                "dc-samples": check_sampled_dc,
                "pcm": check_pcm,
            }[check]()
