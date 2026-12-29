"""Row 2.9 coverage and worst corners of every swing drive over the 135 points.

For each drive, every one of the 45 PVT points at each of the three MIM
sections is accounted for as exactly one of:

- ``measured``: a complete capture, from the newest record that holds all six
  fractions and that no later record voided (``reduced_deck_bound.latest``);
  ``over`` or ``within`` the 70 % limit on those fractions;
- ``incomplete``: no such capture, though some record attempted the point;
- ``missing``: no record attempted it.

The fractions are those of ``sd_mod_fast`` as recorded.  What its difference
from ``sd_mod`` does to the verdicts is ``reduced_deck_bound``'s subject.

Reads the committed Markdown records; runs no simulation.  Standard library
only.

    python3 -I sim/analysis/swing_grade.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out

import reduced_deck_bound as bound  # noqa: E402

GRID = tuple(
    f"{mos}{mim}/{temp}C/{vdd}V"
    for mos in ("typical", "ff", "ss", "fs", "sf")
    for mim in ("", "_mimff", "_mimss")
    for temp in (-40, 27, 125)
    for vdd in ("2.97", "3.30", "3.63")
)
COLUMNS = tuple(column for column, _ in bound.PAIRS)


def attempted(drive, folder=bound.RECORDS):
    """Points that some record of ``drive`` holds as anything but ``MISSING``."""
    return {point
            for record in folder.glob(f"*-{drive}.md")
            for point, row in bound.rows(record).items()
            if not any(str(cell).startswith("MISSING") for cell in row.values())}


def account(drive, folder=bound.RECORDS):
    """``{status: points}`` over :data:`GRID`, plus ``worst``: ``{column: (fraction, point)}``."""
    captures = bound.latest(drive, folder)
    tried = attempted(drive, folder)
    unknown = (set(captures) | tried) - set(GRID)
    if unknown:
        raise ValueError(f"{drive}: points outside the grid: {sorted(unknown)}")
    out = {status: [] for status in ("over", "within", "incomplete", "missing")}
    for point in GRID:
        if point in captures:
            row = captures[point][1]
            over = any(bound.classify(row[c], 0) == "miss" for c in COLUMNS)
            out["over" if over else "within"].append(point)
        else:
            out["incomplete" if point in tried else "missing"].append(point)
    out["worst"] = {
        c: max(((float(row[c]), point) for point, (_, row) in captures.items()), default=None)
        for c in COLUMNS}
    return out


def coverage_table(folder=bound.RECORDS):
    lines = ["| Drive | Measured | Over 70 % | Within | Incomplete | Missing |", "|---|---:|---:|---:|---:|---:|"]
    for drive in bound.DRIVES:
        a = account(drive, folder)
        counts = [len(a["over"]) + len(a["within"])]
        counts += [len(a[s]) for s in ("over", "within", "incomplete", "missing")]
        lines.append(f"| `{drive}` | " + " | ".join(map(str, counts)) + " |")
    return "\n".join(lines)


def worst_table(folder=bound.RECORDS):
    lines = ["| Drive | " + " | ".join(f"`{c}`" for c in COLUMNS) + " |", "|---|" + "---|" * len(COLUMNS)]
    worst = {drive: account(drive, folder)["worst"] for drive in bound.DRIVES}
    worst_of_all = {c: max((w[c] for w in worst.values() if w[c]), default=None) for c in COLUMNS}
    for label, w in [*((f"`{d}`", w) for d, w in worst.items()), ("all drives", worst_of_all)]:
        cells = (f"{w[c][0]:.4f} `{w[c][1]}`" if w[c] else "n/a" for c in COLUMNS)
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(coverage_table(), worst_table(), sep="\n\n")
