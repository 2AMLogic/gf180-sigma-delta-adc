"""Modulator waveform to PCM spectrum figures, through the DR-0003 chain.

The bitstream is read from ``q`` where ``phi2`` leaves the rail (after the
comparator decision, as ``dac_sign_eval``), decimated by the behavioral model
of the CIC4 plus 53-tap FIR chain, and graded by ``spectrum.analyze``.

The SNDR, ENOB and SFDR returned as ``qd_*`` hold quantization and distortion
only.  ``sndr_with_noise_budget_db`` adds the analytic 125 C budget of
``noise_budget``; it is an estimate, not a simulated figure.

NumPy and SciPy are required (the decimator model imports them).
"""

from __future__ import annotations

import sys
from pathlib import Path

import noise_budget
import spectrum
from deadtime import crossings, interpolate

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "behavioral"))
from decimator_selection import F_OUT, decimate  # noqa: E402

GUARD_S = 1e-9
SETTLE_WORDS = 16  # words discarded while the filter history fills
PERIOD_S = 244.140625e-9  # spec row 2.1
# fraction of a period a capture sample may sit off the clock grid: wrdata prints 13 significant
# digits, 2e-8 of a period at the end of the record, against a full period for a dropped sample
GRID_TOLERANCE = 1e-6


def bitstream(waveform, vdd, start_s):
    """One 0/1 decision per clock after ``start_s`` (the reset release)."""
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    time, q = cols[0], cols[names.index("v(q)")]
    bits = []
    for t, rising in crossings(time, cols[names.index("v(p2)")], 0.1 * vdd):
        t -= GUARD_S
        if not rising or t <= start_s:
            continue
        bits.append(1 if interpolate(time, q, t) > vdd / 2 else 0)
    return bits


def capture_bits(text, vdd, start_s, period_s=PERIOD_S):
    """One 0/1 decision per clock from a PCM capture file.

    ``text`` is what the capture decks write (``sim/modulator/pcm_capture.py``):
    ``wrdata`` rows of ``<time> <v(q)>`` where the control block resampled the
    latch at every multiple of the clock period.  Sample ``s`` reads the
    decision of strobe ``s - 1``, which the latch holds until the next strobe.
    Samples at or before ``start_s`` (the reset release) are dropped, as
    :func:`bitstream` drops them.  A row off the clock grid (a dropped or
    repeated sample) and a read between 0.1 and 0.9 VDD are errors.
    """
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or any(len(row) != 2 for row in rows):
        raise ValueError("capture rows must hold a time and one value")
    bits = []
    for s, (t, v) in enumerate(rows):
        t, v = float(t), float(v)
        if not abs(t - s * period_s) <= GRID_TOLERANCE * period_s:
            raise ValueError(f"capture sample {s} is off the clock grid: {t} s")
        if t <= start_s:
            continue
        if not (v <= 0.1 * vdd or v >= 0.9 * vdd):
            raise ValueError(f"unresolved decision at {t} s: {v} V")
        bits.append(1 if v > vdd / 2 else 0)
    if not bits:
        raise ValueError("capture holds no decision after the reset release")
    return bits


def capture_figures(text, vdd, start_s, record_words, f_tone_hz=1000.0, period_s=PERIOD_S):
    """Grade a PCM capture file: :func:`figures` on :func:`capture_bits`.

    ``clocks`` counts the post-reset decisions in the file and
    ``capture_end_s`` is the time of its last sample; a file too short to
    leave the filter start-up outside the record raises ``ValueError``.
    """
    bits = capture_bits(text, vdd, start_s, period_s)
    last = float(text.split()[-2])
    out = figures(bits, record_words, f_tone_hz)
    out.update(clocks=len(bits), capture_end_s=last)
    return out


def figures(bits, record_words, f_tone_hz=1000.0):
    """Grade the last ``record_words`` PCM words of a bitstream.

    Raises ``ValueError`` when the bitstream is too short to leave the filter
    start-up outside the record, or when ``spectrum.analyze`` rejects it.
    """
    words = decimate(bits)
    if words.size < record_words + SETTLE_WORDS:
        raise ValueError(f"{words.size} PCM words cannot hold {record_words} "
                         f"after {SETTLE_WORDS} discarded")
    m = spectrum.analyze(words[-record_words:], fs_hz=F_OUT,
                         f_tone_hz=f_tone_hz)
    return {
        "qd_sndr_db": m["sndr_db"],
        "qd_enob_bits": m["enob_bits"],
        "qd_sfdr_db": m["sfdr_db"],
        "tone_bin": m["tone_bin"],
        "spur_hz": m["spur_hz"],
        "sndr_with_noise_budget_db": noise_budget.with_noise_db(
            m["signal_power"], m["residual_power"]),
        "noise_budget_v2": noise_budget.total_v2(),
        "record_words": record_words,
        "clocks": len(bits),
    }
