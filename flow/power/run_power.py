#!/usr/bin/env python3
"""Activity-based power of the routed decimator (spec row 2.8, issue #73).

Needs the outputs of flow/request-par.json under flow/build/par/ and, on PATH,
iverilog, vvp and openroad. PDK_ROOT holds gf180mcuD. Writes its scratch to
flow/build/power/ and a JSON result to --out.

    python3 flow/power/run_power.py --out flow/reports/<UTC>-power.json

For each stimulus (ideal-loop bitstreams, not the transistor modulator) and
delay model, the as-built netlist is simulated, its output words are compared
with the bit-exact model, and OpenROAD/OpenSTA reports per-instance power from
the VCD with the extracted wiring of the route stage.

Delay models: "zero" uses the FUNCTIONAL cell models (no glitches); "sdf"
annotates OpenSTA's SDF of the same corner and extraction (cell and wire
delays, so combinational glitches are counted as far as Icarus models them).

Standard library only.
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import tempfile

FLOW = pathlib.Path(__file__).resolve().parents[1]
REPO = FLOW.parent
sys.path[:0] = [str(REPO / "verification" / "decimator"), str(REPO / "sim" / "behavioral")]

import capture_stim  # noqa: E402
import model  # noqa: E402
import modulator_check  # noqa: E402

LIB = "gf180mcu_fd_sc_mcu9t5v0"
CORNERS = ["tt_025C_3v30", "ss_n40C_3v00", "ss_125C_3v00", "ff_n40C_3v60", "ff_125C_3v60"]
SDF_CELL_FLAGS = ["-gspecify", "-Ttyp"]
SDF_CORNERS = ["tt_025C_3v30", "ss_125C_3v00", "ff_n40C_3v60"]
WARMUP = 2048    # clocks after reset before the capture; word 16 (first retained) is at edge 1973
CAPTURE = 4096   # one period of the 1 kHz tone at 4.096 MHz: 32 output words
BUILD = "build/power"   # relative to flow/: the openroad wrapper mounts only the cwd
GROUPS = ["clock_tree", "history_ff", "history_d_logic", "other_ff", "other_comb", "physical"]
PARTS = ["internal", "switching", "leakage", "total"]
WIRES = {
    "extracted": "read_spef build/par/decimator_route.spef",
    # fallback: tech-LEF wire RC over placement distances, not the routed geometry
    "placement-estimate": "set_wire_rc -layer Metal2\nestimate_parasitics -placement",
}


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run(cmd, cwd, log):
    res = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pathlib.Path(log).write_text(res.stdout)
    if res.returncode:
        raise SystemExit(f"{cmd[0]} failed (rc {res.returncode}), see {log}")
    return res.stdout


# ---- netlist classification ----

def parse_netlist(path):
    """{instance: (master, {pin: net})}, names without the Verilog escape."""
    text = pathlib.Path(path).read_text()
    cells = {}
    for master, name, body in re.findall(rf"^\s*({LIB}__\w+)\s+(\\\S+|\w+)\s*\((.*?)\);", text, re.M | re.S):
        pins = {p: " ".join(n.replace("\\", "").split())
                for p, n in re.findall(r"\.(\w+)\(\s*(.*?)\s*\)\s*(?=,|$)", body.strip(), re.S)}
        cells[name.lstrip("\\")] = (master.split("__")[1], pins)
    return cells


def classify(cells):
    """Group every instance: clock tree, history (sr) flops, the logic that
    only feeds history flop D pins, other flops, all other logic."""
    outputs = ("Z", "ZN", "Q", "QN", "S", "CO")
    loads = collections.defaultdict(list)
    for name, (_, pins) in cells.items():
        for pin, net in pins.items():
            if pin not in outputs:
                loads[net].append((name, pin))
    group = {n: "physical" for n, (m, _) in cells.items() if m.startswith(("fill", "endcap", "antenna"))}
    clock_nets, todo = {"clk"}, ["clk"]
    while todo:
        for name, _ in loads[todo.pop()]:
            master, pins = cells[name]
            if master.startswith("dff"):
                continue
            if not re.match(r"(clkbuf|clkinv|buf|inv|dly)", master):
                raise SystemExit(f"logic cell {name} ({master}) on the clock network")
            group[name] = "clock_tree"
            for pin, net in pins.items():
                if pin in outputs and net not in clock_nets:
                    clock_nets.add(net)
                    todo.append(net)
    for name, (master, pins) in cells.items():
        if master.startswith("dff"):
            group[name] = "history_ff" if re.match(r"sr\[\d+\]", pins.get("Q", "")) else "other_ff"

    def only_history(name, seen):
        if name in group:
            return group[name] in ("history_ff", "history_d_logic")
        if name in seen:
            return False
        nets = [n for p, n in cells[name][1].items() if p in outputs]
        sinks = [s for n in nets for s in loads[n]]
        ok = bool(sinks) and not any(n.startswith(("dout", "sr[")) for n in nets) and all(
            (pin == "D") if group.get(s) == "history_ff" else
            (s not in group or group[s] == "history_d_logic") and only_history(s, seen | {name})
            for s, pin in sinks)
        if ok:
            group[name] = "history_d_logic"
        return ok

    sys.setrecursionlimit(20000)
    for name in cells:
        only_history(name, frozenset())
    for name in cells:
        group.setdefault(name, "other_comb")
    # clock-tree power attributable to history flops: each buffer in proportion
    # to the history share of the flops below it
    below = {}

    def sinks_below(name):
        if name not in below:
            h = a = 0
            for pin, net in cells[name][1].items():
                if pin in outputs:
                    for s, _ in loads[net]:
                        if cells[s][0].startswith("dff"):
                            h, a = h + (group[s] == "history_ff"), a + 1
                        elif group[s] == "clock_tree":
                            x, y = sinks_below(s)
                            h, a = h + x, a + y
            below[name] = (h, a)
        return below[name]

    share = {}
    for name in cells:
        if group[name] == "clock_tree":
            h, a = sinks_below(name)
            share[name] = h / a if a else 0.0   # CTS load dummies: no flop below
    return group, share


# ---- simulation ----

def stimuli():
    n = WARMUP + CAPTURE
    zero, *_ = modulator_check.loop([0.0] * n, modulator_check.COEF)
    return {"zero_input": [1 if v > 0 else 0 for v in zero], "tone_1kHz_m3dBFS": capture_stim.bitstream(n)}


def expected_words(bits):
    dec = model.Decimator()
    out = []
    for edge, bit in enumerate(bits):
        valid, dout = dec.step(bit)
        if valid:
            out.append((edge, dout & 0xFFFF))
    return out


def write_sdf(path):
    return f"write_sdf -include_typ -divider . {path}\n"


def check_sdf(path, transcript):
    """Icarus returns zero even for skipped files and unmatched cell paths."""
    unmatched = 0
    for line in transcript.splitlines():
        if "Unable to match ModPath" in line:
            unmatched += 1
        elif "Could not find intermodpath!" in line or "Could not insert intermodpath!" in line:
            continue  # Icarus cannot model some bit-select interconnects.
        elif "TIMINGCHECK not supported" in line:
            continue
        elif re.search(r"SDF (WARNING|ERROR)|Skipping this annotation|VPI error", line, re.I):
            raise SystemExit(f"{path}: {line}")
    # Icarus 13 names the file on load. Version 12 names it on parsed
    # headers, including TIMESCALE, and has no separate load message.
    parsed_header = re.search(rf"^{re.escape(path.name)}:\d+:SDF INFO: TIMESCALE\s*:",
                              transcript, re.M)
    if f"SDF INFO: Loading {path.name} from " not in transcript and not parsed_header:
        raise SystemExit(f"{path}: simulator did not load the requested SDF")
    # Icarus emits one unmatched-ModPath diagnostic per rejected IOPATH.
    # Also fail on a syntactically valid file with no applicable cell delays.
    sdf = path.read_text()
    if re.search(r"\(\s*[-+.\deE]*\s*:\s*:", sdf):
        raise SystemExit(f"{path}: empty typical delay field")
    paths = len(re.findall(r"\(IOPATH\s", sdf))
    if unmatched >= paths:
        raise SystemExit(f"{path}: no annotated cell paths ({unmatched} rejected of {paths})")
    return {"cell_paths": paths, "unmatched_cell_paths": unmatched}


def run_directory():
    parent = FLOW / BUILD
    parent.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(dir=parent, prefix="run-")).relative_to(FLOW)


def compile_sim(delay, cellv, scratch):
    out = scratch / f"sim_{delay}.vvp"
    mode = ["-DFUNCTIONAL"] if delay == "zero" else [*SDF_CELL_FLAGS, "-ginterconnect"]
    run(["iverilog", "-g2012", "-s", "tb_power", *mode, "-o", out, "power/tb_power.v", "build/par/decimator.v",
         str(cellv / "primitives.v"), str(cellv / f"{LIB}.v")], FLOW, FLOW / scratch / f"iverilog_{delay}.log")
    return out


def simulate(vvp, tag, bits, sdf):
    args = ["vvp", pathlib.Path(vvp).name, f"+bits={tag}.bits", f"+warmup={WARMUP}", f"+capture={CAPTURE}",
            f"+words={tag}.words", f"+vcd={tag}.vcd"]
    if sdf:
        args.extend([f"+sdf={sdf}", "-sdf-info"])
    scratch = FLOW / vvp.parent
    log = scratch / f"{tag}.vvp.log"
    capture_stim.write_hex(bits, scratch / f"{tag}.bits")
    transcript = run(args, scratch, log)
    annotation = check_sdf(scratch / sdf, transcript) if sdf else None
    got = []
    for line in (scratch / f"{tag}.words").read_text().split("\n"):
        if line:
            edge, valid, word = line.split()
            got.append((int(edge), int(word, 16) if valid == "1" and "x" not in word else None))
    want = expected_words(bits)
    in_capture = sum(1 for e, _ in want if e >= WARMUP)
    notes = collections.Counter(re.sub(r"\d+", "N", ln)[:160] for ln in transcript.splitlines()
                                if "warning" in ln.lower() or "error" in ln.lower())
    return {"words_compared": len(want), "words_in_capture": in_capture, "match": got == want,
            "simulator_messages": dict(notes), "sdf_annotation": annotation}


# ---- OpenROAD ----

# OpenSTA also counts dangling CTS outputs as unannotated. Query the drivers
# of the actual signal/clock nets that have a load in this power session.
PARASITIC_REPORT = """
set design_nets 0
set annotated 0
foreach net [get_nets *] {
    set dbnet [sta::sta_to_db_net $net]
    if {[$dbnet getSigType] in {POWER GROUND} ||
        [$dbnet getITermCount] + [llength [$dbnet getBTerms]] < 2} {continue}
    incr design_nets
    set drivers [sta::net_driver_pins $net]
    set covered [expr {[llength $drivers] > 0}]
    foreach pin $drivers {
        if {![sta::parasitics_annotated $pin [sta::cmd_scene]]} {set covered 0}
    }
    incr annotated $covered
}
puts "@@DESIGN_NETS $annotated $design_nets"
report_parasitic_annotation
"""


def check_parasitics(output):
    warning = re.search(r"^.*\[WARNING STA-(?:1650|1648)\].*$", output, re.M)
    if warning:
        raise SystemExit(f"SPEF reader rejected annotation: {warning[0]}")
    nets = re.search(r"^@@DESIGN_NETS (\d+) (\d+)$", output, re.M)
    partial = re.search(r"^Found (\d+) partially unannotated drivers\.$", output, re.M)
    if not nets or not partial:
        raise SystemExit("missing SPEF annotation report")
    annotated, total = map(int, nets.groups())
    if total == 0 or annotated != total or int(partial[1]):
        raise SystemExit(f"incomplete SPEF annotation: {annotated}/{total} design nets, "
                         f"{partial[1]} partially unannotated drivers")
    return {"design_nets": total, "annotated_design_nets": annotated, "partially_unannotated_drivers": 0}


def tcl_head(pdk, corner, parasitics):
    ref = pdk / "libs.ref" / LIB
    return f"""read_lef {ref}/techlef/{LIB}__nom.tlef
read_lef {ref}/lef/{LIB}.lef
read_liberty {ref}/lib/{LIB}__{corner}.lib
read_def build/par/decimator.def
create_clock -name clk -period {1e9 / model.FS} [get_ports clk]
set_propagated_clock [get_clocks clk]
set_input_delay 0 -clock clk [get_ports {{din rst}}]
set_output_delay 0 -clock clk [all_outputs]
{WIRES[parasitics]}
{PARASITIC_REPORT if parasitics == "extracted" else ""}
"""


def openroad(script, name, scratch):
    path = scratch / f"{name}.tcl"
    (FLOW / path).write_text(script)
    return run(["openroad", "-no_init", "-exit", "-threads", "1", path], FLOW, FLOW / scratch / f"{name}.log")


def power(pdk, corner, parasitics, tag, group, share, scratch):
    out = openroad(tcl_head(pdk, corner, parasitics) + f"""read_vcd -scope tb_power/u_dut {scratch}/{tag}.vcd
puts "@@ANNOTATION"
report_activity_annotation
puts "@@TOTAL"
report_power -digits 9
puts "@@INSTANCES"
report_power -instances [get_cells *] -digits 9
""", f"power_{tag}_{corner}", scratch)
    ann = out.split("@@ANNOTATION")[1].split("@@TOTAL")[0]
    counts = {k: int(v) for k, v in re.findall(r"^\s*(\w+)\s+(\d+)\s*$", ann, re.M)}
    if counts.get("vcd", 0) <= 0 or counts.get("unannotated") != 0 or any(
            v for k, v in counts.items() if k not in ("vcd", "unannotated")):
        raise SystemExit(f"{tag}: incomplete VCD activity annotation: {counts}")
    wire_coverage = check_parasitics(out) if parasitics == "extracted" else None
    total = re.search(r"^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", out.split("@@TOTAL")[1], re.M).groups()
    sums = {g: dict.fromkeys(PARTS, 0.0) for g in GROUPS}
    clock_history = 0.0
    clock_history_dynamic = 0.0
    seen = set()
    for line in out.split("@@INSTANCES")[1].split("\n"):
        f = line.split()
        if len(f) != 5 or not re.match(r"-?[\d.]", f[0]):
            continue
        name = f[4].replace("\\", "")
        g = group.get(name)
        if g is None:
            if not re.match(r"(FILL|PHY|TAP|ENDCAP)", name, re.I):
                raise SystemExit(f"instance {name} of the DEF is not in the netlist")
            g = "physical"
        seen.add(name)
        for part, v in zip(PARTS, f[:4]):
            sums[g][part] += float(v) * 1e3
        if g == "clock_tree":
            clock_history += float(f[3]) * 1e3 * share[name]
            clock_history_dynamic += (float(f[0]) + float(f[1])) * 1e3 * share[name]
    missing = set(group) - seen
    if missing:
        raise SystemExit(f"{len(missing)} netlist instances without a power row, e.g. {sorted(missing)[:3]}")
    total_mw = {p: float(v) * 1e3 for p, v in zip(PARTS, total)}
    if not math.isclose(sum(s["total"] for s in sums.values()), total_mw["total"], rel_tol=1e-4):
        raise SystemExit("group sum does not equal the reported total")
    return {"total_mW": total_mw, "groups_mW": sums, "clock_tree_history_share_mW": clock_history,
            "clock_tree_history_dynamic_mW": clock_history_dynamic,
            "annotation": counts, "parasitic_annotation": wire_coverage}


def gating_estimate(p, counts, idle_internal):
    """Estimated saving from clock gating the history flops (no RTL change made).

    Use the zero-delay, zero-input history internal power at this Liberty
    corner as the clock-only baseline (the stored word is constant). Assume
    the same hold-cycle energy for both stimuli and delay models. Retain any
    excess internal power, all Q switching and leakage, and every 32nd clock.
    """
    ff = p["groups_mW"]["history_ff"]
    gate_cost = model.SR_DEPTH * ff["total"] / counts["history_ff"]
    clock_internal = min(idle_internal, ff["internal"])
    low = (1 - 1 / model.CIC_R) * (clock_internal + p["clock_tree_history_dynamic_mW"]) - gate_cost
    return {"saving_low": low, "saving_high": low + p["groups_mW"]["history_d_logic"]["total"]}


def checkpoint(out, result, *, first=False):
    """Claim the append-only name on first publication. Readers always see complete JSON."""
    fd, name = tempfile.mkstemp(dir=out.parent, prefix=f".{out.name}.")
    tmp = pathlib.Path(name)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(result, f, indent=1)
            f.write("\n")
        if first:
            try:
                os.link(tmp, out)
            except FileExistsError:
                raise SystemExit(f"{out} exists: records are append-only")
        else:
            os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--parasitics", choices=sorted(WIRES), default="extracted")
    ap.add_argument("--sdf-corners", nargs="*", choices=SDF_CORNERS, default=SDF_CORNERS,
                    help="corners for the delay-annotated runs (empty: zero delay only)")
    args = ap.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} exists: records are append-only")
    pdk = pathlib.Path(os.environ["PDK_ROOT"]) / "gf180mcuD"
    cellv = pdk / "libs.ref" / LIB / "verilog"
    scratch = run_directory()
    print(f"Scratch: {FLOW / scratch}", flush=True)
    cells = parse_netlist(FLOW / "build/par/decimator.v")
    group, share = classify(cells)
    result = {
        "schema": "sd-adc.decimator_power/1",
        "inputs_sha256": {n: sha256(FLOW / "build" / n) for n in (
            "syn/decimator_synth.v", "par/decimator.v", "par/decimator.def", "par/decimator.gds",
            *(["par/decimator_route.spef"] if args.parasitics == "extracted" else []))},
        "parasitics": args.parasitics,
        "tools": {"openroad": run(["openroad", "-version"], FLOW, FLOW / scratch / "openroad_version.log").strip(),
                  "iverilog": run(["iverilog", "-V"], FLOW, FLOW / scratch / "iverilog_version.log").split("\n")[0]},
        "interconnect_corner": "nom",
        "clock_Hz": model.FS,
        "warmup_clocks": WARMUP,
        "capture_clocks": CAPTURE,
        "instances_per_group": dict(collections.Counter(group.values())),
        "stimuli": {},
        "simulations": {},
        "power": [],
    }
    stim = stimuli()
    for name, bits in stim.items():
        result["stimuli"][name] = {"sha256": hashlib.sha256(bytes(bits)).hexdigest(),
                                   "ones_fraction_capture": sum(bits[WARMUP:]) / CAPTURE}

    checkpoint(args.out, result, first=True)
    vvps = {d: compile_sim(d, cellv, scratch) for d in ("zero", *(["sdf"] if args.sdf_corners else []))}
    jobs = [("zero", None)] + [("sdf", c) for c in args.sdf_corners]
    # zero delay first, then SDF corner by corner; the result file is rewritten after
    # every step, so an interrupted run leaves what it finished
    idle_internal = {}
    for delay, sdf_corner in jobs:
        if sdf_corner:
            openroad(tcl_head(pdk, sdf_corner, args.parasitics) + write_sdf(scratch / f"{sdf_corner}.sdf"),
                     f"sdf_{sdf_corner}", scratch)
        # Establish the clock-only baseline first. For the slower SDF runs,
        # publish the tone first so an interrupted run retains that capture.
        names = stim if delay == "zero" else reversed(stim)
        for sname in names:
            bits = stim[sname]
            tag = f"{sname}_{delay}" + (f"_{sdf_corner}" if sdf_corner else "")
            sim = simulate(vvps[delay], tag, bits, f"{sdf_corner}.sdf" if sdf_corner else None)
            result["simulations"][tag] = sim
            print(tag, sim, flush=True)
            if not sim["match"]:
                raise SystemExit(f"{tag}: netlist output differs from the model")
            corners = [sdf_corner] if sdf_corner else CORNERS
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                rows = pool.map(lambda c: power(pdk, c, args.parasitics, tag, group, share, scratch), corners)
                for corner, p in zip(corners, rows):
                    if delay == "zero" and sname == "zero_input":
                        if p["groups_mW"]["history_ff"]["switching"] != 0:
                            raise SystemExit("history Q toggled during the clock-only baseline")
                        idle_internal[corner] = p["groups_mW"]["history_ff"]["internal"]
                    p["clock_gating_estimate_mW"] = gating_estimate(p, result["instances_per_group"],
                                                                    idle_internal[corner])
                    result["power"].append({"stimulus": sname, "delay_model": delay, "corner": corner, **p})
                    print(tag, corner, round(p["total_mW"]["total"], 4), "mW", flush=True)
                    checkpoint(args.out, result)
            (FLOW / scratch / f"{tag}.vcd").unlink()


if __name__ == "__main__":
    main()
