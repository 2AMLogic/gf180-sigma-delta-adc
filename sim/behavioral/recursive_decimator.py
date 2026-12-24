"""Behavioral witness for DR-0002. CIC5 /64, droop correction, elliptic /4."""

import math

import modulator_check as model
import numpy as np

RATE = 64000
R = 64
ORDER = 5
COEF_BITS = 20
STATE_BITS = 34
Q = 1 << COEF_BITS
STATE = 1 << STATE_BITS
PCM_SHIFT = STATE_BITS - 15
# Parallel sections of a 19th-order elliptic low-pass at 64 kS/s. See DR-0002
# for the prototype and residue conversion. Each row is b0, b1, a1, a2.
SECTIONS = (
    (-1593280, 0, -761559, 0),
    (109314, -596839, -1517181, 622051),
    (746270, -289622, -1504822, 765616),
    (-412622, 346981, -1494011, 891233),
    (105114, -179823, -1487291, 969420),
    (16576, 46500, -1483762, 1010752),
    (-31576, 7237, -1482084, 1030986),
    (15565, -13341, -1481397, 1040591),
    (-2727, 5492, -1481308, 1045194),
    (-466, -630, -1481771, 1047647),
)
EQUALIZER = (10, -93, 422, -93, 10)


def response(frequency):
    """Complex gain, relative to the newest modulator edge in the frame."""
    f = np.asarray(frequency)
    q = np.exp(-2j * np.pi * f / RATE)
    lowpass = 1 + sum(
        (1 - q) * (b0 + b1 * q) / (Q + a1 * q + a2 * q * q) for b0, b1, a1, a2 in SECTIONS
    )
    equalizer = sum(tap * q**i for i, tap in enumerate(EQUALIZER)) / 256
    delay = ORDER + ORDER * (R - 1) / 2
    cic = (np.sinc(f / RATE) / np.sinc(f / model.FS_HZ)) ** ORDER
    return cic * np.exp(-2j * np.pi * f * delay / model.FS_HZ) * equalizer * lowpass


def error_bounds(samples):
    """Absolute fixed-state error and omitted linear impulse tail in DAC units.

    Bound the inverse denominator for state rounding. For omitted input
    history use the full section's impulse tail, including its numerator.
    The caller supplies the number of valid equalizer samples (at least two).
    """
    error = 0.5 / STATE  # direct path of the rounded equalizer
    tail = max_state = 0.0
    x_max = sum(map(abs, EQUALIZER)) / 256 + 0.5 / STATE
    for b0, b1, a1, a2 in SECTIONS:
        if a2:
            radius = math.sqrt(a2 / Q)
            real = -a1 / (2 * Q)
            pole = complex(real, math.sqrt(a2 / Q - real**2))
            constant = radius / pole.imag
            tail_scale = abs((pole - 1) * (b0 * pole + b1)) / (Q * pole.imag)
        else:
            radius = abs(a1 / Q)
            pole = -a1 / Q
            constant = 1.0
            tail_scale = abs((pole - 1) * b0) / Q
        impulse_bound = constant / (1 - radius)
        numerator_norm = (abs(b0) + abs(b1 - b0) + abs(b1)) / Q
        error += (1 + numerator_norm) * impulse_bound / (2 * STATE)
        section_max = x_max * numerator_norm * impulse_bound
        max_state = max(max_state, section_max + impulse_bound / (2 * STATE))
        tail += x_max * tail_scale * radius ** (samples - 1) / (1 - radius)
    return error, tail, max_state


# After this many 64 kS/s samples the omitted history is below 1/64 PCM LSB.
# The CIC and equalizer can have ten incomplete samples after reset. The
# capture code uses zero prehistory in bipolar units; the bound also covers
# the difference between two arbitrary bounded prehistories (factor two).
SETTLE_SAMPLES = 40000
DISCARD = (SETTLE_SAMPLES + 10 + 3) // 4


def capture_clocks(retained_words, settle_frames=0):
    """Clock count through the strobe for the last retained word."""
    return (settle_frames + DISCARD + retained_words) * model.DECIM + R


def cic_samples(bits):
    """Registered modular CIC. Sample the pre-edge integrator value at 63,127,...

    Bipolar arithmetic with zero initial history. uint64 wrap is exact for
    the comb difference (true magnitude <= 64**5).
    """
    stage = np.asarray(bits, dtype=np.int64).view(np.uint64)
    for _ in range(ORDER):
        stage = np.cumsum(stage, dtype=np.uint64)
    comb = stage[R - 1 - ORDER :: R][: len(bits) // R]
    for _ in range(ORDER):
        comb = np.diff(comb, prepend=np.uint64(0))
    return comb.view(np.int64)


def pcm_counts(bits, settle_frames=0):
    """Yield integer Q34 outputs, one per 256 clocks, prior to PCM conversion.

    The MAC consumes the previous 64-clock tick's CIC sample. The first valid
    is at edge 319 (frame end 255 plus 64 processing clocks).
    """
    completed = max(0, (len(bits) - R) // model.DECIM)
    if settle_frames < 0:
        raise ValueError("analog settling frames must be nonnegative")
    yield from (0 for _ in range(min(completed, settle_frames)))
    completed -= settle_frames
    if completed <= 0:
        return
    cic = cic_samples(bits[settle_frames * model.DECIM :])
    # A CIC sample is Q30. The equalizer adds eight fractional bits, so
    # round the Q38 result once to the state precision before differencing.
    shift = ORDER * (R.bit_length() - 1) + 8 - STATE_BITS
    equalized = (np.convolve(cic, EQUALIZER)[: 4 * completed] + (1 << (shift - 1))) >> shift
    old_x = old_d = 0
    past = [(0, 0)] * len(SECTIONS)
    for n, sample in enumerate(equalized):
        x = int(sample)
        delta = x - old_x
        total = x
        for j, (b0, b1, a1, a2) in enumerate(SECTIONS):
            last, previous = past[j]
            acc = b0 * delta + b1 * old_d - a1 * last - a2 * previous
            state = (acc + Q // 2) >> COEF_BITS
            past[j] = (state, last)
            total += state
        old_x, old_d = x, delta
        if n % 4 == 3:
            yield total


def pcm16(value):
    return min(32767, max(-32768, (value + (1 << (PCM_SHIFT - 1))) >> PCM_SHIFT))


def strobes(bits, reset_edges=(), settle_frames=0):
    """Edge and signed PCM for each one-clock valid pulse over reset epochs."""
    start = 0
    for end in (*reset_edges, len(bits)):
        if not start <= end <= len(bits):
            raise ValueError("reset edges must be ordered and inside the capture")
        for j, mac in enumerate(pcm_counts(bits[start:end], settle_frames)):
            yield start + 319 + 256 * j, pcm16(mac)
        start = end + 1
