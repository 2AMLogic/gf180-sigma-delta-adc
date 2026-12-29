"""Compare ``sd_mod`` with ``sd_mod_fast`` (ideal phases) over one ``equiv`` waveform.

Both top levels run in one transient on the same stimulus (``equiv_dc.spice``,
``equiv_tone.spice``, ``equiv_tone_neg.spice``); the ``a_`` nodes are the
reference with the transistor clock generator and the ``b_`` nodes the deck
under test.  States are read
where ``phi1`` leaves the rail going up, at each modulator's own strobe, as
``dac_sign_eval`` does; decisions are read where ``phi2`` leaves the rail,
after the comparator has decided.

The state comparison uses the common prefix of resolved, matching decisions,
including the strobe where the first disagreement or unresolved read occurs.
The first mismatch between two resolved reads is reported with the reference
``x2`` at that strobe. Spec row 3.6 assigns no decision inside the comparator
trip region. Each deck's resolved decisions must agree with its own sampled
``x2`` outside that region, including after the split. Reads between 0.1 and
0.9 VDD are unresolved and counted separately for each deck.

The reference's decision errors are sorted by their immediate predecessor
when it is resolved. The reduction reports the largest ``|x2|`` misdecided
and the smallest ``|x2|`` of an observed correct reversal, if any. The reference
strobe is timed against the ideal phases at every clock of the window. The
four node envelopes about VCM and the two differential envelopes cover every
sample in the window, as in row 2.9.

The reference's errors are also counted against ``x2`` sampled at several
instants about the strobe's half-supply crossing
(:data:`STROBE_OFFSETS_S`), so a capture shows whether a decision that is
wrong at the crossing is right at a later or earlier instant: the comparator
decides over the first nanoseconds of its strobe, not at one instant, and the
latch's kickback moves ``x2`` while it regenerates. ``ref_x2_move_max_v`` is
the largest excursion of ``x2`` from its value at the crossing inside that
window, and ``*_x2_cm_min_v`` and ``*_x2_cm_max_v`` bound the comparator's
input common mode at the crossing of each deck. ``*_tail_before_min_v`` and
``*_tail_before_max_v`` bound the voltage of each deck's comparator tail node
4 ns before its strobe, before the clock edge discharges it.

Standard library only.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right

from comparator_eval import resolved_bit
from deadtime import crossings, interpolate
from swing_eval import INTEGRATORS, NODES, VCM_V

RESET_S = 9785.625e-9  # the modulator benches release the integrator reset here
GUARD_S = 1e-9
PERIOD_S = 244.140625e-9
TRIP_V = 5e-3  # inside +/- 5 mV either comparator decision is admissible
BENCH_CLOCKS = 120  # the equiv_dc, equiv_tone and equiv_dc_fine requests capture this many clocks after reset
# The row 2.9 tone is 1 kHz: its first half-wave, from the reset release through the 1.6 V
# peak to the next zero crossing, is 2048 clocks (equiv_tone_half). The tone from a falling
# zero crossing (``equiv_tone_neg.spice``) puts its negative half-wave first over the same
# 2048 clocks (equiv_tone_half_neg).
HALF_WAVE_CLOCKS = 2048
# every second solver sample leaves the fleet: the half-wave capture holds 2 million of them
WAVEFORM_DECIMATE = 2
ENVELOPES = NODES + INTEGRATORS
# ``x2`` is read this long after the strobe's half-supply crossing: before it,
# at it, and over the regeneration time of the latch at the slow anchors
STROBE_OFFSETS_S = (-4e-9, -2e-9, -1e-9, 0.0, 1e-9, 2e-9, 4e-9, 8e-9)
# each deck's comparator tail node: the charge it keeps between strobes is the
# comparator's memory of its previous input (``comparator_trip``)
TAIL = {"a": "xref.xxcmp.tail", "b": "xfast.xxcmp.tail"}
# the vectors the half-wave request exports: everything the comparison reads.  The
# comparators' input-pair drains, saved for the trip-region probes, are not exported.
WAVEFORM_VECTORS = [f"v({side}_{name})" for side in ("a", "b")
                    for name in ("p1", "p2", "q", "x1", "x2", "x1p", "x1n", "x2p", "x2n")] + [
    f"v({node})" for node in TAIL.values()]


def _rises(time, values, level):
    return [t - GUARD_S for t, up in crossings(time, values, level) if up]


def states(time, col, side, vdd):
    """Successive ``(strobe times, x1, x2, decisions)`` with decisions -1, 1 or None."""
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
        bit = resolved_bit(interpolate(time, col[f"{side}_q"], reads[j]), vdd)
        bits.append(None if bit is None else 2 * bit - 1)
    return strobes, x1, x2, bits


def offset_label(offset_s):
    """``m4ns`` at -4 ns, ``0ns`` at zero and ``p1ns`` at +1 ns."""
    return f"{'m' if offset_s < 0 else 'p' if offset_s > 0 else ''}{round(abs(offset_s) * 1e9):g}ns"


def _at_strobe(time, col, side, crossings, offset_s):
    """``(x2, common mode)`` of ``side`` at ``crossings + offset_s``, interpolated."""
    x2 = [interpolate(time, col[f"{side}_x2"], t + offset_s) for t in crossings]
    cm = [(interpolate(time, col[f"{side}_x2p"], t + offset_s) + interpolate(time, col[f"{side}_x2n"], t + offset_s)) / 2
          for t in crossings]
    return x2, cm


def _motion(time, values, crossings, first, last):
    """The largest excursion of ``values`` from its value at each entry of
    ``crossings``, over ``[crossing + first, crossing + last]``."""
    out = 0.0
    for t in crossings:
        at = interpolate(time, values, t)
        lo, hi = bisect_left(time, t + first), bisect_right(time, t + last)
        span = [interpolate(time, values, t + first), interpolate(time, values, t + last), *values[lo:hi]]
        out = max(out, max(abs(v - at) for v in span))
    return out


def _envelopes(col, side, start):
    """Symmetric swings (Vpp) over every retained sample, including between strobes."""
    nodes = {n: col[f"{side}_{n}"][start:] for n in NODES}
    envelopes = {n: 2 * max(abs(v - VCM_V) for v in node) for n, node in nodes.items()}
    for k in INTEGRATORS:
        envelopes[k] = 2 * max(abs(p - n) for p, n in zip(nodes[k + "p"], nodes[k + "n"]))
    return envelopes


def figures(time, col, vdd, start_s=RESET_S):
    """Compare complete clock pairs with both strobes at or after ``start_s``.

    State errors include the first strobe whose reads disagree or are
    unresolved. Bench records start at reset.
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
    clocks = range(start, end)
    paired = [i for i in clocks if ya[i] is not None and yb[i] is not None]
    mismatches = [i for i in paired if ya[i] != yb[i]]
    first_unshared = next((i for i in clocks if ya[i] is None or ya[i] != yb[i]), end)
    # The decision affects the next state, so include the strobe that ends the prefix.
    shared = range(start, min(first_unshared + 1, end))
    errors = [i for i in clocks if ya[i] is not None and ya[i] * xa2[i] < -TRIP_V]
    out = {
        "clocks": len(clocks),
        "matched_clocks": first_unshared - start,
        "x1_diff_max_v": max(abs(xa1[i] - xb1[i]) for i in shared),
        "x2_diff_max_v": max(abs(xa2[i] - xb2[i]) for i in shared),
        "decision_mismatches": len(mismatches),
        "ref_unresolved": sum(ya[i] is None for i in clocks),
        "fast_unresolved": sum(yb[i] is None for i in clocks),
        "ref_decision_errors": len(errors),
        "fast_decision_errors": sum(yb[i] is not None and yb[i] * xb2[i] < -TRIP_V for i in clocks),
        "first_mismatch_abs_x2_v": abs(xa2[mismatches[0]]) if mismatches else 0.0,
    }
    has_prior = [i for i in range(max(start, 1), end) if ya[i] is not None and ya[i - 1] is not None]
    classified = [i for i in errors if i > 0 and ya[i - 1] is not None]
    correct = [i for i in has_prior if ya[i] != ya[i - 1] and ya[i] * xa2[i] >= TRIP_V]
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
    # sa and sb hold each crossing less GUARD_S (states)
    ca, cb = [sa[i] + GUARD_S for i in clocks], [sb[i] + GUARD_S for i in clocks]
    for offset_s in STROBE_OFFSETS_S:
        xa2_at, _ = _at_strobe(time, col, "a", ca, offset_s)
        out[f"ref_errors_at_{offset_label(offset_s)}"] = sum(
            1 for j, i in enumerate(clocks) if ya[i] is not None and ya[i] * xa2_at[j] < -TRIP_V)
    first, last = STROBE_OFFSETS_S[0], STROBE_OFFSETS_S[-1]
    out["ref_x2_move_max_v"] = _motion(time, col["a_x2"], ca, first, last)
    out["fast_x2_move_max_v"] = _motion(time, col["b_x2"], cb, first, last)
    for side, name, crossings_ in (("a", "ref", ca), ("b", "fast", cb)):
        _, cm = _at_strobe(time, col, side, crossings_, 0.0)
        out[f"{name}_x2_cm_min_v"], out[f"{name}_x2_cm_max_v"] = min(cm), max(cm)
        tail = [interpolate(time, col[TAIL[side]], t + first) for t in crossings_]
        out[f"{name}_tail_before_min_v"], out[f"{name}_tail_before_max_v"] = min(tail), max(tail)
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


def evaluate(waveform, vdd, clocks=BENCH_CLOCKS):
    """Figures of one klt sim waveform covering the full equivalence bench interval.

    ``clocks`` is the window the bench captures after reset; the waveform may
    hold every solver sample or every k-th one (``options.waveform_decimate``).
    """
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    time = cols[0]
    if time[0] > RESET_S or time[-1] + 1e-15 < RESET_S + clocks * PERIOD_S:
        raise ValueError(f"waveform does not cover the full {clocks}-clock interval from reset")
    col = {n[2:-1]: cols[i] for i, n in enumerate(names) if n.startswith("v(")}
    return figures(time, col, vdd)
