"""Which row 2.9 verdicts of the reduced deck outlast its difference from ``sd_mod``.

The swing records come from ``sd_mod_fast`` (ideal phases).  The ``equiv_*``
records give, per envelope, ``|fast - reference| / reference``.  For a relative
difference ``r`` and a fast-deck fraction ``f``, the reference's fraction lies
in ``[f / (1 + r), f / (1 - r)]``.  A metric is a ``miss`` when the whole
interval is over the limit, a ``pass`` when none of it is, and ``open``
otherwise.

``r`` is the largest difference seen in the records of :data:`EQUIVALENCE`
(0.25 ns step, three typical-MIM anchors, zero input and the tone up to its
first half-wave).  It is an observation over those windows, not a proven bound:
applying it to 16,384-clock captures, other PVT points, other MIM sections and
other drives is an extrapolation.

Reads the committed Markdown records; runs no simulation.  Standard library
only.

    python3 -I sim/analysis/reduced_deck_bound.py
"""

from __future__ import annotations

from pathlib import Path

LIMIT = 0.70  # swing_eval.LIMIT; repeated so that ``python3 -I`` runs this file alone
RECORDS = Path(__file__).resolve().parents[1] / "modulator" / "records"
EQUIVALENCE = ("20261226-211836-dd7f1ef-equiv_dc_fine", "20261226-213203-073278d-equiv_tone",
               "20261227-010206-ff6b869-equiv_tone_half")
DRIVES = ("swing_tone", "swing_peak_pos", "swing_peak_neg", "swing_dc_pos", "swing_dc_neg",
          "swing_dc_zero", "swing_dc_p08", "swing_dc_n08")
# graded metric -> (record columns, envelopes whose difference bounds them)
METRICS = {
    "x1_vdd": (("x1_vdd_frac",), ("x1",)),
    "x1 node": (("x1p_range_frac", "x1n_range_frac"), ("x1p", "x1n")),
    "x2_vdd": (("x2_vdd_frac",), ("x2",)),
    "x2 node": (("x2p_range_frac", "x2n_range_frac"), ("x2p", "x2n")),
}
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
    """``{metric: largest relative envelope difference}`` over ``records``."""
    out = dict.fromkeys(METRICS, 0.0)
    for name in records:
        for point, row in rows(folder / f"{name}.md").items():
            for metric, (_, envelopes) in METRICS.items():
                for envelope in envelopes:
                    value = number(row.get(f"{envelope}_envelope_diff_frac"))
                    if value is None:
                        raise ValueError(f"{name} {point}: no difference for {envelope}")
                    out[metric] = max(out[metric], value)
    return out


def latest(drive, folder=RECORDS):
    """``{point: (record, row)}``: each point from its newest record holding every metric."""
    out = {}
    for record in sorted(folder.glob(f"*-{drive}.md")):  # ids start with the UTC time
        for point, row in rows(record).items():
            if all(number(row.get(c)) is not None for columns, _ in METRICS.values() for c in columns):
                out[point] = (record.stem, row)
    return out


def classify(fraction, difference, limit=LIMIT):
    if not 0 <= difference < 1:
        raise ValueError(f"relative difference {difference} gives no interval")
    if fraction / (1 + difference) > limit:
        return "miss"
    return "pass" if fraction / (1 - difference) <= limit else "open"


def point_verdicts(row, difference):
    """``{metric: verdict}``; a two-node metric takes its larger fraction."""
    return {metric: classify(max(float(row[c]) for c in columns), difference[metric])
            for metric, (columns, _) in METRICS.items()}


def overall(verdicts):
    """A point misses row 2.9 if any metric misses, and passes only if all pass."""
    values = set(verdicts.values())
    return next(v for v in VERDICTS if v in values)


def summary(drive, difference, folder=RECORDS):
    """``(points, {metric or "point": {verdict: count}})`` of one drive."""
    points = latest(drive, folder)
    counts = {key: dict.fromkeys(VERDICTS, 0) for key in (*METRICS, "point")}
    for _, row in points.values():
        verdicts = point_verdicts(row, difference)
        for metric, verdict in verdicts.items():
            counts[metric][verdict] += 1
        counts["point"][overall(verdicts)] += 1
    return len(points), counts


def table(folder=RECORDS):
    difference = bounds(folder=folder)
    lines = ["| Drive | Points | " + " | ".join(f"`{m}` (±{100 * difference[m]:.1f} %)" for m in METRICS)
             + " | Point |", "|---|---:|" + "---:|" * (len(METRICS) + 1)]
    for drive in DRIVES:
        n, counts = summary(drive, difference, folder)
        lines.append(f"| `{drive}` | {n} | " + " | ".join(
            " / ".join(str(counts[key][v]) for v in VERDICTS) for key in (*METRICS, "point")) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(table())
