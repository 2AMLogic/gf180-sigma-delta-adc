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

import math
import sys
from pathlib import Path

import noise_budget
import spectrum
from deadtime import crossings, interpolate
from equiv_eval import TRIP_V

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "behavioral"))
from decimator_selection import F_OUT, decimate  # noqa: E402

GUARD_S = 1e-9
SETTLE_WORDS = 16  # words discarded while the filter history fills
PERIOD_S = 244.140625e-9  # spec row 2.1
# ngspice linearize accumulates the step. Over 676,241 rows the printed time
# drifts by up to 1.14e-5 grid steps. A missing or duplicate row shifts it by one.
GRID_TOLERANCE = 1e-4  # fraction of one grid step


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


def capture(text, vdd, start_s, period_s=PERIOD_S, steps=1):
    """One ``(decision, x2)`` pair per clock from a PCM capture file.

    ``text`` is what the capture decks write (``sim/modulator/pcm_capture.py``):
    ``wrdata`` rows of ``<time> <v(q)>`` or, when the deck also reads the
    comparator's input, ``<time> <v(q)> <time> <v(x2)>`` on the ``linearize``
    grid of ``steps`` rows per clock period.  Row ``s * steps`` is taken at
    ``s`` clock periods and reads the decision of strobe ``s - 1``, which the
    latch holds until the next strobe; with ``x2``, row ``(s - 1) * steps + 1``
    reads ``x2`` in the hold before that strobe.  Samples at or before
    ``start_s`` (the reset release) are dropped, as :func:`bitstream` drops
    them.  Timestamps and graded voltages must be finite. A row off the grid
    or a latch read between 0.1 and 0.9 VDD is an error. ``x2`` is None in a
    two-column file.
    """
    return capture_rows(read_rows(text), vdd, start_s, period_s, steps)


def read_rows(text):
    """The rows of a capture's text: the fields of each line that holds any."""
    return [line.split() for line in text.splitlines() if line.strip()]


def capture_rows(rows, vdd, start_s, period_s=PERIOD_S, steps=1):
    """One ``(decision, x2)`` pair per clock from a capture's rows, as :func:`read_rows`
    reads them or :func:`splice_rows` joins them (see :func:`capture`)."""
    width = len(rows[0]) if rows else 0
    if width not in (2, 4) or any(len(row) != width for row in rows):
        raise ValueError("capture rows must hold a time and one value, or the comparator's input too")
    if width == 4 and steps == 1:
        raise ValueError("a capture with the comparator's input needs more than one row per clock")
    grid = period_s / steps
    pairs = []
    for k, row in enumerate(rows):
        t = float(row[0])
        if not math.isfinite(t) or abs(t - k * grid) > GRID_TOLERANCE * grid:
            raise ValueError(f"capture row {k} is off the grid: {t} s")
        # wrdata prints the very same time for both vectors, including its drift.
        if width == 4 and float(row[2]) != t:
            raise ValueError(f"capture row {k} carries two times: {t} s")
        if k % steps or t <= start_s:
            continue
        v = float(row[1])
        if not math.isfinite(v) or not (v <= 0.1 * vdd or v >= 0.9 * vdd):
            raise ValueError(f"unresolved decision at {t} s: {v} V")
        x2 = None
        if width == 4 and k >= steps:
            hold = k - steps + 1
            x2 = float(rows[hold][3])
            if not math.isfinite(x2):
                raise ValueError(f"non-finite x2 at capture row {hold}: {x2} V")
        pairs.append((1 if v > vdd / 2 else 0, x2))
    if not pairs:
        raise ValueError("capture holds no decision after the reset release")
    return pairs


def capture_bits(text, vdd, start_s, period_s=PERIOD_S, steps=1):
    """One 0/1 decision per clock from a PCM capture file (see :func:`capture`)."""
    return [bit for bit, _ in capture(text, vdd, start_s, period_s, steps)]


SEAM_V = 1e-5  # the tail's first row may differ from the head's last by this much (V)


def splice(head_text, tail_text, period_s=PERIOD_S, steps=1):
    """One capture from the two halves of a transient that spans two jobs.

    ``head_text`` is the head deck's capture, to the splice; ``tail_text`` is
    the tail deck's, whose time starts at the splice (``sim/modulator/pcm_capture.py``).
    The tail's first row is the splice instant, which the head's last row
    already holds: the two must agree within :data:`SEAM_V`, or the tail did
    not restart from the head's state.  Returns the text :func:`capture` reads:
    the head's rows as written, then :func:`splice_rows`' tail rows.
    """
    head = read_rows(head_text)
    joined = splice_rows(head, read_rows(tail_text), period_s, steps)
    lines = [line for line in head_text.splitlines() if line.strip()]
    return "\n".join(lines + [" ".join(row) for row in joined[len(head):]]) + "\n"


def splice_rows(head, tail, period_s=PERIOD_S, steps=1):
    """One capture's rows from the two halves of a transient that spans two jobs.

    ``head`` and ``tail`` are :func:`read_rows`' rows of the two captures
    :func:`splice` joins.  The tail's first row is the splice instant, which
    the head's last row already holds: the two must agree within
    :data:`SEAM_V`, or the tail did not restart from the head's state.
    Returns the rows :func:`capture_rows` reads: the head's, then the tail's
    from its second row with the splice added to their times (printed to
    thirteen digits, one more than ``wrdata`` gives at ``numdgt`` 12, so the
    sum stays on the grid).
    """
    width = len(head[0]) if head else 0
    if width not in (2, 4) or any(len(row) != width for row in head + tail):
        raise ValueError("capture rows must hold a time and one value, or the comparator's input too")
    if len(tail) < 2:
        raise ValueError("the tail holds nothing beyond the splice")
    t_a = (len(head) - 1) * period_s / steps
    for a, b in zip(head[-1][1::2], tail[0][1::2]):
        if abs(float(a) - float(b)) > SEAM_V:
            raise ValueError(f"the tail's first row is not the head's last: {tail[0]} against {head[-1]}")
    joined = list(head)
    for row in tail[1:]:
        t = f"{float(row[0]) + t_a:.13e}"
        joined.append([t if i % 2 == 0 else v for i, v in enumerate(row)])
    return joined


def decision_errors(bits, x2, trip_v=TRIP_V):
    """``(count, largest |x2|)`` of decisions made against their own ``x2`` by more than ``trip_v``.

    Spec row 3.6 assigns no decision inside the comparator's trip region
    (:data:`equiv_eval.TRIP_V`); outside it a decision of 1 means ``x2`` was
    positive.  ``x2`` is read in the hold before each strobe, so the kickback
    of the regenerating latch is not in it.
    """
    count, largest = 0, 0.0
    for bit, v in zip(bits, x2):
        if v is None:
            continue
        if not math.isfinite(v):
            raise ValueError(f"non-finite x2: {v} V")
        if (2 * bit - 1) * v < -trip_v:
            count += 1
            largest = max(largest, abs(v))
    return count, largest


def capture_figures(text, vdd, start_s, record_words, f_tone_hz=1000.0, period_s=PERIOD_S, steps=1):
    """Grade a PCM capture file: :func:`figures` on :func:`capture_bits`.

    ``clocks`` counts the post-reset decisions in the file and
    ``capture_end_s`` is the time of its last sample; a file too short to
    leave the filter start-up outside the record raises ``ValueError``.  A
    file with the comparator's input also carries ``decision_errors`` and
    ``decision_error_max_abs_x2_v`` (:func:`decision_errors`); without it
    both are None.
    """
    return capture_figures_rows(read_rows(text), vdd, start_s, record_words, f_tone_hz, period_s, steps)


def capture_figures_rows(rows, vdd, start_s, record_words, f_tone_hz=1000.0, period_s=PERIOD_S, steps=1):
    """Grade a capture's rows (see :func:`capture_figures`): ``rows`` is what :func:`read_rows`
    reads or :func:`splice_rows` joins."""
    pairs = capture_rows(rows, vdd, start_s, period_s, steps)
    bits = [bit for bit, _ in pairs]
    # the last row's time; its second copy, where wrdata repeats it, was checked to agree
    last = float(rows[-1][0])
    out = figures(bits, record_words, f_tone_hz)
    out.update(clocks=len(bits), capture_end_s=last)
    x2 = [v for _, v in pairs]
    if any(v is not None for v in x2):
        if any(v is None for v in x2):
            raise ValueError("the capture reads the comparator input at some strobes only")
        errors, largest = decision_errors(bits, x2)
        out.update(decision_errors=errors, decision_error_max_abs_x2_v=largest)
    else:
        out.update(decision_errors=None, decision_error_max_abs_x2_v=None)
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
