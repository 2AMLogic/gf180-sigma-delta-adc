"""Named columns of one klt sim waveform JSON.

``klt sim`` writes a waveform as ``{"variables": [{"name": ...}, ...], "points":
[[...], ...]}``: the first variable is time and every other one is a node
voltage named ``v(<node>)``.  A reduction names the nodes it reads and gets
their columns keyed by node, so the format is transposed here and not in
every evaluator.

Standard library only.
"""

from __future__ import annotations


def columns(waveform, nodes):
    """``(time, {node: column})`` of ``waveform`` for the named ``nodes``.

    ``time`` is the first column.  Each node is the column of the first
    variable named ``v(<node>)``, looked up in ``nodes`` order; every other
    column is ignored.  Raises ``ValueError`` for a node that is not recorded.
    """
    names = [v["name"] for v in waveform["variables"]]
    cols = list(zip(*waveform["points"]))
    return cols[0], {n: cols[names.index(f"v({n})")] for n in nodes}
