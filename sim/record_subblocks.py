#!/usr/bin/env python3
"""Turn a finished ``klt sim`` report for a sub-block bench into a record.

Usage (from the repository root, numpy not needed):

    klt sim sim/<dir>/testbench/<bench>.request.json --wait-for-capacity 600 \\
        --portable-paths -o <scratch> --report-out <scratch>/report.json
    python3 sim/record_subblocks.py <bench> <scratch>/report.json

``<bench>`` is ``clkgen``, ``comparator``, ``ota_ac``, ``ota_slew``,
``ota_range``, ``ota_settle``, ``ota_settle_mimff``, ``ota_settle_mimss`` or
``dac_sign``; the ``ota_*`` benches live under ``sim/ota``.  The two ``_mim*``
requests run the ``ota_settle`` deck at the other two MIM corners.
``dac_sign`` (``sim/modulator``) is a single nominal point, not a PVT grid.  Writes,
without overwriting, ``sim/<dir>/records/<id>-<bench>.md`` and
``<id>-<bench>.report.json.gz``.  A grid with a missing point, an errored
point or a missed limit is recorded as such and the script exits 1.
"""

from __future__ import annotations

import datetime
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim" / "analysis"))
import clkgen_eval  # noqa: E402
import dac_sign_eval  # noqa: E402
import range_eval  # noqa: E402
import settling_eval  # noqa: E402

GRID = [(p, t, v) for p in ("typical", "ff", "ss", "fs", "sf")
        for t in (-40, 27, 125) for v in (2.97, 3.3, 3.63)]

# (name, unit, scale, lower limit, upper limit) in SI units.  Deadtime is the
# issue #3 requirement; the others are design targets of this bench, not
# ratified spec rows.
CLKGEN = [
    ("deadtime_s", "ns", 1e9, 1.5e-9, None),
    ("deadtime_50pct_s", "ns", 1e9, 1.5e-9, None),
    ("bottom_plate_lag_s", "ns", 1e9, 0.1e-9, None),
    ("phi1d_on_s", "ns", 1e9, 100e-9, None),
    ("phi2d_on_s", "ns", 1e9, 100e-9, None),
    ("idd_avg", "uA", 1e6, None, None),
]

SETTLE = [
    ("settle_err_int_pct", "%", 1, -0.01, 0.01),
    ("hold_err_pct", "%", 1, -0.01, 0.01),
    ("step_ratio", "", 1, 0.99, 1.01),
    ("ocm_err_mv", "mV", 1, -50, 50),
    ("step_v", "V", 1, None, None),
    ("tau_window_ns", "ns", 1, None, None),
]
# spec row 3.6 asks for the sign; the 10 % window on the size of each step and
# zero decision errors are targets of this bench, not ratified rows
DAC_SIGN = [
    ("x1_step_ratio_min", "", 1, 0.9, None),
    ("x1_step_ratio_max", "", 1, None, 1.1),
    ("x2_step_ratio_min", "", 1, 0.9, None),
    ("x2_step_ratio_max", "", 1, None, 1.1),
    ("decision_errors", "", 1, None, 0),
    ("steps_y_pos", "", 1, 1, None),
    ("steps_y_neg", "", 1, 1, None),
]

# spec row 2.9 compares each node's envelope with this range; the range itself
# is a characterization with no limit, and the 65 dB is the issue #3 OTA target
RANGE = [
    ("gain0_db", "dB", 1, 65, None),
    ("edge3_p_v", "V", 1, None, None),
    ("edge3_n_v", "V", 1, None, None),
    ("node_range_3db_v", "V", 1, None, None),
    ("edge6_p_v", "V", 1, None, None),
    ("edge6_n_v", "V", 1, None, None),
    ("node_range_v", "V", 1, None, None),
]
# benches whose figures come from the waveform: (reduction, figures)
WAVEFORM = {"clkgen": (clkgen_eval.evaluate, CLKGEN),
            "ota_settle": (settling_eval.evaluate, SETTLE),
            "ota_settle_mimff": (settling_eval.evaluate, SETTLE),
            "ota_settle_mimss": (settling_eval.evaluate, SETTLE),
            "dac_sign": (dac_sign_eval.evaluate, DAC_SIGN)}
# benches reduced from their own per-corner measurement values
VALUES = {"ota_range": (range_eval.evaluate, RANGE)}
REDUCTIONS = {**WAVEFORM, **VALUES}


def text(data: bytes) -> str:
    """Bytes already read, decoded as ``Path.read_text`` decodes a file: locale
    encoding and universal newlines, with any BOM left in place."""
    return io.TextIOWrapper(io.BytesIO(data)).read()


def includes(deck: Path, data: bytes) -> list:
    """The committed netlists a bench deck pulls in, from the deck's bytes ``data``."""
    return [(deck.parent / m).resolve() for m in
            re.findall(r'^\.include "(\.\./[^"]+)"', text(data), re.M)]


def mim_sections(request: dict) -> list:
    """The MIM library sections a request selects, over all its process corners.

    Raises ``ValueError`` if any corner selects none, where the library default
    would apply silently; call it only for a bench that instantiates a MIM.
    """
    found = set()
    for p in request["corners"]["process"]:
        sections = p.get("sections", []) if isinstance(p, dict) else []
        mim = [s for s in sections if s.startswith("mimcap_")]
        if not mim:
            raise ValueError(f"MIM instantiated, no mimcap_* section at corner {p}")
        found.update(mim)
    return sorted(found)


def sha(data: bytes) -> str:
    """The digest of bytes already read: a record digests what it used, never a second read."""
    return hashlib.sha256(data).hexdigest()


def scrub(node):
    """Drop per-corner artifact pointers and reduce host paths to file names."""
    if isinstance(node, dict):
        return {k: scrub(v) for k, v in node.items() if k != "artifacts"}
    if isinstance(node, list):
        return [scrub(v) for v in node]
    if isinstance(node, str):
        return re.sub(r"(?:/home/|/Users/|/tmp/|/root/)[^\s'\":]*/", "<host>/", node)
    return node


def main(block: str, report_path: str) -> int:
    folder = "ota" if block.startswith("ota_") else block
    grid = GRID
    if block == "dac_sign":
        folder, grid = "modulator", [("typical", 27, 3.3)]
    bench = ROOT / "sim" / folder / "testbench"
    report = json.loads(Path(report_path).read_text())
    if report.get("error"):
        raise SystemExit(f"report is an error envelope: {report['error']}")
    points, problems, waves = {}, [], {}
    for c in report["corners"]:
        key = (c["process"], c["temperature_c"], c["supply_v"]["vdd"])
        if key in points:
            problems.append(f"duplicate point {c['corner_id']}")
        meas = {m["name"]: m for m in c["measurements"]}
        values = {n: m.get("value") for n, m in meas.items()}
        fails = [n for n, m in meas.items() if m.get("status") != "pass"]
        if block in WAVEFORM:
            wf = (c.get("artifacts") or {}).get("waveform")
            try:
                wf = Path(wf)
                wf = wf if wf.is_absolute() else Path(report_path).parent / wf
                data = wf.read_bytes()
                values.update(WAVEFORM[block][0](json.loads(text(data)), key[2]))
                waves[c["corner_id"]] = sha(data)
            except (TypeError, OSError, ValueError, StopIteration, IndexError) as exc:
                problems.append(f"{c['corner_id']}: no waveform figures ({type(exc).__name__})")
        elif block in VALUES:
            try:
                values.update(VALUES[block][0](values))
            except ValueError as exc:
                problems.append(f"{c['corner_id']}: no {block} figures ({exc})")
        if block in REDUCTIONS:
            for name, _, _, lo, hi in REDUCTIONS[block][1]:
                v = values.get(name)
                if v is None or (lo is not None and v < lo) or (hi is not None and v > hi):
                    fails.append(name)
        fails = list(dict.fromkeys(fails))
        if c.get("status") != "pass" and not fails:
            problems.append(f"{c['corner_id']}: status {c.get('status')}")
        if any(v is None for v in values.values()):
            problems.append(f"{c['corner_id']}: unmeasured value")
        points[key] = (values, fails, [d["code"] for d in c.get("diagnostics", [])])
    problems += [f"missing point {k}" for k in grid if k not in points]

    request_path = bench / f"{block}.request.json"
    request_data = request_path.read_bytes()
    request = json.loads(text(request_data))
    if block in REDUCTIONS:
        figures = REDUCTIONS[block][1]
        columns = [(n, u, s) for n, u, s, _, _ in figures]
        limits = [(n, u, None if lo is None else lo * s, None if hi is None else hi * s)
                  for n, u, s, lo, hi in figures]
    else:
        units = {"dB": ("dB", 1), "Hz": ("MHz", 1e-6), "deg": ("deg", 1), "rad": ("rad", 1),
                 "V/us": ("V/us", 1), "s": ("ns", 1e9), "V": ("mV", 1e3), "A": ("uA", 1e6), "ratio": ("", 1)}
        columns, limits = [], []
        for m in report["corners"][0]["measurements"]:
            u, s = units[m["unit"]]
            columns.append((m["name"], u, s))
        for m in request["measurements"]:
            u, s = units[m.get("unit", "V")]
            lim = m.get("limits", {})
            limits.append((m["name"], u,
                           lim["min"] * s if "min" in lim else None,
                           lim["max"] * s if "max" in lim else None))

    missed = sum(1 for _, f, _ in points.values() if f)
    status = "PASS" if not problems and not missed else "FAIL"
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    rid = f"{stamp}-{head}-{block}"
    out = ROOT / "sim" / folder / "records"
    out.mkdir(parents=True, exist_ok=True)

    env = report.get("environment", {})
    prov = report.get("provenance", {})
    # what the worker ran, against the submitting host: equal PDK stamps and
    # an equal engine banner do not prove equal model closures or solver builds
    worker = (env.get("remote") or {}).get("worker_environment") or {}
    pdk_cmp = (worker.get("pdk_stamp_comparison") or {}).get("status")
    build = worker.get("engine_build_comparison") or {}
    deck = bench / request["netlist"]
    deck_data = deck.read_bytes()
    netlists = [(p, p.read_bytes()) for p in includes(deck, deck_data)]
    netlists += [(deck, deck_data), (request_path, request_data)]
    mim = any("cap_mim" in text(data) for _, data in netlists[:-1])
    selected = ", ".join(f"`{s}`" for s in mim_sections(request)) if mim else ""
    sections = (f"{selected} only, at every point of this record"
                if mim else "none (no capacitor model instantiated; bench loads are ideal)")
    lines = [f"# {block} {'PVT' if grid is GRID else 'single-point'} record {rid}", "",
             f"- **Verdict**: {status} ({len(points)}/{len(grid)} points, {missed} with a missed limit, "
             f"{len(problems)} run problems)",
             "- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist",
             f"- **PDK**: gf180mcuD, `{json.dumps(prov.get('pdk', {}).get('version'))}`"
             + (f" (worker stamp vs client: {pdk_cmp})" if pdk_cmp else ""),
             f"- **Simulator**: ngspice {env.get('engine_version')} on the {env.get('engine_host')} host"
             + (f" (worker build vs client: banner {build.get('status')}, binary {build.get('digest')})"
                if build else "")
             + f"; klt `{prov.get('klt_version') or prov.get('tool', {}).get('version')}`",
             f"- **Batch job**: `{env.get('remote', {}).get('job_id')}`" if env.get("remote")
             else "- **Batch job**: none (run locally)",
             "- **Model sections**: MOS "
             + ("`typical` (tt) / `ff` / `ss` / `fs` / `sf`" if grid is GRID else "`typical` (tt)")
             + " from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: "
             + (sections if grid is GRID or not mim else selected),
             "- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V" if grid is GRID
             else "- **Grid**: one nominal point (typical/27C/3.30V); this is not PVT evidence",
             ""]
    lines += [f"- `{p.relative_to(ROOT)}` sha256 `{sha(data)}`" for p, data in netlists]
    lines += ["", "## Limits", "", "| Figure | Unit | Min | Max |", "|---|---|---:|---:|"]
    lines += [f"| {n} | {u} | {'' if lo is None else f'{lo:g}'} | {'' if hi is None else f'{hi:g}'} |"
              for n, u, lo, hi in limits if lo is not None or hi is not None]
    lines += ["", "## Range over the grid", "", "| Figure | Unit | Min (point) | Max (point) |",
              "|---|---|---|---|"]

    def label(k):
        return f"{k[0]}/{k[1]}C/{k[2]:.2f}V"

    for n, u, s in columns:
        have = [(v[n] * s, k) for k, (v, _, _) in points.items() if v.get(n) is not None]
        if have:
            lo, hi = min(have), max(have)
            lines.append(f"| {n} | {u} | {lo[0]:.4g} ({label(lo[1])}) | {hi[0]:.4g} ({label(hi[1])}) |")
    lines += ["", "## Every point", "",
              "| Point | " + " | ".join(f"{n}{f' ({u})' if u else ''}" for n, u, _ in columns)
              + " | Missed | Diagnostics |",
              "|---|" + "---:|" * len(columns) + "---|---|"]
    for k in grid:
        if k not in points:
            lines.append(f"| {label(k)} | MISSING |")
            continue
        v, f, d = points[k]
        cells = ["n/a" if v.get(n) is None else f"{v[n] * s:.4g}" for n, _, s in columns]
        lines.append(f"| {label(k)} | " + " | ".join(cells) + f" | {', '.join(f)} | {', '.join(d)} |")
    if problems:
        lines += ["", "## Run problems", ""] + [f"- {p}" for p in problems]
    if waves:
        lines += ["", "## Waveform digests (not committed)", ""]
        lines += [f"- {k}: `{v}`" for k, v in sorted(waves.items())]

    raw = gzip.compress(json.dumps(scrub(report), sort_keys=True).encode(), mtime=0)
    with open(out / f"{rid}.report.json.gz", "xb") as fh:
        fh.write(raw)
    with open(out / f"{rid}.md", "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{status}: sim/{folder}/records/{rid}.md")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
