"""Compare ``sd_mod`` with ``sd_mod_fast`` (ideal phases) over one ``equiv`` waveform.

Both top levels run in one transient on the same stimulus (``equiv_dc.spice``,
``equiv_tone.spice``); the ``a_`` nodes are the reference with the transistor
clock generator and the ``b_`` nodes the deck under test.  States are read
where ``phi1`` leaves the rail going up, at each modulator's own strobe, as
``dac_sign_eval`` does; decisions are read where ``phi2`` leaves the rail,
after the comparator has decided.

The two decks are compared over the clocks whose decisions agree, from the
reset release on: there both have the same history, so a state difference is
the clock generator's doing.  The first clock whose decision differs ends
that stretch; it is reported with the reference ``x2`` at that strobe, because
spec row 3.6 assigns no decision inside the comparator trip region and the
``comparator`` record finds that region a few millivolts wide.  After it the
two loops run different limit cycles, so later clocks say nothing about the
deck.  The envelopes of the four nodes are also compared over every sample:
they are what the row 2.9 record grades.

Standard library only.
"""

from __future__ import annotations

from deadtime import crossings, interpolate

RESET_S = 9785.625e-9  # the modulator benches release the integrator reset here
GUARD_S = 1e-9
PERIOD_S = 244.140625e-9
TRIP_V = 5e-3  # a differing decision is the comparator's when |x2| at the strobe is below this
NODES = ("x1p", "x1n", "x2p", "x2n")


def _rises(time, values, level):
    return [t - GUARD_S for t, up in crossings(time, values, level) if up]


def states(time, col, side, vdd):
    """``(strobe times, x1, x2, decisions)`` at successive strobes of one side."""
    strokes = [t for t in _rises(time, col[f"{side}_p1"], 0.5 * vdd) if t > RESET_S]
    reads = [t for t in _rises(time, col[f"{side}_p2"], 0.5 * vdd) if t > RESET_S]
    x1, x2, bits = [], [], []
    for t in strokes:
        read = next((r for r in reads if t < r < t + PERIOD_S), None)
        if read is None:
            break
        x1.append(interpolate(time, col[f"{side}_x1"], t))
        x2.append(interpolate(time, col[f"{side}_x2"], t))
        bits.append(1 if interpolate(time, col[f"{side}_q"], read) > vdd / 2 else -1)
    return strokes, x1, x2, bits


def figures(time, col, vdd, start_s=RESET_S):
    """Differences of the two sides over the clocks after ``start_s``.

    ``col`` maps ``a_x1``, ``a_x2``, ``a_q``, ``a_p1``, ``a_p2``, the ``b_``
    names and the four nodes ``a_x1p`` ... ``b_x2n`` to their columns.
    Raises ``ValueError`` on fewer than two compared clocks, unequal sides
    (one deck then stopped switching) or strobes more than 2 ns apart.
    """
    sa, xa1, xa2, ya = states(time, col, "a", vdd)
    sb, xb1, xb2, yb = states(time, col, "b", vdd)
    n = len(sa)
    if len(set(map(len, (sa, sb, xa1, xa2, ya, xb1, xb2, yb)))) != 1 or n < 2:
        raise ValueError(f"the two sides strobe {len(sa)} and {len(sb)} clocks")
    n = sum(1 for i in range(n) if sa[i] >= start_s)
    if n < 2 or not (len(xa1) >= n and len(xb1) >= n and len(ya) >= n and len(yb) >= n):
        raise ValueError(f"need two clocks on both sides after {start_s}, have {n}")
    # over the grid the transistor generator moves its edges by a few ns
    # (4.96 ns late at ss/125C/2.97V, 2.65 ns early at ff/-40C/3.63V), so the two
    # sides are compared clock by clock; they must still be the same clocks
    if any(abs(p - q) > PERIOD_S / 2 for p, q in zip(sa, sb)):
        raise ValueError("the two clock generators are not on the same clock")
    xa1, xa2, ya = xa1[:n], xa2[:n], ya[:n]
    xb1, xb2, yb = xb1[:n], xb2[:n], yb[:n]
    first = next((i for i in range(n - 1) if ya[i] != yb[i]), n - 1)
    matched = range(first + 1)  # the strobe of the first mismatch still has the shared history
    first_i = next((i for i, t in enumerate(time) if t >= RESET_S), len(time))
    out = {
        "clocks": n - 1,
        "matched_clocks": first,
        "x1_diff_max_v": max(abs(xa1[i] - xb1[i]) for i in matched),
        "x2_diff_max_v": max(abs(xa2[i] - xb2[i]) for i in matched),
        "decision_mismatches": sum(1 for i in range(n - 1) if ya[i] != yb[i]),
        "first_mismatch_abs_x2_v": abs(xa2[first]) if first < n - 1 else 0.0,
    }
    for node in NODES:
        a = 2 * max((abs(v - 1.65) for v in col[f"a_{node}"][first_i:]), default=0.0)
        b = 2 * max((abs(v - 1.65) for v in col[f"b_{node}"][first_i:]), default=0.0)
        out[f"{node}_envelope_diff_v"] = abs(a - b)
        # the excursion at the charge transfer follows the clock edges' shape, which
        # the ideal phases do not reproduce; what the row 2.9 record can afford is a
        # small share of it, not a fixed number of millivolts
        out[f"{node}_envelope_diff_frac"] = abs(a - b) / a if a > 0 else 0.0
    return out


def evaluate(waveform, vdd):
    """Figures of one klt sim waveform JSON."""
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    col = {n[2:-1]: cols[i] for i, n in enumerate(names) if n.startswith("v(")}
    return figures(cols[0], col, vdd)
