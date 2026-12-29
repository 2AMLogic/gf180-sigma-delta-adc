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
units 1.6 times faster than this host, but the one-job deck did not run
faster there: the fleet run of 2026-12-27 reached 71 to 73 % of the record
in the job's 7,100 s, about 9,700 to 10,000 s per anchor, beyond the ceiling.
Each deck's ``timeout_s`` states the bound it is held to.

**A transient that spans two jobs.**  ngspice keeps no checkpoint, but the state of this circuit is
its node voltages (no inductor), so the record runs as two jobs.  Round A
(``pcm_capture_a.request.json``) runs, per anchor, a *head* deck, the capture
to the splice ``t_a`` (``HEAD_CLOCKS`` decisions, then the boundary sample),
and a *state* deck: the same transient with every vector saved and nothing
stored until two steps before the splice (``.tran`` ``tstart``), whose last
point, written as a binary raw file, is the whole state there.  Round B
(``pcm_capture_b.request.json``, written by ``--tail <round A report>``)
restarts each anchor from that state (``.ic`` on every node with ``uic``,
the drive at its phase at the splice, the reset released, time counted from
the splice) and captures the rest.  ``analysis/pcm_eval.splice`` joins the
head's capture to the tail's, refusing a tail whose first row is not the
head's last.  ``sim/README.md`` records the local probe of these decks.

Usage (from the repository root; ``--check`` exits 1 when the committed decks
and requests are not what this script writes; ``--tail REPORT`` writes round B
from a collected round A report instead):

    python3 sim/modulator/pcm_capture.py [--check] [--clocks N]
    python3 sim/modulator/pcm_capture.py --tail <round A report.json>

Standard library only.
"""

from __future__ import annotations

import json
import re
import struct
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
# The record does not fit one job (about 9,700 to 10,000 s per anchor on the fleet), so the
# transient spans two: a head deck captures the first half and a state deck, the same transient
# with storage from two steps before the splice, saves every node voltage there; a tail deck
# restarts from that state (`.ic` with `uic`) and captures the second half.
HEAD_CLOCKS = CLOCKS // 2  # post-reset decisions behind the splice: 264 frames, about 4,970 s on the fleet; the head's
# boundary sample at the splice and the tail's decisions share the record's 67,584 strobes
STATE_FILE = "state.raw"
ROUND_A = BENCH / "pcm_capture_a.request.json"  # head and state decks
ROUND_B = BENCH / "pcm_capture_b.request.json"  # tail decks, from round A's states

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


def end_period(clocks: int) -> int:
    """The last sample of a capture that holds ``clocks`` post-reset decisions, in clock periods from zero."""
    return FIRST_SAMPLE + clocks - 1


def splice_period(clocks_a: int) -> int:
    """The splice, in clock periods from zero: the head's last sample, one past its ``clocks_a``-th decision."""
    return end_period(clocks_a + 1)


def tail_periods(clocks_a: int, clocks: int) -> int:
    """The clock periods the tail of a ``clocks``-decision record runs for after the splice."""
    return end_period(clocks) - splice_period(clocks_a)


def stop_s(clocks: int) -> float:
    """End of a transient whose capture holds ``clocks`` post-reset decisions."""
    return end_period(clocks) * PERIOD_S


def sources(phase_deg: float | None = None) -> str:
    """The deck's sources: the drive, the input clock and the reset.  ``phase_deg`` is the drive's
    phase at the splice for a tail deck, whose transient starts there with the reset released."""
    if phase_deg is None:
        drive, reset = f"SIN(1.65 {{}} 1k {ns(RESET_S)})", f"PWL(0 1 {ns(RESET_S)} 1 {ns(RESET_S + 1e-9)} 0)"
    else:
        drive, reset = f"SIN(1.65 {{}} 1k 0 0 {phase_deg:.12g})", "0"
    return f"""Vinp vinp 0 {drive.format(f"{PEAK_V:.7f}")}
Vinn vinn 0 {drive.format(f"-{PEAK_V:.7f}")}
Vclku clku 0 PULSE(0 1 20.0n 0.2n 0.2n 121.8703125n 244.140625n)
Bclk clk 0 V=v(vdd)*v(clku)
Iba1 vdd ib1 20u
Iba2 vdd ib2 20u
Vrst rstu 0 {reset}
Brst rst 0 V=v(vdd)*v(rstu)
Brstb rstb 0 V=v(vdd)*(1-v(rstu))
Xmod clk vinp vinn refp refn vcm ib1 ib2 rst rstb q qb x1p x1n x2p x2n p1 p2 vdd 0 sd_mod_fast
Ex1 x1 0 x1p x1n 1
Ex2 x2 0 x2p x2n 1
"""


def preamble(section: str, temperature_c: int, vdd: float, note: str) -> str:
    return f"""* PCM capture for the DR-0001 section 4 FFT record: sd_mod_fast (ideal phases,
* sim/modulator/ideal_clk.py).  Drive: a 1 kHz differential sine at -3 dBFS ({PEAK_V:.4f} V peak
* per side about VCM; 0 dBFS is the 2.0 V reference span) that starts at a rising zero crossing when
* the reset is released ({ns(RESET_S)}, after {RESET_CLOCKS} clocks).  {note}  Generated by sim/modulator/pcm_capture.py.
.include "{MODELS}/design.ngspice"
.lib "{MODELS}/sm141064.ngspice" {section}
.lib "{MODELS}/sm141064.ngspice" {MIM_SECTION}
.include "sd_mod.spice"
.include "sd_mod_ideal_clk.spice"
Vdd vdd 0 {vdd:.2f}
Vcm vcm 0 1.65
Vrefp refp 0 2.65
Vrefn refn 0 0.65
"""


CAPTURE_NOTE = ("The control block resamples v(q) and v(x2)\n"
                "* every {step} (linearize) and writes bits.txt (wrdata): row {CAPTURE_STEPS} s reads the decision of strobe\n"
                "* s - 1 and row {CAPTURE_STEPS} (s - 1) + 1 reads x2 {read} into that strobe's clock, in the hold before it.\n"
                "* {clocks} post-reset clocks end at {stop}.")


def capture_deck(section: str, temperature_c: int, vdd: float, t_stop: float, clocks: int,
                 phase_deg: float | None = None, ic: dict | None = None) -> str:
    """``sd_mod_fast`` with its capture control block and ``.meas`` cards, to ``t_stop``.

    With ``phase_deg`` the drive starts at that phase and the reset is released
    from the first instant, as the tail of a transient that spans two jobs
    needs; ``ic`` then sets every node voltage at the splice (``.ic`` with
    ``uic``), the deck's time is counted from the splice and its ``.meas``
    windows start at its first instant.
    """
    step = ns(PERIOD_S / CAPTURE_STEPS)
    note = CAPTURE_NOTE.format(step=step, CAPTURE_STEPS=CAPTURE_STEPS, read=ns(STROBE_READ_S),
                               clocks=clocks, stop=ns(t_stop))
    restart = ""
    meas_from = RESET_S - 5e-12
    if ic:
        lines, line = [], ".ic"
        for node, value in ic.items():
            line += f" v({node})={value:.16g}"
            if len(line) > 200:
                lines.append(line)
                line = ".ic"
        lines.append(line)
        restart = "\n".join(lines) + "\n"
        note = (f"Time is counted from the splice.  {note}  The transient restarts from the state deck's"
                " last point: every node voltage set by .ic, uic, the drive at its phase there and the reset released.")
        meas_from = 0.0
    return (preamble(section, temperature_c, vdd, note) + sources(phase_deg)
            + f""".save v(q) v(x1) v(x2) i(vdd)
{restart}.control
run
linearize v(q) v(x2)
wrdata bits.txt v(q) v(x2)
quit
.endc
.tran {step} {ns(t_stop)} 0 {ns(MAX_STEP_S)}{' uic' if ic else ''}
.temp {temperature_c}
.meas tran capture_end_s MAX time
.meas tran x1_max MAX v(x1) FROM={ns(meas_from)} TO={ns(t_stop)}
.meas tran x1_min MIN v(x1) FROM={ns(meas_from)} TO={ns(t_stop)}
.meas tran x2_max MAX v(x2) FROM={ns(meas_from)} TO={ns(t_stop)}
.meas tran x2_min MIN v(x2) FROM={ns(meas_from)} TO={ns(t_stop)}
.meas tran idd_avg AVG i(vdd) FROM={ns(meas_from)} TO={ns(t_stop)}
.end
""")


def deck(section: str, temperature_c: int, vdd: float, clocks: int) -> str:
    return capture_deck(section, temperature_c, vdd, stop_s(clocks), clocks)


def t_a(clocks_a: int) -> float:
    """The splice: ``clocks_a`` post-reset decisions lie behind it and the next strobe follows it."""
    return splice_period(clocks_a) * PERIOD_S


def drive_phase_deg(t: float) -> float:
    """The drive's phase at ``t``, which the tail deck's sine starts with."""
    return (360.0 * 1000.0 * (t - RESET_S)) % 360.0


def head_deck(section: str, temperature_c: int, vdd: float, clocks_a: int) -> str:
    """The capture to the splice: ``clocks_a`` post-reset decisions, then the boundary sample
    at the splice, which reads the strobe before it."""
    return capture_deck(section, temperature_c, vdd, t_a(clocks_a), clocks_a + 1)


def state_deck(section: str, temperature_c: int, vdd: float, clocks_a: int) -> str:
    """The head's transient with every vector saved and nothing stored until two steps before the
    splice, so its last point is the whole state there in a few kilobytes (``.tran`` ``tstart``)."""
    step = ns(PERIOD_S / CAPTURE_STEPS)
    return (preamble(section, temperature_c, vdd,
                     "The state at the splice: the head deck's transient, every vector saved, stored from"
                     f" two steps before {ns(t_a(clocks_a))} and written as a binary raw file.")
            + sources() + f""".save all
.control
run
set filetype=binary
write {STATE_FILE} all
quit
.endc
.tran {step} {ns(t_a(clocks_a))} {ns(t_a(clocks_a) - 2 * PERIOD_S / CAPTURE_STEPS)} {ns(MAX_STEP_S)}
.temp {temperature_c}
.meas tran capture_end_s MAX time
.end
""")


def read_state(data: bytes) -> tuple[float, dict[str, float]]:
    """``(time, node voltages)`` of the last point of a binary raw file (``write ... all``).

    The file is little-endian doubles, every point holding the time and then
    one value per vector of its header, node voltages as ``v(...)``.
    """
    marker = b"Binary:\n"
    cut = data.find(marker)
    if cut < 0:
        raise ValueError("state file is not a binary raw file")
    header = data[:cut].decode()
    points = re.search(r"^No\. Points: (\d+)$", header, re.M)
    if "Flags: real" not in header or points is None or int(points.group(1)) < 1:
        raise ValueError("state file holds no real points")
    names = re.findall(r"^\t\d+\t(\S+)\t\S+$", header, re.M)
    width = 8 * len(names)
    start = cut + len(marker) + width * (int(points.group(1)) - 1)
    last = data[start:start + width]
    if len(last) != width:
        raise ValueError("state file is truncated")
    values = struct.unpack(f"<{len(names)}d", last)
    nodes = {n[2:-1]: v for n, v in zip(names, values) if n.startswith("v(")}
    if not nodes:
        raise ValueError("state file holds no node voltages")
    return values[0], nodes


def tail_deck(section: str, temperature_c: int, vdd: float, clocks_a: int, clocks: int, ic: dict) -> str:
    """The rest of the record from the splice: the sources at their values there and every node
    voltage set to the state deck's (``.ic`` with ``uic``)."""
    return capture_deck(section, temperature_c, vdd, stop_s(clocks) - t_a(clocks_a), tail_periods(clocks_a, clocks),
                        drive_phase_deg(t_a(clocks_a)), ic)


def unit(anchor_id: str, deck: str, output: str) -> dict:
    return {"id": anchor_id, "deck": deck, "outputs": [output], "timeout_s": UNIT_TIMEOUT_S}


def deck_request(units: list) -> dict:
    """A deck-list request over ``units``, each run verbatim by ``ngspice -b`` and bringing its outputs home.

    ``max_workers`` is the number of units: without it the worker's pool falls back to
    ``os.cpu_count() // 8``, two decks at a time on a 16-vCPU instance, and the six units of
    round A would take three waves of about 4,970 s, past the job ceiling."""
    return {
        "backend": "batch",
        "engine": "ngspice",
        "models": {"pdk": "gf180mcuD"},
        "decks": units,
        "options": {
            "ngspice_init": ["set num_threads=1", "set measureprec=12", "set numdgt=12"],
            "timeout_s": UNIT_TIMEOUT_S,
            "max_workers": len(units),
        },
        # a round runs about 83 minutes and the fleet has seen Spot reclaims 60 to 70 minutes
        # into a run, which would lose a transient that has no checkpoint
        "batch": {"capacity": "on-demand", "image_profile": "simlong", "job_timeout_s": JOB_TIMEOUT_S,
                  "capacity_wait_s": 600},
    }


def request(clocks: int) -> dict:
    return deck_request([unit(anchor_id, name, "bits.txt") for anchor_id, _, _, _, name in ANCHORS])


def segment_name(anchor_id: str, part: str) -> str:
    return f"pcm_capture_{anchor_id}_{part}.spice"


def head_state_files(clocks: int, clocks_a: int) -> dict:
    """``{path: text}`` of round A: each anchor's head and state deck, and their request."""
    out = {ROUND_A: json.dumps(request_a(), indent=1) + "\n"}
    for anchor_id, section, temperature_c, vdd, _ in ANCHORS:
        out[BENCH / segment_name(anchor_id, "head")] = head_deck(section, temperature_c, vdd, clocks_a)
        out[BENCH / segment_name(anchor_id, "state")] = state_deck(section, temperature_c, vdd, clocks_a)
    return out


def request_a() -> dict:
    units = []
    for anchor_id, _, _, _, _ in ANCHORS:
        units.append(unit(anchor_id + "_head", segment_name(anchor_id, "head"), "bits.txt"))
        units.append(unit(anchor_id + "_state", segment_name(anchor_id, "state"), STATE_FILE))
    return deck_request(units)


def request_b() -> dict:
    return deck_request([unit(anchor_id + "_tail", segment_name(anchor_id, "tail"), "bits.txt")
                    for anchor_id, _, _, _, _ in ANCHORS])


def tail_files(states: dict[str, bytes], clocks: int, clocks_a: int) -> dict:
    """``{path: text}`` of round B from ``{anchor id: state file bytes}``: each anchor's tail deck
    and their request.  Every state must end at the splice."""
    out = {ROUND_B: json.dumps(request_b(), indent=1) + "\n"}
    for anchor_id, section, temperature_c, vdd, _ in ANCHORS:
        t, ic = read_state(states[anchor_id])
        if abs(t - t_a(clocks_a)) > 1e-15:
            raise ValueError(f"{anchor_id}: state ends at {t} s, not at the splice {t_a(clocks_a)} s")
        out[BENCH / segment_name(anchor_id, "tail")] = tail_deck(section, temperature_c, vdd, clocks_a, clocks, ic)
    return out


def states_from_report(report_path: Path) -> dict[str, bytes]:
    """``{anchor id: state file bytes}`` from a collected round A report: each ``<anchor>_state``
    unit's ``state.raw`` output, which a finished unit has brought home.  A deck-list report lists a
    unit's outputs by name (``outputs``, a list) and the client collects them under the unit's id
    beside the report, as ``stdout`` is."""
    report = json.loads(report_path.read_text())
    if report.get("error") or report.get("mode", "decks") != "decks":
        raise ValueError(f"{report_path} is not a deck-list report")
    states = {}
    for u in report["units"]:
        if u["id"].endswith("_state") and u.get("status") == "pass" and STATE_FILE in (u.get("outputs") or []):
            states[u["id"][: -len("_state")]] = (report_path.parent / u["id"] / STATE_FILE).read_bytes()
    missing = [a for a, *_ in ANCHORS if a not in states]
    if missing:
        raise ValueError("no state for " + ", ".join(missing))
    return states


def files(clocks: int = CLOCKS) -> dict:
    """``{path: text}`` this script writes for ``clocks`` post-reset clocks: the one-job decks and
    request, and round A of the two-job plan (head and state decks, their request)."""
    out = {REQUEST: json.dumps(request(clocks), indent=1) + "\n"}
    for _, section, temperature_c, vdd, name in ANCHORS:
        out[BENCH / name] = deck(section, temperature_c, vdd, clocks)
    out.update(head_state_files(clocks, clocks // 2))
    return out


def main(argv: list) -> int:
    clocks = CLOCKS
    if "--clocks" in argv:
        clocks = int(argv[argv.index("--clocks") + 1])
    if "--tail" in argv:
        targets = tail_files(states_from_report(Path(argv[argv.index("--tail") + 1])), clocks, clocks // 2)
    else:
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
