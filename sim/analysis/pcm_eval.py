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
from bisect import bisect_right
from pathlib import Path

import noise_budget
import spectrum
from deadtime import crossings

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "behavioral"))
from decimator_selection import decimate  # noqa: E402

GUARD_S = 1e-9
SETTLE_WORDS = 16  # words discarded while the filter history fills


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
        i = bisect_right(time, t)
        v = q[i - 1] + (q[i] - q[i - 1]) * (t - time[i - 1]) / (time[i] - time[i - 1])
        bits.append(1 if v > vdd / 2 else 0)
    return bits


def figures(bits, record_words, f_tone_hz=1000.0):
    """Grade the last ``record_words`` PCM words of a bitstream.

    Raises ``ValueError`` when the bitstream is too short to leave the filter
    start-up outside the record, or when ``spectrum.analyze`` rejects it.
    """
    words = decimate(bits)
    if words.size < record_words + SETTLE_WORDS:
        raise ValueError(f"{words.size} PCM words cannot hold {record_words} "
                         f"after {SETTLE_WORDS} discarded")
    m = spectrum.analyze(words[-record_words:], f_tone_hz=f_tone_hz)
    return {
        "qd_sndr_db": m["sndr_db"],
        "qd_enob_bits": m["enob_bits"],
        "qd_sfdr_db": m["sfdr_db"],
        "sndr_with_noise_budget_db": noise_budget.with_noise_db(
            m["signal_power"], m["residual_power"]),
        "noise_budget_v2": noise_budget.total_v2(),
        "record_words": record_words,
        "clocks": len(bits),
    }
