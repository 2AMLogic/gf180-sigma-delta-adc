#!/usr/bin/env python3
"""Write the comparator trip-region bench: ``testbench/comparator_trip.spice`` and its request.

``comparator.spice`` ramps its input over +-2 mV and reads the first crossing
of each direction.  At three points a crossing lies outside that ramp, and the
``comparator`` record has no offset or hysteresis for them.  A probe at one of
them (``ff/125C/3.30V``) shows why a ramp cannot find it: the decision at a
given level depends on the level of the cycles before it, through the charge
the StrongARM's tail node keeps, and the comparator changed its decision at
-0.5 mV after two +0.3 V cycles but kept it after a cycle at -0.5 mV.

The transient's largest step is ``MAX_STEP_S``, 0.1 ns.  At the 0.5 ns of the
first requests the solver under-resolves the regeneration at the cold and
fast corners and the decision then depends on the step: at ``fs/27C/2.97V``
DUT ``b`` reads 1 at -9.5 mV with a 0.5 ns step and 0 at 0.25 ns and below
(``sim/README.md``).

This bench measures that dependence directly.  Every trial is four strobe
cycles: two overdrive cycles at -0.3 V (``up`` trials) or +0.3 V (``dn``
trials) that set the prior decision and the tail node, then two cycles at the
test level.  ``q`` is read 110 ns into the second overdrive cycle (the prior),
the first test cycle (the decision from that prior) and the second (the
decision from a same-input prior).  ``up`` trials step the level from -10 mV
to +10 mV and ``dn`` trials from +10 mV to -10 mV, in 0.5 mV steps, so a trip
point is bracketed by the last level that kept the prior decision and the
first that changed it; one outside +-10 mV is reported as such
(``sim/analysis/comparator_eval.py``).

Two comparators (``design/netlist/sd_comparator.spice``) share the input.
DUT ``a`` takes the ideal strobe of ``comparator.spice`` (0.5 ns edges, 10 ns
delay).  DUT ``b`` takes ``phi1`` of the transistor clock generator
(``design/netlist/sd_clkgen.spice``), fed the modulator benches' 0.2 ns clock
and loaded with 200 fF per output as the ``clkgen`` bench loads it: the strobe
the modulator uses, whose delay, rise time and high time the request measures
at one strobe.  The input is an ideal source at VCM, so the kickback of a
regenerating latch onto the integrator is not in this bench.

Usage (from the repository root; ``--check`` exits 1 when the committed deck
and request are not what this script writes):

    python3 sim/comparator/trip_bench.py [--check]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim" / "analysis"))
import comparator_eval  # noqa: E402

BENCH = ROOT / "sim" / "comparator" / "testbench"
DECK = BENCH / "comparator_trip.spice"
REQUEST = BENCH / "comparator_trip.request.json"

PERIOD_S = 244.140625e-9  # spec row 2.1
IDEAL_DELAY_S = 10e-9  # comparator.spice's strobe delay
IDEAL_EDGE_S = 0.5e-9  # comparator.spice's strobe edge
CLK_DELAY_S = 20e-9  # the modulator benches' input clock delay
CLK_EDGE_S = 0.2e-9  # the modulator benches' input clock edge
CLK_HIGH_S = 121.8703125e-9  # the modulator benches' input clock high time
MAX_STEP_S = 0.05e-9  # the transient's largest step; see the module docstring
MOVE_S = 0.5e-9  # dv moves this long into each cycle ...
MOVE_EDGE_S = 0.5e-9  # ... over this long
READ_S = 110e-9  # q is read this long into a cycle: both DUTs have decided
OVERDRIVE_V = 0.3
STROBE_CYCLE = 300  # the cycle whose clock edges the request measures
VCM_V = 1.65
PHASES = ("phi1", "phi1b", "phi1d", "phi1db", "phi2", "phi2b", "phi2d", "phi2db")
NGSPICE_INIT = ["set num_threads=1", "set measureprec=12", "set numdgt=12"]

CYCLES = len(comparator_eval.DIRECTIONS) * len(comparator_eval.LEVELS_V) * comparator_eval.TRIAL_CYCLES
END_S = CYCLES * PERIOD_S


def ns(seconds):
    """A time in ns with the precision the period needs (six decimals)."""
    return f"{seconds * 1e9:.6f}n"


def cycle_levels():
    """The dv of every cycle in V: each trial's overdrive, overdrive, level, level."""
    out = []
    for direction, _ in comparator_eval.DIRECTIONS:
        overdrive = OVERDRIVE_V if comparator_eval.prior_decision(direction) else -OVERDRIVE_V
        for level in comparator_eval.trial_levels(direction):
            out += [overdrive, overdrive, level, level]
    return out


def dv_source(levels):
    """``Vdv``: dv holds each cycle's level and moves to the next one ``MOVE_S`` in."""
    points = [(0.0, levels[0])]
    for k in range(1, len(levels)):
        points += [(k * PERIOD_S + MOVE_S, levels[k - 1]), (k * PERIOD_S + MOVE_S + MOVE_EDGE_S, levels[k])]
    tokens = [f"{ns(t)} {v:.6f}" for t, v in points]
    lines, line = [], "+"
    for token in tokens:  # continuation lines break between points, at most 96 characters
        if len(line) + len(token) > 96:
            lines.append(line)
            line = "+"
        line += f" {token}"
    return ["Vdv dv 0 PWL(", *lines, line, "+ )"]


def read_time(cycle):
    return cycle * PERIOD_S + READ_S


def measurements():
    """Every trial's three decisions on each DUT, then the strobe timings."""
    out = []
    for dut in comparator_eval.DUTS:
        for direction, _ in comparator_eval.DIRECTIONS:
            for index, level in enumerate(comparator_eval.trial_levels(direction)):
                start = comparator_eval.trial_start(direction, index)
                for read in range(3):  # second overdrive cycle, first test cycle, second
                    out.append({
                        "name": comparator_eval.measurement_name(dut, direction, comparator_eval.READS[read], level),
                        "spice": f".meas tran {comparator_eval.measurement_name(dut, direction, comparator_eval.READS[read], level)}"
                                 f" FIND v(q{dut}n) AT={ns(read_time(start + 1 + read))}",
                        "unit": "ratio"})
    td = ns(STROBE_CYCLE * PERIOD_S)
    a = f"TRIG v(clka) VAL=0.1 RISE=1 TD={td} TARG v(clka) VAL=0.9 RISE=1 TD={td}"
    b = f"TRIG v(clkb) VAL=0.5 RISE=1 TD={td} TARG v(p1n) VAL=0.5 RISE=1 TD={td}"
    rise = f"TRIG v(p1n) VAL=0.1 RISE=1 TD={td} TARG v(p1n) VAL=0.9 RISE=1 TD={td}"
    high = f"TRIG v(p1n) VAL=0.5 RISE=1 TD={td} TARG v(p1n) VAL=0.5 FALL=1 TD={td}"
    for name, spice in zip(comparator_eval.STROBE, (a, b, rise, high)):
        out.append({"name": name, "spice": f".meas tran {name} {spice}", "unit": "s"})
    return out


def deck():
    """The contents of ``comparator_trip.spice``."""
    loads = "\n".join(f"C{p} {p} 0 200f" for p in PHASES)
    return "\n".join([
        "* Comparator trip-region bench. Written by sim/comparator/trip_bench.py; do not edit.",
        "* Two StrongARM + SR latch comparators (design/netlist/sd_comparator.spice) share one input:",
        "* inn = VCM = 1.65 V, inp = VCM + dv; each q and qb drives 20 fF.  No mismatch: systematic effects only.",
        "* DUT a takes the ideal strobe of comparator.spice (0.5 ns edges, 10 ns delay).  DUT b takes phi1 of the",
        "* transistor clock generator (design/netlist/sd_clkgen.spice), fed the modulator benches' 0.2 ns clock and",
        "* loaded with 200 fF per output as the clkgen bench loads it: the strobe the modulator uses.  The input is",
        "* an ideal source, so the kickback of a regenerating latch onto the integrator is not in this bench.",
        "* Each trial is four cycles: two overdrive cycles set the prior decision and the tail node (-0.3 V for up",
        "* trials, +0.3 V for dn trials), then two at the test level.  q is read 110 ns into the second overdrive",
        "* cycle (the prior), the first test cycle (the decision from that prior) and the second (the decision from",
        "* a same-input prior).  dv moves 0.5 ns into each cycle and takes 0.5 ns.  Up trials step the level from",
        "* -10 mV to +10 mV, dn trials from +10 mV to -10 mV, in 0.5 mV steps.",
        '.include "$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice"',
        '.include "../../../design/netlist/sd_comparator.spice"',
        '.include "../../../design/netlist/sd_clkgen.spice"',
        "Vdd vdd 0 3.3",
        f"Vclka clka 0 PULSE(0 1 {ns(IDEAL_DELAY_S)} {ns(IDEAL_EDGE_S)} {ns(IDEAL_EDGE_S)} "
        f"{ns(PERIOD_S / 2 - 0.5e-9)} {ns(PERIOD_S)})",
        f"Vclkb clkb 0 PULSE(0 1 {ns(CLK_DELAY_S)} {ns(CLK_EDGE_S)} {ns(CLK_EDGE_S)} {ns(CLK_HIGH_S)} {ns(PERIOD_S)})",
        "Bclka clk_a 0 V=v(vdd)*v(clka)",
        "Bclkb clk_b 0 V=v(vdd)*v(clkb)",
        "Bp1n p1n 0 V=v(phi1)/v(vdd)",
        *dv_source(cycle_levels()),
        f"Vcm inn 0 {VCM_V}",
        "Binp inp 0 V=v(inn)+v(dv)",
        "Xduta inp inn clk_a qa qba vdd 0 sd_comparator",
        "Xdutb inp inn phi1 qb qbb vdd 0 sd_comparator",
        "Cqa qa 0 20f",
        "Cqba qba 0 20f",
        "Cqb qb 0 20f",
        "Cqbb qbb 0 20f",
        "Bqan qan 0 V=v(qa)/v(vdd)",
        "Bqbn qbn 0 V=v(qb)/v(vdd)",
        "Xck clk_b phi1 phi1b phi1d phi1db phi2 phi2b phi2d phi2db vdd 0 sd_clkgen",
        loads,
        ".save v(clka) v(clkb) v(p1n) v(dv) v(qan) v(qbn)",
        ".end",
    ]) + "\n"


def request():
    """The ``klt sim`` request: the 45 PVT points, every trial's reads, the strobe timings."""
    return {
        "backend": "batch",
        "engine": "ngspice",
        "models": {"pdk": "gf180mcuD", "lib": "libs.tech/ngspice/sm141064.ngspice"},
        "corners": {"process": ["typical", "ff", "ss", "fs", "sf"],
                    "supply_v": {"vdd": [2.97, 3.3, 3.63]}, "temperature_c": [-40, 27, 125]},
        "options": {"ngspice_init": NGSPICE_INIT, "timeout_s": 3000, "waveforms": False,
                    "keep_artifacts": True, "save_mode": "netlist", "max_workers": 5},
        "netlist": DECK.name,
        "analysis": {"kind": "tran", "args": f"0.5n {ns(END_S)} 0 {ns(MAX_STEP_S)}"},
        "measurements": measurements(),
        "batch": {"image_profile": "sim", "job_timeout_s": 3600,
                  "max_units_per_job": 5, "max_concurrent_jobs": 2, "capacity_wait_s": 600},
    }


def files():
    """``(deck text, request text)`` this script writes."""
    return deck(), json.dumps(request(), indent=2) + "\n"


def main(argv: list) -> int:
    texts = files()
    targets = (DECK, REQUEST)
    if "--check" in argv:
        stale = [p for p, text in zip(targets, texts) if not p.exists() or p.read_text() != text]
        for p in stale:
            print(f"{p.relative_to(ROOT)} is not current; run python3 sim/comparator/trip_bench.py")
        return 1 if stale else 0
    for p, text in zip(targets, texts):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        print(p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
