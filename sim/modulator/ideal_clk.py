#!/usr/bin/env python3
"""``sd_mod`` with the transistor clock generator replaced by ideal phase sources.

The long modulator records (row 2.9 swing from reset, the PCM FFT) run
thousands of clocks at every PVT and MIM point, and ``sd_mod`` costs too much
CPU per clock for that under the batch fleet's job ceiling (``sim/README.md``).
The clock generator is the cost: it is a cross-coupled NOR loop with 34
hand-sized logic stages whose sharp edges keep the transient step small.

This script writes ``testbench/sd_mod_ideal_clk.spice``: the ``sd_mod`` top
level as ``sd_mod_fast``, every line unchanged except that its clock generator
instance is ``sd_clkgen_ideal``, which follows it: eight behavioral phase
sources under the ``sd_clkgen`` port list.  The other cells are not repeated;
a bench includes ``design/netlist/sd_mod.spice`` first, so both decks in one
transient (``equiv.spice``) share every cell that the swing and the spectrum
depend on: both integrators, the OTA and switched CMFB, the DAC and sampling
switches, the MIM capacitors and the comparator.

The phases are free-running from the bench clock's 20 ns delay and use the
50 % edges the ``clkgen`` record measures at ``typical/27C/3.30V``, relative
to the input clock's rising edge (ns):

======================================  ======  ======
phase                                   rise    fall
======================================  ======  ======
``phi1`` (sampling, comparator strobe)  8.19    124.95
``phi1d`` (bottom plate)                 10.53   127.42
``phi2`` (integrate)                     130.18  247.09
``phi2d`` (bottom plate)                 132.53  249.56
======================================  ======  ======

Complements are exact inverses.  The ``clk`` port is kept so the deck is a
drop-in for ``sd_mod``, and ignored: over the grid the transistor generator
moves these edges by a few nanoseconds (deadtime 1.76 to 4.13 ns), so a record
taken with this deck holds the clock timing at the nominal point.  The
``equiv`` benches (``testbench/equiv_*.spice``) run both decks from reset on
one stimulus and measure differences in integrator states, envelopes and
comparator decisions during the first 120 clocks at three typical-MIM anchors.

Usage (from the repository root; ``--check`` exits 1 when the committed deck
is not what this script writes from the committed ``sd_mod.spice``):

    python3 sim/modulator/ideal_clk.py [--check]
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "design" / "netlist" / "sd_mod.spice"
TARGET = ROOT / "sim" / "modulator" / "testbench" / "sd_mod_ideal_clk.spice"

PERIOD_S = 244.140625e-9  # spec row 2.1
CLK_DELAY_S = 20e-9  # the modulator benches' input clock delay
EDGE_S = 0.15e-9  # 10-90 % edge of the transistor output buffers (clkgen probe)
# (rise, fall) of each phase in ns after the input clock's rising edge, 50 % thresholds
EDGES_NS = {"phi1": (8.19, 124.95), "phi1d": (10.53, 127.42),
            "phi2": (130.18, 247.09), "phi2d": (132.53, 249.56)}
CLKGEN_PORTS = "clk phi1 phi1b phi1d phi1db phi2 phi2b phi2d phi2db vdd vss"
FAST = "sd_mod_fast"
IDEAL = "sd_clkgen_ideal"


def subckt_span(text: str, name: str) -> tuple:
    """``(start, end)`` character span of ``.subckt <name> ... .ends`` in ``text``.

    Lexical, with nesting depth, like ``klt sim``'s own ``netlist_overrides``.
    Raises ``ValueError`` unless exactly one definition exists.
    """
    spans, depth, start = [], 0, None
    for m in re.finditer(r"^\.(subckt|ends)\b(.*)$", text, re.M):
        if m.group(1) == "subckt":
            if depth == 0:
                if m.group(2).split()[:1] == [name]:
                    start = m.start()
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0 and start is not None:
                spans.append((start, m.end()))
                start = None
    if len(spans) != 1:
        raise ValueError(f"{len(spans)} definitions of {name}")
    return spans[0]


def subckt(text: str, name: str) -> str:
    """The ``.subckt <name> ... .ends`` block of ``text``."""
    start, end = subckt_span(text, name)
    return text[start:end]


def ideal_clkgen() -> str:
    """The ``sd_clkgen_ideal`` subcircuit on the ``sd_clkgen`` ports."""
    lines = ["* Ideal clock generator: 50 % edges of the clkgen record at typical/27C/3.30V;",
             "* free-running from the bench clock delay, clk ignored (sim/modulator/ideal_clk.py).",
             f".subckt {IDEAL} {CLKGEN_PORTS}"]
    for phase, (rise, fall) in EDGES_NS.items():
        unit = f"{phase}u".replace("phi", "p")
        lines.append(f"V{unit} {unit} 0 PULSE(0 1 {CLK_DELAY_S * 1e9 + rise:.2f}n {EDGE_S * 1e9:.2f}n "
                     f"{EDGE_S * 1e9:.2f}n {fall - rise:.2f}n {PERIOD_S * 1e9:.7f}n)")
        lines.append(f"B{phase} {phase} 0 V=v(vdd)*v({unit})")
        lines.append(f"B{phase}b {phase}b 0 V=v(vdd)*(1-v({unit}))")
    lines.append(".ends")
    return "\n".join(lines)


def fast_top(top: str) -> str:
    """The ``sd_mod`` top level renamed ``sd_mod_fast``, its clock generator ideal."""
    lines = top.splitlines()
    head = lines[0].replace(f".subckt sd_mod ", f".subckt {FAST} ", 1)
    body = [f"{ln[:-len('sd_clkgen')]}{IDEAL}" if ln.startswith("XXCK ") else ln
            for ln in lines[1:-1]]
    return "\n".join([head, *body, lines[-1]])


def fast_deck(source: str) -> str:
    """The contents of ``sd_mod_ideal_clk.spice`` for one ``sd_mod.spice`` text."""
    digest = hashlib.sha256(source.encode()).hexdigest()
    head = (f"** sim/modulator/ideal_clk.py: from design/netlist/sd_mod.spice sha256 {digest}\n"
            f"** (sd_mod top level as {FAST}, with the transistor clock generator replaced).\n"
            f"** Include design/netlist/sd_mod.spice first: the other cells come from there.\n"
            f"** Do not edit; regenerate with  python3 sim/modulator/ideal_clk.py\n\n")
    return head + fast_top(subckt(source, "sd_mod")) + "\n\n" + ideal_clkgen() + "\n"


def main(argv: list) -> int:
    text = fast_deck(SOURCE.read_text())
    if "--check" in argv:
        if not TARGET.exists() or TARGET.read_text() != text:
            print(f"{TARGET.relative_to(ROOT)} is not current; run python3 sim/modulator/ideal_clk.py")
            return 1
        print(f"{TARGET.relative_to(ROOT)} is current")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text)
    print(TARGET.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
