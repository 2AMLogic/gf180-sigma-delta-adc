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
binds each unit to them and to the committed netlists through its digests, and
binds ``bits.txt`` to its recorded digest.  A unit the client collected from
the fleet carries no content hashes in the report: they are in the completion
record ``klt sim``'s worker wrote beside its outputs (``<unit>/unit.json``),
which is then read, checked to be that unit's and archived.  A unit must have
passed, brought its capture home, reached the record's end and held 67,584
post-reset decisions; anything else is incomplete.  The capture is graded
through ``analysis/pcm_eval``: the DR-0003 chain (CIC4 divide by 32, 53-tap
FIR divide by 4) on its last 512 retained words, coherent at bin 16, and the
deck's decisions are counted against the comparator input the capture reads
in the hold before each strobe (``decision_errors``).

A capture that spans two jobs is recorded from its round B report with
``--round-a <round A report>`` (``sim/modulator/pcm_capture.py``): round A's
head and state units and round B's tail units are bound to the generator as
above, the tail deck must be the one the generator writes from the state
round A brought home, and the head's and tail's captures are joined as
rows (``pcm_eval.splice_rows``, the join behind the text helper
``pcm_eval.splice``) and graded from them, as one capture's rows are.  The
archive holds both reports, the states in hex, so the tail decks can be
regenerated from it, and every completion record read (``unit_records``).
Before round B has run, nothing is graded: a head alone holds 264 words, and
the grader's tone-bin margin needs 512 (``spectrum.analyze``).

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
import json
import math
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "sim" / "analysis"))
sys.path.insert(0, str(ROOT / "sim" / "modulator"))
import noise_budget  # noqa: E402
import pcm_capture  # noqa: E402
import pcm_eval  # noqa: E402
from record_subblocks import per_shard, read_report, sha, shard_view, text, write_record  # noqa: E402

# the .meas cards of the capture decks (pcm_capture.deck), in stdout
MEAS = ("capture_end_s", "x1_max", "x1_min", "x2_max", "x2_min", "idd_avg")
CAPTURE = "bits.txt"
UNIT_RECORD = "unit.json"
# (figure, unit, scale): completeness first, then the deck's decisions against its own input, the spectrum and the capture's own measurements
FIGURES = [
    ("clocks", "", 1), ("record_words", "", 1), ("tone_bin", "", 1), ("capture_end_s", "ms", 1e3),
    ("decision_errors", "", 1), ("decision_error_max_abs_x2_v", "mV", 1e3),
    ("qd_sndr_db", "dB", 1), ("qd_enob_bits", "bits", 1), ("qd_sfdr_db", "dB", 1), ("spur_hz", "kHz", 1e-3),
    ("noise_budget_v2", "V^2", 1), ("sndr_with_noise_budget_db", "dB", 1),
    ("x1_max", "V", 1), ("x1_min", "V", 1), ("x2_max", "V", 1), ("x2_min", "V", 1), ("idd_avg", "mA", 1e3),
]


def instant_s(periods: int) -> float:
    """The instant ``periods`` clock periods after zero, as the nearest double.

    The deck's period is the decimal 244.140625 ns, so the instant is exact
    in decimal arithmetic and ``float`` rounds it once.  ngspice prints an
    instant of this record with 13 significant digits (``measureprec`` 12),
    which loses nothing, so a capture that reached it parses to this double
    (``test_instant_s_is_what_a_reached_end_parses_to``).  Products and
    differences of the binary ``PERIOD_S`` sit an ulp either side of it and
    refused a tail that had reached its end (``test_record_pcm``).
    """
    return float(Decimal(periods) * Decimal(repr(pcm_capture.PERIOD_S)))


def reached(end: float | None, periods: int) -> bool:
    """Whether a deck's ``capture_end_s`` is the instant ``periods`` clocks after its start or past it."""
    return end is not None and end >= instant_s(periods)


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


def content_hashes(unit: dict, artifacts: Path) -> tuple[dict, dict | None]:
    """A unit's ``output_sha256`` and ``include_sha256``, and the completion record they came from.

    A unit that ran on this host carries both in the report.  A unit the
    client collected from the fleet carries ``null``: the worker wrote them
    to ``<unit>/unit.json`` (``UNIT_RECORD``, klt's
    ``sim_decks_record.write_unit_record``) when the unit completed, after
    its outputs were on disk, and the merged report keeps the deck digest
    alone.  That record must be this unit's (its result names the unit and
    agrees with the report on the deck, the status and the exit code) or the
    unit is refused (``SystemExit``).
    """
    recorded = unit.get("output_sha256") or {}
    if unit.get("include_sha256") is not None and None not in recorded.values():
        return {"output_sha256": recorded, "include_sha256": unit["include_sha256"]}, None
    name = unit.get("id")
    try:
        record = json.loads((artifacts / name / UNIT_RECORD).read_text())
        result, key = record["result"], record["key"]
        outputs = record["output_sha256"]
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit(f"{name}: the report carries no content hashes and its {UNIT_RECORD} is missing or unreadable") from None
    if (record.get("record_version") != 1 or result.get("id") != name
            or result.get("deck_sha256") != unit.get("deck_sha256") or key.get("deck_sha256") != unit.get("deck_sha256")
            or (result.get("status"), result.get("exit_code")) != (unit.get("status"), unit.get("exit_code"))):
        raise SystemExit(f"{name}: {UNIT_RECORD} is not this unit's completion record")
    return {"output_sha256": outputs, "include_sha256": key.get("includes")}, record


def unit_evidence(unit: dict, anchor: str, deck: bytes, includes: dict, artifacts: Path, output: str,
                  records: dict | None = None) -> tuple[bytes, str]:
    """``output``'s bytes and the stdout text from a unit that ran the committed ``deck`` and netlists.

    A unit that did not, or whose output does not match its recorded digest,
    is refused outright (``SystemExit``); one that did not pass or brought
    nothing home is incomplete (``ValueError``).  A completion record the
    content hashes came from is kept in ``records`` under the unit's id.
    """
    if unit.get("deck_sha256") != sha(deck):
        raise SystemExit(f"{anchor}: the unit did not run the committed deck (deck digest differs)")
    if unit.get("status") != "pass" or unit.get("exit_code") != 0:
        raise ValueError(f"unit status {unit.get('status')} (exit {unit.get('exit_code')})")
    if output not in (unit.get("outputs") or []):
        raise ValueError(f"no {output} came home (missing: {unit.get('missing_outputs')})")
    hashes, record = content_hashes(unit, artifacts)
    if hashes["include_sha256"] != includes:
        raise SystemExit(f"{anchor}: the unit's include closure differs from the committed netlists")
    try:
        data = (artifacts / anchor / output).read_bytes()
        stdout = (artifacts / unit["stdout"]).read_bytes()
    except OSError as exc:
        raise ValueError(f"could not read the unit's evidence ({exc})") from exc
    if hashes["output_sha256"].get(output) != sha(data):
        raise SystemExit(f"{anchor}: {output} differs from its recorded digest")
    if records is not None and record is not None:
        records[anchor] = record
    return data, text(stdout)


def capture_rows(unit: dict, anchor: str, deck: bytes, includes: dict, artifacts: Path,
                 records: dict | None = None) -> tuple[list, str]:
    """A unit's ``bits.txt`` as the rows ``pcm_eval`` grades (``pcm_eval.read_rows``), and the
    stdout text of a unit that ran the committed ``deck`` and netlists (``unit_evidence``)."""
    data, stdout = unit_evidence(unit, anchor, deck, includes, artifacts, CAPTURE, records)
    return pcm_eval.read_rows(text(data)), stdout


def grade(unit: dict, deck: bytes, includes: dict, artifacts: Path, vdd: float, records: dict | None = None) -> dict:
    """One anchor's figures from its unit, or ``ValueError`` when the capture is incomplete."""
    anchor = unit.get("id")
    rows, stdout = capture_rows(unit, anchor, deck, includes, artifacts, records)
    meas = measurements(stdout)
    required = instant_s(pcm_capture.FIRST_SAMPLE + pcm_capture.CLOCKS - 1)
    end = meas["capture_end_s"]
    if not reached(end, pcm_capture.FIRST_SAMPLE + pcm_capture.CLOCKS - 1):
        raise ValueError(f"capture_end_s={end} (requires {required} s)")
    out = pcm_eval.capture_figures_rows(rows, vdd, pcm_capture.RESET_S, pcm_capture.RECORD_WORDS,
                                        steps=pcm_capture.CAPTURE_STEPS)
    if out["clocks"] != pcm_capture.CLOCKS:
        raise ValueError(f"{out['clocks']} post-reset clocks (requires {pcm_capture.CLOCKS})")
    out.update(meas)
    return out


def committed_two_job():
    """Round A of the two-job record: its request, head decks and state decks, verified against
    the generator."""
    request_data = pcm_capture.ROUND_A.read_bytes()
    if json.loads(text(request_data)) != pcm_capture.request_a():
        raise SystemExit(f"{pcm_capture.ROUND_A.relative_to(ROOT)} is not what sim/modulator/pcm_capture.py writes; run it")
    heads, states = {}, {}
    for anchor_id, section, temperature_c, vdd, _ in pcm_capture.ANCHORS:
        for store, expected, part in ((heads, pcm_capture.head_deck(section, temperature_c, vdd, pcm_capture.HEAD_CLOCKS), "head"),
                                      (states, pcm_capture.state_deck(section, temperature_c, vdd, pcm_capture.HEAD_CLOCKS), "state")):
            name = pcm_capture.segment_name(anchor_id, part)
            deck = (pcm_capture.BENCH / name).read_bytes()
            if text(deck) != expected:
                raise SystemExit(f"{pcm_capture.BENCH.relative_to(ROOT) / name} is not what sim/modulator/pcm_capture.py writes; run it")
            store[anchor_id] = deck
    return request_data, heads, states


def grade_two_job(anchor_id: str, vdd: float, round_a: dict, round_b: dict, artifacts_a: Path, artifacts_b: Path,
                  heads: dict, states: dict, includes: dict, records: dict | None = None) -> tuple[dict, bytes, bytes]:
    """One anchor's figures from its head, state and tail units, the state's bytes and the tail deck.

    The state must end at the splice; the tail deck must be the one the
    generator writes from that state, so the tail restarted where the head
    stopped.  The head's and tail's envelopes cover the two halves of the
    record and their means are weighted by their durations.  The captures
    are joined as rows (``pcm_eval.splice_rows``) and graded from them
    (``capture_figures_rows``), without the joined text ``pcm_eval.splice``
    writes.
    """
    section, temperature_c = next((a[1], a[2]) for a in pcm_capture.ANCHORS if a[0] == anchor_id)
    units_a = {u.get("id"): u for u in round_a.get("units") or []}
    units_b = {u.get("id"): u for u in round_b.get("units") or []}
    t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
    state_unit, head_unit, tail_unit = units_a.get(f"{anchor_id}_state"), units_a.get(f"{anchor_id}_head"), units_b.get(f"{anchor_id}_tail")
    if state_unit is None or head_unit is None or tail_unit is None:
        raise ValueError("missing unit " + ", ".join(n for n, u in (("state", state_unit), ("head", head_unit), ("tail", tail_unit)) if u is None))
    data, _ = unit_evidence(state_unit, f"{anchor_id}_state", states[anchor_id], includes, artifacts_a, pcm_capture.STATE_FILE, records)
    t, ic = pcm_capture.read_state(data)
    if abs(t - t_a) > 1e-15:
        raise ValueError(f"state ends at {t} s (requires {t_a} s, the splice)")
    head, head_stdout = capture_rows(head_unit, f"{anchor_id}_head", heads[anchor_id], includes, artifacts_a, records)
    head_meas = measurements(head_stdout)
    head_stop = instant_s(pcm_capture.FIRST_SAMPLE + pcm_capture.HEAD_CLOCKS)  # the splice: one sample past the head's last decision
    if not reached(head_meas["capture_end_s"], pcm_capture.FIRST_SAMPLE + pcm_capture.HEAD_CLOCKS):
        raise ValueError(f"head capture_end_s={head_meas['capture_end_s']} (requires {head_stop} s)")
    tail_deck = pcm_capture.tail_deck(section, temperature_c, vdd, pcm_capture.HEAD_CLOCKS, pcm_capture.CLOCKS, ic).encode()
    tail, tail_stdout = capture_rows(tail_unit, f"{anchor_id}_tail", tail_deck, includes, artifacts_b, records)
    tail_meas = measurements(tail_stdout)
    tail_stop = instant_s(pcm_capture.CLOCKS - 1 - pcm_capture.HEAD_CLOCKS)  # the tail counts its time from the splice
    if not reached(tail_meas["capture_end_s"], pcm_capture.CLOCKS - 1 - pcm_capture.HEAD_CLOCKS):
        raise ValueError(f"tail capture_end_s={tail_meas['capture_end_s']} (requires {tail_stop} s)")
    out = pcm_eval.capture_figures_rows(pcm_eval.splice_rows(head, tail, steps=pcm_capture.CAPTURE_STEPS),
                                        vdd, pcm_capture.RESET_S, pcm_capture.RECORD_WORDS, steps=pcm_capture.CAPTURE_STEPS)
    if out["clocks"] != pcm_capture.CLOCKS:
        raise ValueError(f"{out['clocks']} post-reset clocks (requires {pcm_capture.CLOCKS})")
    weight_a, weight_b = t_a - pcm_capture.RESET_S, pcm_capture.stop_s(pcm_capture.CLOCKS) - t_a
    for name in ("x1_max", "x2_max"):
        out[name] = max(head_meas[name], tail_meas[name])
    for name in ("x1_min", "x2_min"):
        out[name] = min(head_meas[name], tail_meas[name])
    out["idd_avg"] = (head_meas["idd_avg"] * weight_a + tail_meas["idd_avg"] * weight_b) / (weight_a + weight_b)
    return out, data, tail_deck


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


def main(report_path: str, artifacts_dir: str | None = None, records: Path | None = None,
          round_a_path: str | None = None) -> int:
    """Write the record under ``sim/modulator/records`` (or ``records``) and return its verdict.

    With ``round_a_path`` the capture spans two jobs: ``report_path`` is round
    B's report and ``round_a_path`` round A's.
    """
    payload, report = read_report(report_path)
    if report.get("mode") != "decks":
        raise SystemExit("not a deck-list report")
    artifacts = Path(artifacts_dir) if artifacts_dir else payload.parent
    points, incomplete, problems, states, unit_records = {}, {}, [], {}, {}
    if round_a_path is None:
        request_data, decks, includes = committed()
        units = {u.get("id"): u for u in report.get("units") or []}
        for anchor_id, _, _, vdd, _ in pcm_capture.ANCHORS:
            unit = units.get(anchor_id)
            if unit is None:
                problems.append(f"missing unit {anchor_id}")
                continue
            try:
                points[anchor_id] = grade(unit, decks[anchor_id], includes, artifacts, vdd, unit_records)
            except ValueError as exc:
                incomplete[anchor_id] = str(exc)
                problems.append(f"{anchor_id}: incomplete: {exc}")
        archived = dict(report, unit_records=unit_records)
        deck_lines = [f"- `sim/modulator/testbench/{a[4]}` sha256 `{sha(decks[a[0]])}`"
                      + ("" if a[0] in points else " (not graded)") for a in pcm_capture.ANCHORS]
        grading_line = f"- Grading request `sim/modulator/testbench/pcm_capture.request.json` sha256 `{sha(request_data)}`"
    else:
        payload_a, report_a = read_report(round_a_path)
        if report_a.get("mode") != "decks":
            raise SystemExit("round A is not a deck-list report")
        request_a, heads, state_decks = committed_two_job()
        request_b = pcm_capture.ROUND_B.read_bytes()
        if json.loads(text(request_b)) != pcm_capture.request_b():
            raise SystemExit(f"{pcm_capture.ROUND_B.relative_to(ROOT)} is not what sim/modulator/pcm_capture.py writes; run it with --tail")
        includes = {"sd_mod.spice": sha(pcm_capture.SD_MOD.read_bytes()),
                    "sd_mod_ideal_clk.spice": sha((pcm_capture.BENCH / "sd_mod_ideal_clk.spice").read_bytes())}
        tails = {}
        for anchor_id, _, _, vdd, _ in pcm_capture.ANCHORS:
            try:
                points[anchor_id], states[anchor_id], tails[anchor_id] = grade_two_job(
                    anchor_id, vdd, report_a, report, payload_a.parent, artifacts, heads, state_decks, includes, unit_records)
                on_disk = pcm_capture.BENCH / pcm_capture.segment_name(anchor_id, "tail")
                if not on_disk.exists() or on_disk.read_bytes() != tails[anchor_id]:
                    raise SystemExit(f"{on_disk.relative_to(ROOT)} is not the tail deck the state writes; run pcm_capture.py --tail")
            except ValueError as exc:
                incomplete[anchor_id] = str(exc)
                problems.append(f"{anchor_id}: incomplete: {exc}")
        archived = {"round_a": report_a, "round_b": report, "states_hex": {a: d.hex() for a, d in sorted(states.items())},
                    "unit_records": unit_records}
        deck_lines = []
        for a in pcm_capture.ANCHORS:
            for part, deck in (("head", heads[a[0]]), ("state", state_decks[a[0]]), ("tail", tails.get(a[0]))):
                name = f"`sim/modulator/testbench/{pcm_capture.segment_name(a[0], part)}`"
                deck_lines.append(f"- {name} sha256 `{sha(deck)}`" if deck is not None else f"- {name} (not written: no state)")
        grading_line = (f"- Grading requests `sim/modulator/testbench/pcm_capture_a.request.json` sha256 `{sha(request_a)}`; "
                        f"`sim/modulator/testbench/pcm_capture_b.request.json` sha256 `{sha(request_b)}`")
    if unit_records:
        unit_line = ("- **Unit records**: the report carries no content hashes for a unit the client collected from the fleet, so each "
                     "unit's are those of the completion record `klt sim`'s worker wrote beside its outputs when it completed "
                     f"(`<unit>/{UNIT_RECORD}`, in the archive), checked to be that unit's: "
                     + "; ".join(f"`{n}` {UNIT_RECORD} sha256 `{sha(json.dumps(r, sort_keys=True).encode())}`, "
                                 + ", ".join(f"`{o}` `{d}`" for o, d in sorted(r["output_sha256"].items()))
                                 for n, r in sorted(unit_records.items())))
    else:
        unit_line = "- **Unit records**: the report carries each graded unit's content hashes itself; no completion record was read"
    anchors = {a[0]: a for a in pcm_capture.ANCHORS}

    status = "PASS" if not problems else "FAIL"
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    rid = f"{stamp}-{head}-pcm_capture"
    out = Path(records) if records else ROOT / "sim" / "modulator" / "records"
    out.mkdir(parents=True, exist_ok=True)
    env = report.get("environment", {})
    prov = report.get("provenance", {})
    jobs, shards = shard_view(env)
    if round_a_path is not None:
        jobs_a, shards_a = shard_view(report_a.get("environment", {}))
        shards += shards_a
    pdk_cmp = per_shard(shards, lambda w: (w.get("pdk_stamp_comparison") or {}).get("status") or "n/a") if shards else None
    compared = [w for w in shards if w.get("engine_build_comparison")]
    build = (per_shard(compared, lambda w: f"banner {w['engine_build_comparison'].get('status')}, "
                f"binary {w['engine_build_comparison'].get('digest')}") if compared else "")
    pdk_version = ((prov.get("pdk") or {}).get("version")  # a corner report's provenance, else the fleet worker's stamp
                   or (per_shard(shards, lambda w: (w.get("pdk") or {}).get("stamp_text") or "n/a") if shards else None) or "n/a")

    def client_klt(environment: dict) -> str:
        """The klt version of the client that submitted a report's job(s)."""
        remote = environment.get("remote") or {}
        versions = {e.get("client_klt_version") for e in ([*(remote.get("fleet") or []), remote]) if e}
        return "; ".join(sorted(v for v in versions if v))

    envs = [env] + ([report_a.get("environment", {})] if round_a_path is not None else [])
    client = "; ".join(sorted({v for e in envs if (v := client_klt(e))}))
    worker_klt = prov.get("klt_version") or env.get("klt_version")
    klt_line = f"klt `{worker_klt}`" + (f" on the worker, `{client}` on the client" if client and client != worker_klt else "")
    stop_ms = pcm_capture.stop_s(pcm_capture.CLOCKS) * 1e3
    if round_a_path is None:
        job_line = "- **Batch job**: " + ", ".join(f"`{j}`" for j in jobs) if jobs else "- **Batch job**: none (run locally)"
        transient = (f"- **Analog transient**: {pcm_capture.CLOCKS} post-reset clocks, {stop_ms:.7f} ms at the 5 ns largest step; "
                     "one settled decision and one held comparator input per clock leave the simulator")
    else:
        job_line = (f"- **Batch jobs**: round A " + ", ".join(f"`{j}`" for j in jobs_a) + "; round B "
                    + ", ".join(f"`{j}`" for j in jobs))
        transient = (f"- **Analog transient**: {pcm_capture.CLOCKS} post-reset clocks, {stop_ms:.7f} ms at the 5 ns largest step, "
                     f"in two jobs: a head deck to the splice {pcm_capture.ns(pcm_capture.t_a(pcm_capture.HEAD_CLOCKS))} and a tail "
                     "deck restarted from every node voltage there (`.ic` with `uic`; the state deck's last point, in the archive as hex); "
                     "one settled decision and one held comparator input per clock leave the simulator")
    lines = [
        f"# pcm_capture anchor-points record {rid}", "",
        "- **Verdict**: " + (f"{status} ({len(points)}/{len(anchors)} anchors graded, {len(incomplete)} incomplete, "
                             f"{len(problems)} run problems)"),
        "- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist (`sd_mod_fast`, ideal phases)",
        f"- **PDK**: gf180mcuD, `{json.dumps(pdk_version)}`"
        + (f" (worker stamp vs client: {pdk_cmp})" if pdk_cmp else ""),
        f"- **Simulator**: ngspice {env.get('engine_version')} on the {env.get('engine_host')} host"
        + (f" (worker build vs client: {build})" if build else "")
        + f"; {klt_line}",
        job_line,
        f"- **Stimulus**: 1 kHz differential sine at -3 dBFS ({pcm_capture.PEAK_V:.4f} V peak per side about VCM; "
        "0 dBFS is the 2.0 V reference span), rising zero crossing at the reset release; "
        "`mimcap_typical` at typical/27C/3.30V, ss/125C/2.97V and ff/-40C/3.63V",
        transient,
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
        "- **Noise budget terms** (125 C input-referred, DR-0001 section 3): "
        + "; ".join(f"`{name}` {v:.4g} V^2 ({math.sqrt(v) * 1e6:.1f} uV rms; {basis})"
                    for name, (v, basis) in noise_budget.terms().items())
        + f"; RSS {noise_budget.total_v2():.4g} V^2 ({math.sqrt(noise_budget.total_v2()) * 1e6:.1f} uV rms). "
        "The three allocation rows are not extracted, and the last row may overlap the simulated residual",
        "- **Limits**: none applied. The SNDR, ENOB, SFDR and dynamic-range rows of the spec are proposed; "
        "completeness requires the capture's end and clock count",
        *(deck_lines),
        f"- `sim/modulator/testbench/sd_mod.spice` -> `design/netlist/sd_mod.spice` sha256 `{includes['sd_mod.spice']}`",
        f"- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `{includes['sd_mod_ideal_clk.spice']}`",
        grading_line,
        unit_line,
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
    write_record(out, rid, lines, archived)
    print(f"{status}: sim/modulator/records/{rid}.md")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", help="klt deck-list report JSON or archived .report.json.gz")
    parser.add_argument("--artifacts", type=Path, help="the run's artifacts directory (-o), when the report is elsewhere")
    parser.add_argument("--round-a", metavar="REPORT", help="round A's report, when the capture spans two jobs")
    args = parser.parse_args()
    sys.exit(main(args.report, str(args.artifacts) if args.artifacts else None, None, args.round_a))
