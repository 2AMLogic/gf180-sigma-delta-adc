#!/usr/bin/env python3
"""Write the PCM capture decks: ``testbench/pcm_capture_<anchor>.spice`` and their request.

The DR-0001 section 4 FFT record needs one comparator decision per clock over
67,584 clocks (512 retained words and the 16 discarded ones through the DR-0003
chain; ``test_pcm_capture.py`` holds this module to ``pcm_eval``), at ``tt/27C/3.30V``, ``ss/125C/2.97V`` and ``ff/-40C/3.63V`` on
``mimcap_typical``.  That is 4.1 ms per anchor of a waveform nobody needs: the
reduction (``sim/analysis/pcm_eval.py``) reads a single settled bit per clock.
Each deck here is ``sd_mod_fast`` (``sd_mod`` with ideal phases,
``sim/modulator/ideal_clk.py``) under the DR-0001 drive, a 1 kHz differential
sine at -3 dBFS (0 dBFS is the 2.0 V reference span, so 1.4159 V peak) that
starts at a rising zero crossing when the reset is released, with a control
block that resamples ``v(q)`` and ``v(x2)`` on the ``.tran`` step
(``linearize``) and writes ``bits.txt`` (``wrdata``): ``CAPTURE_STEPS`` rows
per clock.  Row ``s * CAPTURE_STEPS`` is taken at ``s`` clock periods and
reads the decision of strobe ``s - 1``, which the latch holds from its
regeneration until the next strobe; row ``(s - 1) * CAPTURE_STEPS + 1`` reads
the comparator's input ``x2`` at ``STROBE_READ_S``, inside the hold that
precedes that strobe, so the reduction can count the decisions the deck makes
against its own input over the whole record (``analysis/pcm_eval.py``).  The
request is a deck list, so each deck runs verbatim with ``ngspice -b`` and
brings ``bits.txt`` home; the corner engine cannot run it, because its own
control block runs the transient after this one.  The control block ends in
``quit``: under ``ngspice -b`` a deck whose control block says ``run`` and
that also carries a ``.tran`` card simulates the transient twice, the second
time for nothing (measured: 30.4 s against 15.9 s for 64 clocks).  Only
``q``, both differential integrator outputs and the supply current are saved,
the vectors the ``.meas`` cards and the capture read: the record holds about
82 million solver samples, and the four node voltages beside them would need
another 5 GB of the worker.

The transient's largest step is ``MAX_STEP_S``, the 5 ns of the ``swing_tone``
deck.  A coarser step changes decisions (4 of 422 in a local probe), so the
step is part of the record.  The ``.tran`` printing step only sets the
``linearize`` grid: ``PERIOD_S / CAPTURE_STEPS`` is exact in the deck's seven
decimals, so every clock edge and the record's end fall on the grid, and the
solver's own steps are bounded by ``MAX_STEP_S`` either way.

Run time: the double transient cost 0.17 to 0.25 s of CPU per clock on the
shared host, which put 16.51 ms at 3.1 to 4.7 h per anchor, over the fleet's
longest whole-job ceiling (7200 s).  Run once, the 422-clock probe (116 s for
462 clocks at the nominal anchor) halves to about 58 s, and the 64-clock
decks take 17.7 to 18.1 s where the double ones took 30.4 to 32.1 s: 0.12
to 0.14 s per clock here.  The fleet's workers ran the 120-clock ``equiv``
units 1.6 times faster than this host, so the record is about 5,100 to
5,900 s (1.4 to 1.6 h) per anchor there, inside the ceiling by 16 to 29 %.
That is an estimate from two short probes of two decks, not a timed run of
the record; each deck's ``timeout_s`` states the bound it is held to.

Usage (from the repository root; ``--check`` exits 1 when the committed decks
and request are not what this script writes):

    python3 sim/modulator/pcm_capture.py [--check]

Standard library only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ideal_clk import CLK_DELAY_S, EDGES_NS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

BENCH = ROOT / "sim" / "modulator" / "testbench"
REQUEST = BENCH / "pcm_capture.request.json"
# a deck-list request stages each include at its declared relative path and refuses a
# ``..``-climbing one, so the modulator netlist is reached through this link beside the decks
SD_MOD_LINK = BENCH / "sd_mod.spice"
SD_MOD = ROOT / "design" / "netlist" / "sd_mod.spice"

PERIOD_S = 244.140625e-9  # spec row 2.1
RESET_S = 9785.625e-9  # the modulator benches release the reset here
RESET_CLOCKS = 40
FIRST_SAMPLE = RESET_CLOCKS + 1  # sample s reads strobe s - 1
MAX_STEP_S = 5e-9
# The capture also reads the comparator's input.  `linearize` resamples on the .tran step, so
# CAPTURE_STEPS rows leave per clock and row (s - 1) * CAPTURE_STEPS + 1 reads x2 at STROBE_READ_S
# into strobe s - 1's clock: after phi2 has stopped integrating (HOLD_S), before phi1 strobes
# (STROBE_S).  x2 is held there: it moves by at most 2 µV to the strobe at the nominal point (a
# 128-clock local probe, sim/README.md), against a 5 mV trip region.  PERIOD_S / CAPTURE_STEPS is
# exact in the deck's seven decimals; 9 would read 4 ns into the hold instead, but rounds.
CAPTURE_STEPS = 10
STROBE_S = CLK_DELAY_S + EDGES_NS["phi1"][0] * 1e-9  # phi1 rises: the comparator strobes, 28.19 ns in
HOLD_S = CLK_DELAY_S + EDGES_NS["phi2"][1] * 1e-9 - PERIOD_S  # phi2 falls: x2 is held from 22.95 ns in
STROBE_READ_S = PERIOD_S / CAPTURE_STEPS
RECORD_WORDS = 512
FRAME = 128  # DR-0003: CIC4 R = 32, FIR D = 4
SETTLE_WORDS = 16  # words discarded while the filter history fills (pcm_eval.SETTLE_WORDS)
CLOCKS = FRAME * (RECORD_WORDS + SETTLE_WORDS)
PEAK_V = 2.0 * 10 ** (-3 / 20) / 2  # -3 dBFS per side about VCM (DR-0001: 0 dBFS = 2.0 V)
JOB_TIMEOUT_S = 7200
UNIT_TIMEOUT_S = 7100

# (id, MOS section, temperature C, VDD, deck name): the three anchors of issue #3
ANCHORS = (
    ("tt_27C_3v30", "typical", 27, 3.3, "pcm_capture_tt27_3v30.spice"),
    ("ss_125C_2v97", "ss", 125, 2.97, "pcm_capture_ss125_2v97.spice"),
    ("ff_-40C_3v63", "ff", -40, 3.63, "pcm_capture_ffm40_3v63.spice"),
)
MIM_SECTION = "mimcap_typical"
MODELS = "$PDK_ROOT/gf180mcuD/libs.tech/ngspice"


def ns(seconds: float) -> str:
    return f"{seconds * 1e9:.7f}n"


def stop_s(clocks: int) -> float:
    """End of a transient whose capture holds ``clocks`` post-reset decisions."""
    return (FIRST_SAMPLE + clocks - 1) * PERIOD_S


def deck(section: str, temperature_c: int, vdd: float, clocks: int) -> str:
    t_stop = stop_s(clocks)
    step = ns(PERIOD_S / CAPTURE_STEPS)
    return f"""* PCM capture for the DR-0001 section 4 FFT record: sd_mod_fast (ideal phases,
* sim/modulator/ideal_clk.py).  Drive: a 1 kHz differential sine at -3 dBFS ({PEAK_V:.4f} V peak
* per side about VCM; 0 dBFS is the 2.0 V reference span) that starts at a rising zero crossing when
* the reset is released ({ns(RESET_S)}, after {RESET_CLOCKS} clocks).  The control block resamples v(q) and v(x2)
* every {step} (linearize) and writes bits.txt (wrdata): row {CAPTURE_STEPS} s reads the decision of strobe
* s - 1 and row {CAPTURE_STEPS} (s - 1) + 1 reads x2 {ns(STROBE_READ_S)} into that strobe's clock, in the hold before it.
* {clocks} post-reset clocks end at {ns(t_stop)}.  Generated by sim/modulator/pcm_capture.py.
.include "{MODELS}/design.ngspice"
.lib "{MODELS}/sm141064.ngspice" {section}
.lib "{MODELS}/sm141064.ngspice" {MIM_SECTION}
.include "sd_mod.spice"
.include "sd_mod_ideal_clk.spice"
Vdd vdd 0 {vdd:.2f}
Vcm vcm 0 1.65
Vrefp refp 0 2.65
Vrefn refn 0 0.65
Vinp vinp 0 SIN(1.65 {PEAK_V:.7f} 1k {ns(RESET_S)})
Vinn vinn 0 SIN(1.65 -{PEAK_V:.7f} 1k {ns(RESET_S)})
Vclku clku 0 PULSE(0 1 20.0n 0.2n 0.2n 121.8703125n 244.140625n)
Bclk clk 0 V=v(vdd)*v(clku)
Iba1 vdd ib1 20u
Iba2 vdd ib2 20u
Vrst rstu 0 PWL(0 1 {ns(RESET_S)} 1 {ns(RESET_S + 1e-9)} 0)
Brst rst 0 V=v(vdd)*v(rstu)
Brstb rstb 0 V=v(vdd)*(1-v(rstu))
Xmod clk vinp vinn refp refn vcm ib1 ib2 rst rstb q qb x1p x1n x2p x2n p1 p2 vdd 0 sd_mod_fast
Ex1 x1 0 x1p x1n 1
Ex2 x2 0 x2p x2n 1
.save v(q) v(x1) v(x2) i(vdd)
.control
run
linearize v(q) v(x2)
wrdata bits.txt v(q) v(x2)
quit
.endc
.tran {step} {ns(t_stop)} 0 {ns(MAX_STEP_S)}
.temp {temperature_c}
.meas tran capture_end_s MAX time
.meas tran x1_max MAX v(x1) FROM={ns(RESET_S - 5e-12)} TO={ns(t_stop)}
.meas tran x1_min MIN v(x1) FROM={ns(RESET_S - 5e-12)} TO={ns(t_stop)}
.meas tran x2_max MAX v(x2) FROM={ns(RESET_S - 5e-12)} TO={ns(t_stop)}
.meas tran x2_min MIN v(x2) FROM={ns(RESET_S - 5e-12)} TO={ns(t_stop)}
.meas tran idd_avg AVG i(vdd) FROM={ns(RESET_S - 5e-12)} TO={ns(t_stop)}
.end
"""


def request(clocks: int) -> dict:
    return {
        "backend": "batch",
        "engine": "ngspice",
        "models": {"pdk": "gf180mcuD"},
        "decks": [
            {"id": anchor_id, "deck": name, "outputs": ["bits.txt"], "timeout_s": UNIT_TIMEOUT_S}
            for anchor_id, _, _, _, name in ANCHORS
        ],
        "options": {
            "ngspice_init": ["set num_threads=1", "set measureprec=12", "set numdgt=12"],
            "timeout_s": UNIT_TIMEOUT_S,
        },
        "batch": {"image_profile": "simlong", "job_timeout_s": JOB_TIMEOUT_S,
                  "capacity_wait_s": 600},
    }


def files(clocks: int = CLOCKS) -> dict:
    """``{path: text}`` this script writes for ``clocks`` post-reset clocks."""
    out = {REQUEST: json.dumps(request(clocks), indent=1) + "\n"}
    for _, section, temperature_c, vdd, name in ANCHORS:
        out[BENCH / name] = deck(section, temperature_c, vdd, clocks)
    return out


def main(argv: list) -> int:
    clocks = CLOCKS
    if "--clocks" in argv:
        clocks = int(argv[argv.index("--clocks") + 1])
    targets = files(clocks)
    if "--check" in argv:
        stale = [p for p, text in targets.items() if not p.exists() or p.read_text() != text]
        for p in stale:
            print(f"{p.relative_to(ROOT)} is not current; run python3 sim/modulator/pcm_capture.py")
        return 1 if stale else 0
    for p, text in targets.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        print(p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
