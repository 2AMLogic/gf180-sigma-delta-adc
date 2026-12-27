#!/usr/bin/env python3
"""Turn a finished ``klt sim`` deck-list report for ``pcm_capture`` into a record.

Usage (from the repository root; NumPy and SciPy are needed by the decimator
model):

    klt sim sim/modulator/testbench/pcm_capture.request.json --wait-for-capacity 600 \\
        --portable-paths -o <scratch> --report-out <scratch>/report.json
    uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 --with mpmath==1.4.1 \\
        python -IB sim/record_pcm.py <scratch>/report.json [--artifacts <scratch>]

Each unit of the report is one anchor's capture (``sim/modulator/pcm_capture.py``).
The recorder verifies the committed decks and request against the generator,
binds each unit to them and to the committed netlists through the report's
digests, and binds ``bits.txt`` to its recorded digest.  A unit must have
passed, brought its capture home, reached the record's end and held 67,584
post-reset decisions; anything else is incomplete.  The capture is graded
through ``analysis/pcm_eval``: the DR-0003 chain (CIC4 divide by 32, 53-tap
FIR divide by 4) on its last 512 retained words, coherent at bin 16, and the
deck's decisions are counted against the comparator input the capture reads
in the hold before each strobe (``decision_errors``).

No limit is applied: the SNDR, ENOB and SFDR rows of the spec are proposed.
``sndr_with_noise_budget_db`` is an estimate, a simulated quantization and
distortion residual plus the analytic 125 C budget and its allocations.

Writes, without overwriting, ``sim/modulator/records/<id>-pcm_capture.md``
and ``<id>-pcm_capture.report.json.gz``; exits 1 when an anchor is incomplete
or missing.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim" / "analysis"))
sys.path.insert(0, str(ROOT / "sim" / "modulator"))
import pcm_capture  # noqa: E402
import pcm_eval  # noqa: E402
from record_subblocks import per_shard, scrub, sha, shard_view, text  # noqa: E402

# the .meas cards of the capture decks (pcm_capture.deck), in stdout
MEAS = ("capture_end_s", "x1_max", "x1_min", "x2_max", "x2_min", "idd_avg")
CAPTURE = "bits.txt"
# (figure, unit, scale): completeness first, then the deck's decisions against its own input, the spectrum and the capture's own measurements
FIGURES = [
    ("clocks", "", 1), ("record_words", "", 1), ("tone_bin", "", 1), ("capture_end_s", "ms", 1e3),
    ("decision_errors", "", 1), ("decision_error_max_abs_x2_v", "mV", 1e3),
    ("qd_sndr_db", "dB", 1), ("qd_enob_bits", "bits", 1), ("qd_sfdr_db", "dB", 1), ("spur_hz", "kHz", 1e-3),
    ("noise_budget_v2", "V^2", 1), ("sndr_with_noise_budget_db", "dB", 1),
    ("x1_max", "V", 1), ("x1_min", "V", 1), ("x2_max", "V", 1), ("x2_min", "V", 1), ("idd_avg", "mA", 1e3),
]


def measurements(stdout: str) -> dict:
    """The capture deck's ``.meas`` results from a unit's stdout, None for a card ngspice did not answer.

    A deck whose transient ran twice prints its block twice; the last block is read.
    """
    out = {}
    for name in MEAS:
        found = re.findall(rf"^\s*{name}\s*=\s*([-+\d.eE]+)", stdout, re.M)
        try:
            out[name] = float(found[-1]) if found else None
        except ValueError:
            out[name] = None
    return out


def grade(unit: dict, deck: bytes, includes: dict, artifacts: Path, vdd: float) -> dict:
    """One anchor's figures from its unit, or ``ValueError`` when the capture is incomplete.

    A unit that did not run the committed deck and netlists, or whose capture
    does not match its recorded digest, is refused outright (``SystemExit``).
    """
    anchor = unit.get("id")
    if unit.get("deck_sha256") != sha(deck):
        raise SystemExit(f"{anchor}: the unit did not run the committed deck (deck digest differs)")
    if unit.get("include_sha256") != includes:
        raise SystemExit(f"{anchor}: the unit's include closure differs from the committed netlists")
    if unit.get("status") != "pass" or unit.get("exit_code") != 0:
        raise ValueError(f"unit status {unit.get('status')} (exit {unit.get('exit_code')})")
    if CAPTURE not in (unit.get("outputs") or []):
        raise ValueError(f"no {CAPTURE} came home (missing: {unit.get('missing_outputs')})")
    try:
        data = (artifacts / anchor / CAPTURE).read_bytes()
        stdout = text((artifacts / unit["stdout"]).read_bytes())
    except OSError as exc:
        raise ValueError(f"could not read the unit's evidence ({exc})") from exc
    if (unit.get("output_sha256") or {}).get(CAPTURE) != sha(data):
        raise SystemExit(f"{anchor}: {CAPTURE} differs from its recorded digest")
    meas = measurements(stdout)
    required = pcm_capture.stop_s(pcm_capture.CLOCKS)
    end = meas["capture_end_s"]
    if end is None or end < required:
        raise ValueError(f"capture_end_s={end} (requires {required} s)")
    out = pcm_eval.capture_figures(text(data), vdd, pcm_capture.RESET_S, pcm_capture.RECORD_WORDS,
                                   steps=pcm_capture.CAPTURE_STEPS)
    if out["clocks"] != pcm_capture.CLOCKS:
        raise ValueError(f"{out['clocks']} post-reset clocks (requires {pcm_capture.CLOCKS})")
    out.update(meas)
    return out


def committed():
    """The request, decks and netlists the generator writes, verified against the checkout."""
    request_data = pcm_capture.REQUEST.read_bytes()
    if json.loads(text(request_data)) != pcm_capture.request(pcm_capture.CLOCKS):
        raise SystemExit(f"{pcm_capture.REQUEST.relative_to(ROOT)} is not what sim/modulator/pcm_capture.py writes; run it")
    decks = {}
    for anchor_id, section, temperature_c, vdd, name in pcm_capture.ANCHORS:
        deck = (pcm_capture.BENCH / name).read_bytes()
        if text(deck) != pcm_capture.deck(section, temperature_c, vdd, pcm_capture.CLOCKS):
            raise SystemExit(f"{pcm_capture.BENCH.relative_to(ROOT) / name} is not what sim/modulator/pcm_capture.py writes; run it")
        decks[anchor_id] = deck
    includes = {"sd_mod.spice": sha(pcm_capture.SD_MOD.read_bytes()),
                "sd_mod_ideal_clk.spice": sha((pcm_capture.BENCH / "sd_mod_ideal_clk.spice").read_bytes())}
    return request_data, decks, includes


def chain_revision() -> list:
    """The decimator and reduction sources this record grades with, by digest."""
    sources = [("sim/behavioral/decimator_selection.py", "behavioral model"),
               ("sim/analysis/spectrum.py", "spectrum"), ("sim/analysis/noise_budget.py", "noise budget")]
    texts = [f"{label} `{name}` sha256 `{sha((ROOT / name).read_bytes())}`" for name, label in sources]
    lock = json.loads((ROOT / "reuse.lock.json").read_text())
    rtl = next(i for i in lock["imports"] if i["path"] == "rtl/decimator.v")
    assert sha((ROOT / "rtl" / "decimator.v").read_bytes()) == rtl["sha256"], "rtl/decimator.v differs from reuse.lock.json"
    texts.append(f"pinned RTL `rtl/decimator.v` sha256 `{rtl['sha256']}` ({lock['source']['repo']} at "
                 f"`{lock['source']['commit'][:12]}`, `reuse.lock.json`)")
    return texts


def main(report_path: str, artifacts_dir: str | None = None, records: Path | None = None) -> int:
    """Write the record under ``sim/modulator/records`` (or ``records``) and return its verdict."""
    payload = Path(report_path)
    report = json.loads(gzip.decompress(payload.read_bytes()) if payload.suffix == ".gz" else payload.read_text())
    if report.get("error"):
        raise SystemExit(f"report is an error envelope: {report['error']}")
    if report.get("mode") != "decks":
        raise SystemExit("not a deck-list report")
    request_data, decks, includes = committed()
    artifacts = Path(artifacts_dir) if artifacts_dir else payload.parent
    units = {u.get("id"): u for u in report.get("units") or []}
    points, incomplete, problems = {}, {}, []
    for anchor_id, _, _, vdd, _ in pcm_capture.ANCHORS:
        unit = units.get(anchor_id)
        if unit is None:
            problems.append(f"missing unit {anchor_id}")
            continue
        try:
            points[anchor_id] = grade(unit, decks[anchor_id], includes, artifacts, vdd)
        except ValueError as exc:
            incomplete[anchor_id] = str(exc)
            problems.append(f"{anchor_id}: incomplete: {exc}")
    anchors = {a[0]: a for a in pcm_capture.ANCHORS}

    status = "PASS" if not problems else "FAIL"
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    rid = f"{stamp}-{head}-pcm_capture"
    out = Path(records) if records else ROOT / "sim" / "modulator" / "records"
    out.mkdir(parents=True, exist_ok=True)
    env = report.get("environment", {})
    prov = report.get("proven", {})
    jobs, shards = shard_view(env)
    pdk_cmp = per_shard(shards, lambda w: (w.get("pdk_stamp_comparison") or {}).get("status") or "n/a") if shards else None
    build = (per_shard(shards, lambda w: f"banner {(w.get('engine_build_comparison') or {}).get('status')}, "
                f"binary {(w.get('engine_build_comparison') or {}).get('digest')}") if shards else "")
    stop_ms = pcm_capture.stop_s(pcm_capture.CLOCKS) * 1e3
    lines = [
        f"# pcm_capture anchor-points record {rid}", "",
        "- **Verdict**: " + (f"{status} ({len(points)}/{len(anchors)} anchors graded, {len(incomplete)} incomplete, "
                             f"{len(problems)} run problems)"),
        "- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist (`sd_mod_fast`, ideal phases)",
        f"- **PDK**: gf180mcuD, `{json.dumps(prov.get('pdk', {}).get('version'))}`"
        + (f" (worker stamp vs client: {pdk_cmp})" if pdk_cmp else ""),
        f"- **Simulator**: ngspice {env.get('engine_version')} on the {env.get('engine_host')} host"
        + (f" (worker build vs client: {build})" if build else "")
        + f"; klt `{prov.get('klt_version') or env.get('klt_version')}`",
        ("- **Batch job**: " + ", ".join(f"`{j}`" for j in jobs) if jobs
         else "- **Batch job**: none (run locally)"),
        f"- **Stimulus**: 1 kHz differential sine at -3 dBFS ({pcm_capture.PEAK_V:.4f} V peak per side about VCM; "
        "0 dBFS is the 2.0 V reference span), rising zero crossing at the reset release; "
        "`mimcap_typical` at typical/27C/3.30V, ss/125C/2.97V and ff/-40C/3.63V",
        f"- **Analog transient**: {pcm_capture.CLOCKS} post-reset clocks, {stop_ms:.7f} ms at the 5 ns largest step; "
        "one settled decision and one held comparator input per clock leave the simulator",
        "- **Decision accounting**: the capture also reads the comparator's input `x2` once per clock, "
        f"{pcm_capture.ns(pcm_capture.STROBE_READ_S)} into the strobe's clock, in the hold between `phi2` falling "
        f"({pcm_capture.ns(pcm_capture.HOLD_S)}) and `phi1` strobing ({pcm_capture.ns(pcm_capture.STROBE_S)}); "
        "`decision_errors` counts the decisions this deck makes against its own `x2` by more than "
        f"{pcm_eval.TRIP_V * 1e3:g} mV (the `equiv_*` trip region) and `decision_error_max_abs_x2_v` is the "
        "largest `|x2|` so misdecided. The latch's kickback onto `x2` is not in the read",
        f"- **Digital**: DR-0003 chain, CIC4 divide by 32 and 53-tap FIR divide by 4; {pcm_eval.SETTLE_WORDS} words "
        f"discarded, {pcm_capture.RECORD_WORDS} retained; coherent tone bin "
        f"{int(round(1000.0 * pcm_capture.RECORD_WORDS / pcm_eval.F_OUT))} of {pcm_capture.RECORD_WORDS} "
        f"at {pcm_eval.F_OUT / 1000:g} kS/s, graded over 0-8 kHz (DR-0001 section 4)",
        "- **Decimator revision**: " + "; ".join(chain_revision()),
        "- **Noise**: `qd_*` hold quantization and distortion only. `sndr_with_noise_budget_db` is an estimate: the "
        "residual plus the analytic 125 C input-referred budget of DR-0001 section 3 (`noise_budget_v2`), whose "
        "settling, charge-injection and rounding/aliasing allocation may overlap the residual; it errs low in SNDR",
        "- **Limits**: none applied. The SNDR, ENOB, SFDR and dynamic-range rows of the spec are proposed; "
        "completeness requires the capture's end and clock count",
        *[f"- `sim/modulator/testbench/{a[4]}` sha256 `{sha(decks[a[0]])}`"
          + ("" if a[0] in points else " (not graded)") for a in pcm_capture.ANCHORS],
        f"- `sim/modulator/testbench/sd_mod.spice` -> `design/netlist/sd_mod.spice` sha256 `{includes['sd_mod.spice']}`",
        f"- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `{includes['sd_mod_ideal_clk.spice']}`",
        f"- Grading request `sim/modulator/testbench/pcm_capture.request.json` sha256 `{sha(request_data)}`",
        "", "## Every point", "",
        "| Anchor | " + " | ".join(f"{n}{f' ({u})' if u else ''}" for n, u, _ in FIGURES) + " |",
        "|---|" + "---:|" * len(FIGURES),
    ]
    for anchor_id, section, temperature_c, vdd, _ in pcm_capture.ANCHORS:
        if anchor_id in incomplete:
            lines.append(f"| {anchor_id} | INCOMPLETE ({incomplete[anchor_id]}) |")
        elif anchor_id not in points:
            lines.append(f"| {anchor_id} | MISSING |")
        else:
            v = points[anchor_id]
            cells = ["n/a" if v.get(n) is None else f"{v[n] * s:.6g}" for n, _, s in FIGURES]
            lines.append(f"| {anchor_id} | " + " | ".join(cells) + " |")
    if problems:
        lines += ["", "## Run problems", ""] + [f"- {p}" for p in problems]
    raw = gzip.compress(json.dumps(scrub(report), sort_keys=True).encode(), mtime=0)
    with open(out / f"{rid}.report.json.gz", "xb") as fh:
        fh.write(raw)
    with open(out / f"{rid}.md", "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{status}: sim/modulator/records/{rid}.md")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", help="klt deck-list report JSON or archived .report.json.gz")
    parser.add_argument("--artifacts", type=Path, help="the run's artifacts directory (-o), when the report is elsewhere")
    args = parser.parse_args()
    sys.exit(main(args.report, str(args.artifacts) if args.artifacts else None))
