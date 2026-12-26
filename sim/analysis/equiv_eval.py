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
two loops may run different limit cycles. Each decision must still agree with
its own deck's sampled x2 outside the trip region, including after the split.
The reference's decision errors are also sorted by the decision before each
one (a repeat of the previous decision, or a change against the input), with
the largest ``|x2|`` misdecided and the smallest ``|x2|`` at which the loop
does reverse correctly (``None`` if it never does); its clock generator's
strobe is timed against the ideal phases at every clock of the window.  The four node envelopes about VCM and the two
differential envelopes are compared over every sample in the window, as in
row 2.9.

Standard library only.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right

from deadtime import crossings, interpolate
from swing_eval import INTEGRATORS, NODES, VCM_V

RESET_S = 9785.625e-9  # the modulator benches release the integrator reset here
GUARD_S = 1e-9
PERIOD_S = 244.140625e-9
TRIP_V = 5e-3  # inside +/- 5 mV either comparator decision is admissible
BENCH_CLOCKS = 120  # all three equiv requests capture this many clocks after reset
ENVELOPES = NODES + INTEGRATORS


def _rises(time, values, level):
    return [t - GUARD_S for t, up in crossings(time, values, level) if up]


def states(time, col, side, vdd):
    """``(strobe times, x1, x2, decisions)`` at successive strobes of one side."""
    rises = [t for t in _rises(time, col[f"{side}_p1"], 0.5 * vdd) if t > RESET_S]
    reads = [t for t in _rises(time, col[f"{side}_p2"], 0.5 * vdd) if t > RESET_S]
    strobes, x1, x2, bits = [], [], [], []
    for i, t in enumerate(rises):
        j = bisect_right(reads, t)
        end = min(t + PERIOD_S, rises[i + 1]) if i + 1 < len(rises) else t + PERIOD_S
        if j == len(reads) and i == len(rises) - 1:
            break  # the capture ended before this strobe's decision was readable
        if bisect_left(reads, end) - j != 1:
            raise ValueError(f"{side}: expected one phase-2 read for the strobe at {t} s")
        strobes.append(t)
        x1.append(interpolate(time, col[f"{side}_x1"], t))
        x2.append(interpolate(time, col[f"{side}_x2"], t))
        bits.append(1 if interpolate(time, col[f"{side}_q"], reads[j]) > vdd / 2 else -1)
    return strobes, x1, x2, bits


def _envelopes(col, side, start):
    """Symmetric swings (Vpp) over every retained sample, including between strobes."""
    nodes = {n: col[f"{side}_{n}"][start:] for n in NODES}
    envelopes = {n: 2 * max(abs(v - VCM_V) for v in node) for n, node in nodes.items()}
    for k in INTEGRATORS:
        envelopes[k] = 2 * max(abs(p - n) for p, n in zip(nodes[k + "p"], nodes[k + "n"]))
    return envelopes


def figures(time, col, vdd, start_s=RESET_S):
    """Compare complete clock pairs with both strobes at or after ``start_s``.

    State errors cover the window's common decision prefix and the next
    strobe (if the decisions split there). Bench records start at reset.
    """
    sa, xa1, xa2, ya = states(time, col, "a", vdd)
    sb, xb1, xb2, yb = states(time, col, "b", vdd)
    if len(sa) != len(sb):
        raise ValueError(f"the two sides completed {len(sa)} and {len(sb)} decisions")
    # The transistor generator moves up to 4.96 ns at the three anchors.
    if any(abs(p - q) >= PERIOD_S / 2 for p, q in zip(sa, sb)):
        raise ValueError("the two clock generators are not on the same clock")
    start_s = max(start_s, RESET_S)
    start = max(bisect_left(sa, start_s), bisect_left(sb, start_s))
    end = len(sa)
    if start == end:
        raise ValueError(f"no complete clock pairs after {start_s} s")
    mismatches = [i for i in range(start, end) if ya[i] != yb[i]]
    first = mismatches[0] if mismatches else end
    # The decision changes the *next* state. Include the first differing strobe.
    shared = range(start, min(first + 1, end))
    out = {
        "clocks": end - start,
        "matched_clocks": first - start,
        "x1_diff_max_v": max(abs(xa1[i] - xb1[i]) for i in shared),
        "x2_diff_max_v": max(abs(xa2[i] - xb2[i]) for i in shared),
        "decision_mismatches": len(mismatches),
        "ref_decision_errors": sum(ya[i] * xa2[i] < -TRIP_V for i in range(start, end)),
        "fast_decision_errors": sum(yb[i] * xb2[i] < -TRIP_V for i in range(start, end)),
        "first_mismatch_abs_x2_v": abs(xa2[first]) if mismatches else 0.0,
    }
    # The reference loop's decision error by the decision before it.  A
    # comparator that keeps its previous decision against its input repeats;
    # one that changes against it reverses.  The smallest |x2| at which the
    # loop does change its mind bounds from below what a reversal needs; with
    # no correct reversal in the window that bound is the largest |x2| seen.
    # Clock 0 has no decision before it: its error is counted as unclassified.
    errors = [i for i in range(start, end) if ya[i] * xa2[i] < -TRIP_V]
    classified = [i for i in errors if i > 0]
    correct = [i for i in range(max(start, 1), end) if ya[i] != ya[i - 1] and ya[i] * xa2[i] >= TRIP_V]
    out.update({
        "ref_error_max_abs_x2_v": max((abs(xa2[i]) for i in errors), default=0.0),
        "ref_error_repeats": sum(1 for i in classified if ya[i] == ya[i - 1]),
        "ref_error_reversals": sum(1 for i in classified if ya[i] != ya[i - 1]),
        "ref_error_unclassified": len(errors) - len(classified),
        "ref_reversal_min_abs_x2_v": min((abs(xa2[i]) for i in correct), default=None),
        # the clock generator's strobe against the ideal phases': positive is later
        "strobe_lag_min_s": min(sa[i] - sb[i] for i in range(start, end)),
        "strobe_lag_max_s": max(sa[i] - sb[i] for i in range(start, end)),
    })
    sample = bisect_left(time, start_s)
    reference = _envelopes(col, "a", sample)
    candidate = _envelopes(col, "b", sample)
    for name, ref in reference.items():
        diff = abs(ref - candidate[name])
        out[f"{name}_envelope_diff_v"] = diff
        if ref == 0:
            # Equal stationary traces agree. Any excursion exceeds 5 % of zero.
            out[f"{name}_envelope_diff_frac"] = 0.0 if diff == 0 else float("inf")
        else:
            out[f"{name}_envelope_diff_frac"] = diff / ref
    return out


def evaluate(waveform, vdd):
    """Figures of one klt sim waveform covering the full equivalence bench interval."""
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    time = cols[0]
    if time[0] > RESET_S or time[-1] + 1e-15 < RESET_S + BENCH_CLOCKS * PERIOD_S:
        raise ValueError("waveform does not cover the full 120-clock interval from reset")
    col = {n[2:-1]: cols[i] for i, n in enumerate(names) if n.startswith("v(")}
    return figures(time, col, vdd)
