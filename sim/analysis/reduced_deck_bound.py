"""Which row 2.9 verdicts of the reduced deck outlast its difference from ``sd_mod``.

The swing records come from ``sd_mod_fast`` (ideal phases).  The ``equiv_*``
records give, per envelope, ``|fast - reference| / reference``.  For a relative
difference ``r`` and a fast-deck fraction ``f``, the reference's fraction lies
in ``[f / (1 + r), f / (1 - r)]``.  A metric is a ``miss`` when the whole
interval is over the limit, a ``pass`` when none of it is, and ``open``
otherwise.

Each graded fraction takes the ``r`` of its own envelope; the two nodes of an
integrator are classified separately and their verdicts combined.  ``r`` is the largest difference seen in the records of :data:`EQUIVALENCE`
(0.25 ns step, three typical-MIM anchors, zero input and the tone's half-wave
from a rising and from a falling zero crossing).  It is an observation over
those windows, not a proven bound:
applying it to 16,384-clock captures, other PVT points, other MIM sections and
other drives is an extrapolation.  So is applying it to the swing captures'
5 ns maximum step: the comparisons ran at 0.25 ns.

A record voids a capture by naming it in a "Supersedes" line (directly or
through the records that one superseded) and marking the point ``INCOMPLETE``.
A ``MISSING`` point was not observed by that record and voids nothing.

Reads the committed Markdown records; runs no simulation.  Standard library
only.

    python3 -I sim/analysis/reduced_deck_bound.py
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

LIMIT = 0.70  # swing_eval.LIMIT; repeated so that ``python3 -I`` runs this file alone
RECORDS = Path(__file__).resolve().parents[1] / "modulator" / "records"
EQUIVALENCE = ("20261226-211836-dd7f1ef-equiv_dc_fine", "20261226-213203-073278d-equiv_tone",
               "20261227-010206-ff6b869-equiv_tone_half", "20261229-034916-4baba0c-equiv_tone_half_neg")
DRIVES = ("swing_tone", "swing_peak_pos", "swing_peak_neg", "swing_dc_pos", "swing_dc_neg",
          "swing_dc_zero", "swing_dc_p08", "swing_dc_n08")
# graded metric -> (record column, envelope whose difference bounds it) pairs
METRICS = {
    "x1_vdd": (("x1_vdd_frac", "x1"),),
    "x1 node": (("x1p_range_frac", "x1p"), ("x1n_range_frac", "x1n")),
    "x2_vdd": (("x2_vdd_frac", "x2"),),
    "x2 node": (("x2p_range_frac", "x2p"), ("x2n_range_frac", "x2n")),
}
PAIRS = tuple(pair for pairs in METRICS.values() for pair in pairs)
SUPERSEDES = re.compile(r"\*\*Supersedes\*\* \[?(\d{8}-\d{6}-[0-9a-f]+-\w+)")
VERDICTS = ("miss", "open", "pass")


def rows(record: Path):
    """``{point: {column: cell}}`` of a record's "Every point" table."""
    table = record.read_text().split("## Every point", 1)[1].strip().split("\n\n", 1)[0].splitlines()
    cells = [[c.strip() for c in line.strip("|").split("|")] for line in table]
    names = [n.split(" ")[0] for n in cells[0]]
    return {row[0]: dict(zip(names, row)) for row in cells[2:]}


def number(cell):
    try:
        return float(cell)
    except (TypeError, ValueError):
        return None


def bounds(records=EQUIVALENCE, folder=RECORDS):
    """``{envelope: largest relative difference}`` over ``records``."""
    out = {envelope: 0.0 for _, envelope in PAIRS}
    for name in records:
        for point, row in rows(folder / f"{name}.md").items():
            for envelope in out:
                value = number(row.get(f"{envelope}_envelope_diff_frac"))
                if value is None:
                    raise ValueError(f"{name} {point}: no difference for {envelope}")
                out[envelope] = max(out[envelope], value)
    return out


def latest(drive, folder=RECORDS):
    """``{point: (record, row)}``: each point from its newest unvoided record holding every metric."""
    graded, superseded = {}, {}
    for record in sorted(folder.glob(f"*-{drive}.md")):  # ids start with the UTC time
        older = SUPERSEDES.findall(record.read_text())
        superseded[record.stem] = set(older).union(*(superseded.get(o, ()) for o in older))
        for point, row in rows(record).items():
            captures = graded.setdefault(point, {})
            if all(number(row.get(column)) is not None for column, _ in PAIRS):
                captures[record.stem] = row
            elif any(str(cell).startswith("INCOMPLETE") for cell in row.values()):
                for stem in superseded[record.stem]:
                    captures.pop(stem, None)
    return {point: list(captures.items())[-1] for point, captures in graded.items() if captures}


def classify(fraction, difference, limit=LIMIT):
    """Verdict of one fraction; decimal arithmetic keeps a figure on the limit there."""
    if not 0 <= difference < 1:
        raise ValueError(f"relative difference {difference} gives no interval")
    f, r, top = (Decimal(str(v)) for v in (fraction, difference, limit))
    if f > top * (1 + r):
        return "miss"
    return "pass" if f <= top * (1 - r) else "open"


def overall(verdicts):
    """A miss if any part misses, and a pass only if all pass."""
    values = set(verdicts)
    return next(v for v in VERDICTS if v in values)


def point_verdicts(row, difference):
    """``{metric: verdict}``; each node is classified with its own difference."""
    return {metric: overall(classify(row[column], difference[envelope]) for column, envelope in pairs)
            for metric, pairs in METRICS.items()}


def summary(drive, difference, folder=RECORDS):
    """``(points, {metric or "point": {verdict: count}})`` of one drive."""
    points = latest(drive, folder)
    counts = {key: dict.fromkeys(VERDICTS, 0) for key in (*METRICS, "point")}
    for _, row in points.values():
        verdicts = point_verdicts(row, difference)
        for metric, verdict in verdicts.items():
            counts[metric][verdict] += 1
        counts["point"][overall(verdicts.values())] += 1
    return len(points), counts


def reference_misses(drive, folder=RECORDS):
    """``{point: record}`` where ``sd_mod`` itself is over the limit in a ``ref_<drive>[_<clocks>]`` record.

    Those records cover part of a capture, so a fraction over the limit is a miss with no
    difference to allow for, and a fraction within it settles nothing.
    """
    out = {}
    records = [*folder.glob(f"*-ref_{drive}.md"), *folder.glob(f"*-ref_{drive}_[0-9]*.md")]
    for record in sorted(records):
        for point, row in rows(record).items():
            values = [number(row.get(column)) for column, _ in PAIRS]
            if any(v is not None and classify(v, 0) == "miss" for v in values):
                out[point] = record.stem
    return out


def open_points(drive, difference, folder=RECORDS):
    """Points whose verdict the reduced deck leaves open."""
    return [point for point, (_, row) in latest(drive, folder).items()
            if overall(point_verdicts(row, difference).values()) == "open"]


def reference_table(folder=RECORDS):
    difference = bounds(folder=folder)
    lines = ["| Drive | Open on the reduced deck | Miss on `sd_mod` | Still open |", "|---|---:|---:|---:|"]
    for drive in DRIVES:
        points = open_points(drive, difference, folder)
        if points:
            settled = sum(p in reference_misses(drive, folder) for p in points)
            lines.append(f"| `{drive}` | {len(points)} | {settled} | {len(points) - settled} |")
    return "\n".join(lines)


def table(folder=RECORDS):
    difference = bounds(folder=folder)
    heads = (f"`{m}` (±" + " / ".join(f"{100 * difference[e]:.1f}" for _, e in pairs) + " %)"
             for m, pairs in METRICS.items())
    lines = ["| Drive | Points | " + " | ".join(heads) + " | Point |", "|---|---:|" + "---:|" * (len(METRICS) + 1)]
    for drive in DRIVES:
        n, counts = summary(drive, difference, folder)
        lines.append(f"| `{drive}` | {n} | " + " | ".join(
            " / ".join(str(counts[key][v]) for v in VERDICTS) for key in (*METRICS, "point")) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(table(), reference_table(), sep="\n\n")
