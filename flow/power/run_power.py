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

FLOW = pathlib.Path(__file__).resolve().parents[1]
REPO = FLOW.parent
sys.path[:0] = [str(REPO / "verification" / "decimator"), str(REPO / "sim" / "behavioral")]

import capture_stim  # noqa: E402
import model  # noqa: E402
import modulator_check  # noqa: E402

LIB = "gf180mcu_fd_sc_mcu9t5v0"
CORNERS = ["tt_025C_3v30", "ss_n40C_3v00", "ss_125C_3v00", "ff_n40C_3v60", "ff_125C_3v60"]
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
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    pathlib.Path(log).write_text(res.stdout + res.stderr)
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
    return {"tone_1kHz_m3dBFS": capture_stim.bitstream(n), "zero_input": [1 if v > 0 else 0 for v in zero]}


def expected_words(bits):
    dec = model.Decimator()
    out = []
    for edge, bit in enumerate(bits):
        valid, dout = dec.step(bit)
        if valid:
            out.append((edge, dout & 0xFFFF))
    return out


def compile_sim(delay, cellv):
    out = f"{BUILD}/sim_{delay}.vvp"
    mode = ["-DFUNCTIONAL"] if delay == "zero" else ["-gspecify", "-ginterconnect"]
    run(["iverilog", "-g2012", *mode, "-o", out, "power/tb_power.v", "build/par/decimator.v",
         str(cellv / "primitives.v"), str(cellv / f"{LIB}.v")], FLOW, FLOW / f"{BUILD}/iverilog_{delay}.log")
    return out


def simulate(vvp, tag, bits, sdf):
    args = ["vvp", pathlib.Path(vvp).name, f"+bits={tag}.bits", f"+warmup={WARMUP}", f"+capture={CAPTURE}",
            f"+words={tag}.words", f"+vcd={tag}.vcd"]
    if sdf:
        args.append(f"+sdf={sdf}")
    log = FLOW / f"{BUILD}/{tag}.vvp.log"
    capture_stim.write_hex(bits, FLOW / f"{BUILD}/{tag}.bits")
    run(args, FLOW / BUILD, log)
    got = []
    for line in (FLOW / f"{BUILD}/{tag}.words").read_text().split("\n"):
        if line:
            edge, valid, word = line.split()
            got.append((int(edge), int(word, 16) if valid == "1" and "x" not in word else None))
    want = expected_words(bits)
    in_capture = sum(1 for e, _ in want if e >= WARMUP)
    notes = collections.Counter(re.sub(r"\d+", "N", ln)[:160] for ln in log.read_text().split("\n")
                                if "warning" in ln.lower() or "error" in ln.lower())
    return {"words_compared": len(want), "words_in_capture": in_capture, "match": got == want,
            "simulator_messages": dict(notes)}


# ---- OpenROAD ----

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
"""


def openroad(script, name):
    path = f"{BUILD}/{name}.tcl"
    (FLOW / path).write_text(script)
    return run(["openroad", "-no_init", "-exit", "-threads", "1", path], FLOW, FLOW / f"{BUILD}/{name}.log")


def power(pdk, corner, parasitics, tag, group, share):
    out = openroad(tcl_head(pdk, corner, parasitics) + f"""read_vcd -scope tb_power/u_dut {BUILD}/{tag}.vcd
puts "@@ANNOTATION"
report_activity_annotation
puts "@@TOTAL"
report_power -digits 9
puts "@@INSTANCES"
report_power -instances [get_cells *] -digits 9
""", f"power_{tag}_{corner}")
    ann = out.split("@@ANNOTATION")[1].split("@@TOTAL")[0]
    total = re.search(r"^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", out.split("@@TOTAL")[1], re.M).groups()
    sums = {g: dict.fromkeys(PARTS, 0.0) for g in GROUPS}
    clock_history = 0.0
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
    missing = set(group) - seen
    if missing:
        raise SystemExit(f"{len(missing)} netlist instances without a power row, e.g. {sorted(missing)[:3]}")
    total_mw = {p: float(v) * 1e3 for p, v in zip(PARTS, total)}
    if not math.isclose(sum(s["total"] for s in sums.values()), total_mw["total"], rel_tol=1e-4):
        raise SystemExit("group sum does not equal the reported total")
    counts = dict((k, int(v)) for k, v in re.findall(r"^\s*(vcd|unannotated)\s+(\d+)", ann, re.M))
    return {"total_mW": total_mw, "groups_mW": sums, "clock_tree_history_share_mW": clock_history,
            "annotation": counts}


def gating_estimate(p, counts):
    """Estimated saving from clock gating the history flops (no RTL change made).

    The sample memory shifts once every 32 clocks, so 31/32 of the power of the
    history flops and of their share of the clock tree is removable. Charged
    against it: one clock gate per 21-bit entry (54), each assumed to cost as
    much as one history flop. The upper figure also removes the hold/shift logic
    that only feeds history D pins.
    """
    ff = p["groups_mW"]["history_ff"]["total"]
    low = 31 / 32 * (ff + p["clock_tree_history_share_mW"]) - model.SR_DEPTH * ff / counts["history_ff"]
    return {"saving_low": low, "saving_high": low + p["groups_mW"]["history_d_logic"]["total"]}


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
    (FLOW / BUILD).mkdir(parents=True, exist_ok=True)

    cells = parse_netlist(FLOW / "build/par/decimator.v")
    group, share = classify(cells)
    result = {
        "schema": "sd-adc.decimator_power/1",
        "inputs_sha256": {n: sha256(FLOW / "build" / n) for n in (
            "syn/decimator_synth.v", "par/decimator.v", "par/decimator.def", "par/decimator.gds",
            *(["par/decimator_route.spef"] if args.parasitics == "extracted" else []))},
        "parasitics": args.parasitics,
        "tools": {"openroad": run(["openroad", "-version"], FLOW, FLOW / f"{BUILD}/ver.log").strip(),
                  "iverilog": run(["iverilog", "-V"], FLOW, FLOW / f"{BUILD}/ver.log").split("\n")[0]},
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

    vvps = {d: compile_sim(d, cellv) for d in ("zero", *(["sdf"] if args.sdf_corners else []))}
    jobs = [("zero", None)] + [("sdf", c) for c in args.sdf_corners]
    # zero delay first, then SDF corner by corner; the result file is rewritten after
    # every step, so an interrupted run leaves what it finished
    for delay, sdf_corner in jobs:
        if sdf_corner:
            openroad(tcl_head(pdk, sdf_corner, args.parasitics) + f"write_sdf -divider . {BUILD}/{sdf_corner}.sdf\n",
                     f"sdf_{sdf_corner}")
        for sname, bits in stim.items():
            tag = f"{sname}_{delay}" + (f"_{sdf_corner}" if sdf_corner else "")
            sim = simulate(vvps[delay], tag, bits, f"{sdf_corner}.sdf" if sdf_corner else None)
            result["simulations"][tag] = sim
            print(tag, sim, flush=True)
            if not sim["match"]:
                raise SystemExit(f"{tag}: netlist output differs from the model")
            corners = [sdf_corner] if sdf_corner else CORNERS
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                rows = pool.map(lambda c: power(pdk, c, args.parasitics, tag, group, share), corners)
                for corner, p in zip(corners, rows):
                    p["clock_gating_estimate_mW"] = gating_estimate(p, result["instances_per_group"])
                    result["power"].append({"stimulus": sname, "delay_model": delay, "corner": corner, **p})
                    print(tag, corner, round(p["total_mW"]["total"], 4), "mW", flush=True)
                    args.out.write_text(json.dumps(result, indent=1) + "\n")
            (FLOW / f"{BUILD}/{tag}.vcd").unlink()


if __name__ == "__main__":
    main()
