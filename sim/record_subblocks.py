#!/usr/bin/env python3
"""Turn a finished ``klt sim`` report for a sub-block bench into a record.

Usage (from the repository root, numpy not needed):

    klt sim sim/<dir>/testbench/<bench>.request.json --wait-for-capacity 600 \\
        --portable-paths -o <scratch> --report-out <scratch>/report.json
    python3 sim/record_subblocks.py <bench> <scratch>/report.json

``<bench>`` is ``clkgen``, ``comparator``, ``comparator_trip``, ``ota_ac``,
``ota_slew``, ``ota_range``, ``ota_settle``, ``ota_settle_mimff``,
``ota_settle_mimss``, ``dac_sign``, ``equiv_dc``, ``equiv_tone``,
``equiv_dc_fine``, ``equiv_tone_half``, ``equiv_tone_half_neg``, ``swing_tone``,
``swing_decision``, ``swing_peak_pos``, ``swing_peak_neg``, ``swing_dc_pos``,
``swing_dc_neg``, ``ref_swing_tone``, ``ref_swing_dc_p08`` or ``ref_swing_dc_n08``;
the ``ota_*`` benches live under ``sim/ota`` and the rest under
``sim/modulator``.  The two ``_mim*`` requests run the ``ota_settle`` deck at
the other two MIM corners (spec row 1.4).  ``dac_sign`` is a single nominal
point and the ``equiv_*`` benches three anchor points, not a PVT grid; the
``swing_*`` benches are the 45 PVT points at each of the three MIM sections,
``swing_tone`` and ``swing_decision`` on the row 2.9 drive from a rising zero
crossing, ``swing_peak_pos`` and ``swing_peak_neg`` from its two peaks, and
the ``swing_dc_*`` benches on DC differential input: ``swing_dc_pos`` and
``swing_dc_neg`` at its two endpoints (+1.6 V and -1.6 V), ``swing_dc_zero``
at zero input and ``swing_dc_p08`` and ``swing_dc_n08`` halfway from zero to
each endpoint.  The decks of the last eight also compare the latch
threshold with the sign of the deck's own ``x2`` in the hold window of each
clock.
``equiv_tone_half`` and ``equiv_tone_half_neg`` grade the first 2048 clocks of
the row 2.9 drive from a decimated waveform, the tone from a rising and from a
falling zero crossing, and refuse a capture the worker did not decimate as its
request asks.
``swing_tone`` uses the newest ``ota_range.report.json.gz`` by default;
pass ``--range-report PATH`` to replay a specific range characterization.
A report from a reduced copy of the bench's request (for example, the
``swing_dc_n08_anchors.request.json`` three-anchor run) is recorded with
``--request PATH``. The run request may differ in ``corners`` and ``batch``
only. Every reported corner must belong to the run request, including
incomplete corners. The record pins both files, lists the model sections from
the run request, and grades the captured points against the bench's full grid.
Use ``--supersedes NOTE`` to name a prior record and explain a correction.
Writes, without overwriting, ``sim/<dir>/records/<id>-<bench>.md``
and ``<id>-<bench>.report.json.gz``.  A grid with a missing point, an errored
point or a missed limit is recorded as such and the script exits 1.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import io
import json
import math
import re
import subprocess
import sys
from functools import partial
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim" / "analysis"))
import clkgen_eval  # noqa: E402
import comparator_eval  # noqa: E402
import dac_sign_eval  # noqa: E402
import equiv_eval  # noqa: E402
import range_eval  # noqa: E402
import settling_eval  # noqa: E402
import swing_eval  # noqa: E402

MOS_SECTIONS = ("typical", "ff", "ss", "fs", "sf")
GRID = [(p, t, v) for p in MOS_SECTIONS
        for t in (-40, 27, 125) for v in (2.97, 3.3, 3.63)]
# The two original comparator_trip records share one archived report. Its
# paired grading request is recorded in 20261226-174813-d0a894f-comparator_trip.md.
# These canonical JSON digests pin that pair because it predates deck capture.
LEGACY_TRIP_REPORT = "607531ac967ee73624a8c67e84db73388b424e919158c6336852de0cd13b37d8"
LEGACY_TRIP_ACQUISITION = "ea0f829655bd3b254b16fc24e8bf70af6fd001062ab47cbd5f9b49211d37a1fe"
ANCHORS = [("typical", 27, 3.3), ("ss", 125, 2.97), ("ff", -40, 3.63)]
MIM = (("mimcap_typical", ""), ("mimcap_ff", "_mimff"), ("mimcap_ss", "_mimss"))
SWING_GRID = [(p + suffix, t, v) for p in MOS_SECTIONS
              for _, suffix in MIM for t in (-40, 27, 125) for v in (2.97, 3.3, 3.63)]
# the row 2.9 drive from reset at each of its three start phases (spec row 2.9, its B check):
# a rising zero crossing, the positive peak and the negative peak. ``swing_tone`` is the
# rising zero crossing without the decision probe; the other decks carry it.
SWING_DRIVES = {"swing_tone": "from a rising zero crossing",
                "swing_decision": "from a rising zero crossing",
                "swing_peak_pos": "at the positive peak (+1.6 V differential, phase 90 deg)",
                "swing_peak_neg": "at the negative peak (-1.6 V differential, phase 270 deg)"}
# the B check's DC levels run from -0.8 to +0.8 V_REF; the behavioral loop's swing rises
# toward both ends, so the transistor-level DC decks start at the two endpoints (volts),
# at zero input and at the level halfway from zero to each endpoint. They take the grid
# and the probe of the drives above and their record's wording from this.
SWING_DC = {"swing_dc_pos": 1.6, "swing_dc_neg": -1.6, "swing_dc_zero": 0.0,
            "swing_dc_p08": 0.8, "swing_dc_n08": -0.8}
SWING_DC_ENDPOINT_V = 1.6  # the row 2.7 endpoint, -2 dBFS: the last level of the B check's sweep
SWING_DRIVES = {**SWING_DRIVES, **dict.fromkeys(SWING_DC)}
SWING_DECISION = frozenset(SWING_DRIVES) - {"swing_tone"}
# the reference loop (``sd_mod``) on three of those drives over the first REF_CLOCKS clocks from
# reset, at the points where the reduced deck's verdict is open. A fraction over the limit in
# part of a capture is over it in all of it; a fraction within it says nothing. The grid of
# such a record is its request's own units, not the 135-point grid.
REF_WINDOW = {"ref_swing_tone": "swing_tone", "ref_swing_dc_p08": "swing_dc_p08",
              "ref_swing_dc_p08_512": "swing_dc_p08", "ref_swing_dc_n08": "swing_dc_n08"}
REF_CLOCKS = 2048
# a shorter window of the same deck, for a single-point probe: it too can only show a miss
REF_SHORT_CLOCKS = {"ref_swing_dc_p08_512": 512}
GRIDS = {"dac_sign": [("typical", 27, 3.3)], "equiv_dc": ANCHORS, "equiv_tone": ANCHORS,
         "equiv_dc_fine": ANCHORS, "equiv_tone_half": ANCHORS, "equiv_tone_half_neg": ANCHORS,
         **{bench: SWING_GRID for bench in SWING_DRIVES}}
# the half-wave benches run the row 2.9 tone from reset at each of its zero crossings
# (``equiv_tone.spice`` rising, ``equiv_tone_neg.spice`` falling), so each half-wave of
# the drive is once the first: the loop starts from its reset state in both
HALF_WAVE_START = {"equiv_tone_half": "rising", "equiv_tone_half_neg": "falling"}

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
# the ideal-phase deck against sd_mod from reset (sim/analysis/equiv_eval.py):
# the settled-state limit is 1 mV (0.14 % of the smallest per-node range on the
# grid). The first split may occur within the trip region. Every decision on
# each deck must agree with its own x2 outside that region. Both per-node and
# differential envelopes may differ by 5 % of the reference.
def equiv_figures(clocks):
    """The equivalence figures for a bench that captures ``clocks`` after reset."""
    return [("clocks", "", 1, clocks, clocks),
            ("matched_clocks", "", 1, None, None),
            ("x1_diff_max_v", "mV", 1e3, None, 1e-3), ("x2_diff_max_v", "mV", 1e3, None, 1e-3),
            ("decision_mismatches", "", 1, None, None),
            ("ref_unresolved", "", 1, None, 0), ("fast_unresolved", "", 1, None, 0),
            ("ref_decision_errors", "", 1, None, 0), ("fast_decision_errors", "", 1, None, 0),
            ("first_mismatch_abs_x2_v", "mV", 1e3, None, equiv_eval.TRIP_V),
            # the reference loop's decision error by the decision before it, and its strobe timing
            ("ref_error_max_abs_x2_v", "mV", 1e3, None, None), ("ref_error_repeats", "", 1, None, None),
            ("ref_error_reversals", "", 1, None, None), ("ref_error_unclassified", "", 1, None, None),
            ("ref_reversal_min_abs_x2_v", "mV", 1e3, None, None),
            ("strobe_lag_min_s", "ns", 1e9, None, None), ("strobe_lag_max_s", "ns", 1e9, None, None),
            # the reference's errors against x2 sampled about its strobe's crossing, the
            # input's motion there and each deck's comparator input common mode
            ] + [(f"ref_errors_at_{equiv_eval.offset_label(d)}", "", 1, None, None)
                 for d in equiv_eval.STROBE_OFFSETS_S] + [
            ("ref_x2_move_max_v", "mV", 1e3, None, None), ("fast_x2_move_max_v", "mV", 1e3, None, None),
            ("ref_x2_cm_min_v", "V", 1, None, None), ("ref_x2_cm_max_v", "V", 1, None, None),
            ("fast_x2_cm_min_v", "V", 1, None, None), ("fast_x2_cm_max_v", "V", 1, None, None),
            ("ref_tail_before_min_v", "V", 1, None, None), ("ref_tail_before_max_v", "V", 1, None, None),
            ("fast_tail_before_min_v", "V", 1, None, None), ("fast_tail_before_max_v", "V", 1, None, None)] + [
        (f"{n}_envelope_diff_v", "mV", 1e3, None, None) for n in equiv_eval.ENVELOPES] + [
        (f"{n}_envelope_diff_frac", "", 1, None, 0.05) for n in equiv_eval.ENVELOPES]


EQUIV = equiv_figures(equiv_eval.BENCH_CLOCKS)
EQUIV_HALF = equiv_figures(equiv_eval.HALF_WAVE_CLOCKS)
# comparator trip region (sim/analysis/comparator_eval.py): the offset and
# hysteresis targets are those of the ``comparator`` bench, applied to the
# intervals its brackets bound; a decision may disagree with the sign of its
# input by at most that offset.  Neither is a ratified spec row.
# None when outside the tested levels, ambiguous or invalid; ``open_sides``,
# ``transitions``, ``prior_failures`` and ``unresolved`` carry the limits
TRIP_OPTIONAL = frozenset(
    [f"{d}_{k}_{side}_v" for d in comparator_eval.DUTS for k in ("up", "dn")
     for side in ("hold", "reverse", "last_change")]
    + [f"{d}_{k}_{b}_v" for d in comparator_eval.DUTS for k in ("offset", "hysteresis") for b in ("lo", "hi")])
# figures that are None when a capture holds nothing to take them from
OPTIONAL = TRIP_OPTIONAL | {"ref_reversal_min_abs_x2_v"}
TRIP = [(f"{d}_{k}_{side}_v", "mV", 1e3, None, None) for d in comparator_eval.DUTS
        for k in ("up", "dn") for side in ("hold", "reverse", "last_change")] + [
    (f"{d}_{k}_transitions", "", 1, None, 1) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_{k}_unresolved", "", 1, None, 0) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_{k}_prior_failures", "", 1, 0, 0) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_{k}_trip_error_max_v", "mV", 1e3, None, 1e-3) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_{k}_repeat_error_max_v", "mV", 1e3, None, 1e-3) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_{k}_repeat_reverts", "", 1, None, None) for d in comparator_eval.DUTS for k in ("up", "dn")] + [
    (f"{d}_offset_lo_v", "mV", 1e3, -1e-3, None) for d in comparator_eval.DUTS] + [
    (f"{d}_offset_hi_v", "mV", 1e3, None, 1e-3) for d in comparator_eval.DUTS] + [
    (f"{d}_hysteresis_lo_v", "mV", 1e3, -1e-3, None) for d in comparator_eval.DUTS] + [
    (f"{d}_hysteresis_hi_v", "mV", 1e3, None, 1e-3) for d in comparator_eval.DUTS] + [
    (f"{d}_open_sides", "", 1, None, 0) for d in comparator_eval.DUTS] + [
    ("strobe_a_rise_s", "ns", 1e9, None, None), ("strobe_b_lag_s", "ns", 1e9, None, None),
    ("strobe_b_rise_s", "ns", 1e9, None, None), ("strobe_b_high_s", "ns", 1e9, None, None)]
# spec row 2.9: both fractions are 70 %; the range comes from the ota_range record
SWING = [(f"{n}_{k}_v", "V", 1, None, None) for n in swing_eval.NODES for k in ("min", "max")] + [
    (f"{n}_range_frac", "", 1, None, swing_eval.LIMIT) for n in swing_eval.NODES] + [
    (f"{k}_min_v", "V", 1, None, None) for k in swing_eval.INTEGRATORS] + [
    (f"{k}_max_v", "V", 1, None, None) for k in swing_eval.INTEGRATORS] + [
    (f"{k}_vdd_frac", "", 1, None, swing_eval.LIMIT) for k in swing_eval.INTEGRATORS] + [
    ("idd_avg", "mA", 1e3, None, None), ("capture_end_s", "ms", 1e3, None, None)]
# The probe measures the maximum windowed threshold disagreement and its product with |x2|.
# A disagreement on a window edge can give a fractional flag.
DECISION_FLAG = "decision_error_flag"
DECISION_AMPLITUDE = "decision_error_max_abs_x2_v"
DECISION = [(DECISION_FLAG, "", 1, None, 0), (DECISION_AMPLITUDE, "mV", 1e3, None, None)]
# benches whose figures come from the waveform: (reduction, figures)
WAVEFORM = {"clkgen": (clkgen_eval.evaluate, CLKGEN),
            "ota_settle": (settling_eval.evaluate, SETTLE),
            "ota_settle_mimff": (settling_eval.evaluate, SETTLE),
            "ota_settle_mimss": (settling_eval.evaluate, SETTLE),
            "dac_sign": (dac_sign_eval.evaluate, DAC_SIGN),
            "equiv_dc": (equiv_eval.evaluate, EQUIV),
            "equiv_tone": (equiv_eval.evaluate, EQUIV),
            "equiv_dc_fine": (equiv_eval.evaluate, EQUIV),
            # the half-wave benches grade 2048 clocks from a decimated waveform
            "equiv_tone_half": (partial(equiv_eval.evaluate, clocks=equiv_eval.HALF_WAVE_CLOCKS), EQUIV_HALF),
            "equiv_tone_half_neg": (partial(equiv_eval.evaluate, clocks=equiv_eval.HALF_WAVE_CLOCKS), EQUIV_HALF)}
# benches reduced from their own per-corner measurement values
VALUES = {"ota_range": (range_eval.evaluate, RANGE), "comparator_trip": (comparator_eval.evaluate, TRIP)}
VALUES_SWING = {bench: (None, SWING + (DECISION if bench in SWING_DECISION else [])) for bench in SWING_DRIVES}
VALUES_SWING.update({bench: (None, SWING + DECISION) for bench in REF_WINDOW})
# reduced in main: a swing point needs vdd and the linear range too
REDUCTIONS = {**WAVEFORM, **VALUES, **VALUES_SWING}


def text(data: bytes) -> str:
    """Bytes already read, decoded as ``Path.read_text`` decodes a file: locale
    encoding and universal newlines, with any BOM left in place."""
    return io.TextIOWrapper(io.BytesIO(data)).read()


def includes(deck: Path, data: bytes) -> list:
    """The committed netlists a bench deck pulls in (not the PDK's ``$PDK_ROOT``),
    from the deck's bytes ``data``."""
    return [(deck.parent / m).resolve() for m in
            re.findall(r'^\.include "([^$"][^"]*)"', text(data), re.M)]


def bench_inputs(request_path, request_data, report):
    """Verify the deck and local includes of the request whose bytes are ``request_data``
    against klt's hashes and return the request with them."""
    request = json.loads(text(request_data))
    deck = request_path.parent / request["netlist"]
    relative = deck.relative_to(ROOT).as_posix()
    reported = report.get("netlist") or {}
    if reported.get("scope") != "repo" or reported.get("path") != relative:
        raise SystemExit(f"report netlist {reported} does not identify {relative}")

    netlists = {}
    pending = [deck]
    while pending:
        path = pending.pop()
        if path not in netlists:
            data = path.read_bytes()
            netlists[path] = data
            pending.extend(includes(path, data))
    env = report.get("environment", {})
    closure = {entry["path"]: entry.get("sha256") for entry in env.get("netlist_closure", [])
               if entry.get("scope") == "repo"}
    actual = {path.relative_to(ROOT).as_posix(): sha(data) for path, data in netlists.items()}
    source = report.get("provenance", {}).get("input", {}).get("content_hash")
    if (env.get("netlist_sha256", actual[relative]) != actual[relative]
            or (source is not None and source != "sha256:" + actual[relative])):
        raise SystemExit(f"reported netlist hash differs from {relative}")
    if actual != closure:
        different = sorted({name for name, _ in actual.items() ^ closure.items()})
        raise SystemExit("reported netlist closure differs from checkout: " + ", ".join(different))
    return request, request_data, netlists


# the keys a reduced copy of a bench's request may change: which points run and how they are sharded
RUN_KEYS = frozenset(["corners", "batch"])


def graded_request(run_request: Path | None, grading_path: Path) -> tuple[Path, bytes, bytes]:
    """``(request path, its bytes, grading request bytes)`` for a run from ``run_request``.

    A run request sits beside the bench's grading request and may differ from it in
    ``corners`` and ``batch`` only: every other key must be equal, so the deck, the
    measurements and the limits that grade its report are the bench's.  The grading
    bytes are empty when the run request is the bench's own.  Each file is read once.
    """
    run_request = run_request.resolve() if run_request is not None else None
    if run_request is None or run_request == grading_path.resolve():
        return grading_path, grading_path.read_bytes(), b""

    def strip(request):
        return {k: v for k, v in request.items() if k not in RUN_KEYS}

    if run_request.parent != grading_path.resolve().parent:
        raise SystemExit(f"run request {run_request} is not beside {grading_path}")
    request_data, grading_data = run_request.read_bytes(), grading_path.read_bytes()
    if strip(json.loads(text(request_data))) != strip(json.loads(text(grading_data))):
        raise SystemExit(f"run request {run_request} differs from {grading_path} beyond {sorted(RUN_KEYS)}")
    return run_request, request_data, grading_data


def process_name(process):
    return process["name"] if isinstance(process, dict) else process


def point_key(corner):
    return process_name(corner["process"]), corner["temperature_c"], corner["supply_v"]["vdd"]


def requested_points(request):
    """Expand a run's explicit units or Cartesian grid into the recorder's PVT keys."""
    corners = request["corners"]
    if "units" in corners:
        return {point_key(unit) for unit in corners["units"]}
    processes = map(process_name, corners["process"])
    return set(product(processes, corners["temperature_c"], corners["supply_v"]["vdd"]))


def measurement_specs(request):
    """klt names step-local measurements as <step>.<name> in each corner."""
    specs = {m["name"]: m for m in request["measurements"]}
    for step in request.get("analysis_steps", []):
        specs.update({f"{step['name']}.{m['name']}": m for m in step["measurements"]})
    return specs


def corner_measurements(corner, specs, *, regrade_limits=False):
    """Read required measurements in their declared units and apply the grading limits."""
    rows = corner.get("measurements", [])
    measured = {m["name"]: m for m in rows}
    if len(rows) != len(measured):
        raise ValueError("duplicate measurement")
    accepted_statuses = ("pass", "fail") if regrade_limits else ("pass",)
    values, fails = {}, []
    for name, spec in specs.items():
        m = measured.get(name)
        if m is None or m.get("unit") != spec["unit"]:
            raise ValueError(f"expected {name} in {spec['unit']}")
        value = m.get("value")
        if value is not None and (type(value) not in (float, int) or not math.isfinite(value)):
            raise ValueError(f"invalid {name} value")
        limits = spec.get("limits", {})
        missed_limit = value is not None and (("min" in limits and value < limits["min"])
                                              or ("max" in limits and value > limits["max"]))
        status = m.get("status")
        if name in (DECISION_FLAG, DECISION_AMPLITUDE):
            # klt reports a positive flag as a limit failure. Both maxima must still be measured.
            if value is None or value < 0 or (status != "pass" and not (status == "fail" and missed_limit)):
                raise ValueError(f"invalid {name} (status={status}, value={value})")
        values[name] = value
        if status not in accepted_statuses or value is None or missed_limit:
            fails.append(name)
    return values, fails


def linear_ranges(path: Path | None) -> tuple[dict, str, str]:
    """Per-point node ranges, filename and digest from the same compressed OTA report.

    The range bench instantiates no MIM capacitor, so one range per PVT point
    serves every MIM section; both integrators use the same ``sd_ota``.
    """
    if path is None:
        records = (ROOT / "sim" / "ota" / "records").glob("*-ota_range.report.json.gz")
        path = max(records, default=None)
        if path is None:
            raise SystemExit("no ota_range record: the swing fractions need the linear range")
    data = path.read_bytes()
    report = json.loads(gzip.decompress(data))
    request_path = ROOT / "sim" / "ota" / "testbench" / "ota_range.request.json"
    request, _, _ = bench_inputs(request_path, request_path.read_bytes(), report)
    specs = measurement_specs(request)
    out = {}
    for c in report["corners"]:
        values, _ = corner_measurements(c, specs)
        node_range = range_eval.evaluate(values)["node_range_v"]
        out[point_key(c)] = dict.fromkeys(swing_eval.NODES, node_range)
    return out, path.name, sha(data)


def swing_figures(values, vdd, linear_range_v):
    """``swing_eval.from_extrema`` over one corner's ``.meas`` extrema."""
    extrema = {s: (values.get(f"{s}_min"), values.get(f"{s}_max"))
               for s in swing_eval.NODES + swing_eval.INTEGRATORS}
    out = swing_eval.from_extrema(extrema, vdd, linear_range_v)
    out["idd_avg"] = values.get("idd_avg")
    return out


def requested_corner_sections(request: dict):
    """Yield each process definition with the section names it selects."""
    corners = request.get("corners") or {}
    processes = ([unit.get("process") for unit in corners["units"]]
                 if "units" in corners else corners.get("process") or [None])
    for process in processes:
        sections = [process] if isinstance(process, str) else (process or {}).get("sections", [])
        yield process, [section["section"] if isinstance(section, dict) else section for section in sections]


def mim_sections(request: dict) -> list:
    """The MIM library sections a request selects, over all its process corners.

    Both corner forms are read: ``corners.process`` and the explicit
    ``corners.units`` list.  Raises ``ValueError`` if any corner selects none,
    where the library default would apply silently; call it only for a bench
    that instantiates a MIM.
    """
    found = set()
    for process, sections in requested_corner_sections(request):
        mim = [s for s in sections if s.startswith("mimcap_")]
        if not mim:
            raise ValueError(f"MIM instantiated, no mimcap_* section at corner {process}")
        found.update(mim)
    return sorted(found)


def sha(data: bytes) -> str:
    """The digest of bytes already read: a record digests what it used, never a second read."""
    return hashlib.sha256(data).hexdigest()


def verify_trip_acquisition(report, payload, request):
    """Bind numeric trip observations to the cards in their generated corner decks."""
    acquisition = {
        "analysis": request["analysis"],
        "measurements": [{key: m[key] for key in ("name", "unit", "spice")} for m in request["measurements"]],
    }
    if "comparator_trip_acquisition" in report:
        if report["comparator_trip_acquisition"] != acquisition:
            raise SystemExit("archived comparator_trip acquisition differs from the grading request")
        return "verified against generated corner decks when archived"
    if sha(json.dumps(report, sort_keys=True).encode()) == LEGACY_TRIP_REPORT:
        if sha(json.dumps(acquisition, sort_keys=True).encode()) != LEGACY_TRIP_ACQUISITION:
            raise SystemExit("legacy comparator_trip acquisition differs from the grading request")
        return "matched to the original request by the pinned legacy report and acquisition digests"

    expected_cards = [m["spice"] for m in acquisition["measurements"]]
    analysis = acquisition["analysis"]
    expected_tran = f"{analysis['kind']} {analysis['args']}"
    for corner in report["corners"]:
        if all(m.get("value") is None for m in corner.get("measurements", [])):
            continue
        path = (corner.get("artifacts") or {}).get("deck")
        if not path:
            raise SystemExit(f"{corner['corner_id']}: comparator_trip acquisition requires the generated corner deck")
        try:
            lines = [line.strip() for line in (payload.parent / path).read_text().splitlines()]
        except OSError as exc:
            raise SystemExit(f"{corner['corner_id']}: could not read the generated corner deck ({exc})") from exc
        cards = [line for line in lines if re.match(r"^\.(?:meas|measure)\s", line, re.I)]
        transients = [line for line in lines if re.match(r"^tran\s", line, re.I)]
        if cards != expected_cards or transients != [expected_tran]:
            raise SystemExit(f"{corner['corner_id']}: comparator_trip acquisition in the generated corner deck "
                             "differs from the grading request")
    report["comparator_trip_acquisition"] = acquisition
    return "verified against generated corner decks"


def shard_view(env):
    """``(job ids, worker environments)`` of a report.

    A split batch run reports one ``remote.fleet[]`` entry per shard, each with
    its own ``worker_environment``, and ``remote.job_ids``; a single job keeps
    them at the top of ``remote``.
    """
    remote = env.get("remote") or {}
    fleet = [entry for entry in (remote.get("fleet") or []) if entry]
    jobs = list(remote.get("job_ids") or [])
    workers_ = [(entry.get("worker_environment") or {}) for entry in fleet]
    if not jobs and remote.get("job_id"):
        jobs = [remote["job_id"]]
    if not workers_ and remote.get("worker_environment"):
        workers_ = [remote["worker_environment"]]
    return jobs, workers_


def per_shard(values, render):
    """``render(value)`` when every shard gives the same value, else each shard's own."""
    texts = [render(v) for v in values]
    if len(set(texts)) == 1:
        return texts[0]
    return "; ".join(f"shard {i}: {t}" for i, t in enumerate(texts))


def read_report(report_path) -> tuple[Path, dict]:
    """The klt sim report at ``report_path``, raw JSON or a ``.gz`` archive, and its path.

    A report that is an error envelope holds no evidence to record and is refused.
    """
    payload = Path(report_path)
    report = json.loads(gzip.decompress(payload.read_bytes()) if payload.suffix == ".gz" else payload.read_text())
    if report.get("error"):
        raise SystemExit(f"report is an error envelope: {report['error']}")
    return payload, report


def scrub(node):
    """Drop per-corner artifact pointers and reduce host paths to file names."""
    if isinstance(node, dict):
        return {k: scrub(v) for k, v in node.items() if k != "artifacts"}
    if isinstance(node, list):
        return [scrub(v) for v in node]
    if isinstance(node, str):
        return re.sub(r"(?:/home/|/Users/|/tmp/|/root/)[^\s'\":]*/", "<host>/", node)
    return node


def write_record(out: Path, rid: str, lines: list, report) -> None:
    """Create record ``rid`` under ``out``: its archived report, then its Markdown ``lines``.

    The archive ``<rid>.report.json.gz`` holds the scrubbed report as sorted
    JSON compressed with a zero timestamp, so one interpreter gives the same
    bytes for the same report.  Both files are created exclusively: an id already archived fails
    there with ``FileExistsError``, before the Markdown is touched.
    """
    raw = gzip.compress(json.dumps(scrub(report), sort_keys=True).encode(), mtime=0)
    with open(out / f"{rid}.report.json.gz", "xb") as fh:
        fh.write(raw)
    with open(out / f"{rid}.md", "x") as fh:
        fh.write("\n".join(lines) + "\n")


def main(block: str, report_path: str, range_report: Path | None = None, supersedes: str | None = None,
          run_request: Path | None = None) -> int:
    folder = {"dac_sign": "modulator", "equiv_dc": "modulator", "equiv_tone": "modulator",
              "equiv_dc_fine": "modulator", "equiv_tone_half": "modulator",
              "equiv_tone_half_neg": "modulator",
              **{bench: "modulator" for bench in (*SWING_DRIVES, *REF_WINDOW)},
              "comparator_trip": "comparator"}.get(
                  block, "ota" if block.startswith("ota_") else block)
    grid = GRIDS.get(block, GRID)
    bench = ROOT / "sim" / folder / "testbench"
    if block in VALUES_SWING:
        ranges, range_name, range_digest = linear_ranges(range_report)
    elif range_report is not None:
        raise SystemExit("--range-report applies only to a swing bench")
    payload, report = read_report(report_path)
    request_path, request_data, grading_data = graded_request(run_request, bench / f"{block}.request.json")
    request, _, netlists = bench_inputs(request_path, request_data, report)
    requested = requested_points(request)
    if block in REF_WINDOW:
        grid = [point_key(unit) for unit in json.loads(text((bench / f"{block}.request.json").read_bytes()))
                ["corners"]["units"]]
    specs = measurement_specs(request)
    trip = block == "comparator_trip"
    if trip:
        acquisition_source = verify_trip_acquisition(report, payload, request)
    points, problems, waves, incomplete = {}, [], {}, {}
    for c in report["corners"]:
        key = point_key(c)
        if key not in requested:
            raise SystemExit(f"{c['corner_id']}: point {key} outside run request {request_path}")
        if key in points or key in incomplete:
            problems.append(f"duplicate point {c['corner_id']}")
        try:
            values, fails = corner_measurements(c, specs, regrade_limits=trip)
            if block in VALUES_SWING and "capture_end_s" in fails:
                required = specs["capture_end_s"]["limits"]["min"]
                raise ValueError(f"capture_end_s={values['capture_end_s']} (requires {required} s)")
            # a bench that thins its waveform is graded only on a capture the worker thinned as asked
            decimate = request.get("options", {}).get("waveform_decimate")
            if block in WAVEFORM and decimate is not None and c.get("waveform_decimate", 1) != decimate:
                raise ValueError(f"waveform_decimate={c.get('waveform_decimate')} (requires {decimate})")
        except ValueError as exc:
            incomplete[key] = str(exc)
            problems.append(f"{c['corner_id']}: incomplete: {exc}")
            continue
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
            except comparator_eval.MissingObservation as exc:
                incomplete[key] = str(exc)
                problems.append(f"{c['corner_id']}: incomplete: {exc}")
                continue
            except ValueError as exc:
                problems.append(f"{c['corner_id']}: no {block} figures ({exc})")
        elif block in VALUES_SWING:
            # a swing point's process name carries its MIM section (typical_mimff)
            try:
                values.update(swing_figures(values, key[2], ranges[(key[0].split("_")[0], key[1], key[2])]))
            except (ValueError, KeyError) as exc:
                problems.append(f"{c['corner_id']}: no {block} figures ({exc})")
        if block in REDUCTIONS:
            for name, _, _, lo, hi in REDUCTIONS[block][1]:
                v = values.get(name)
                if v is None and name in OPTIONAL:
                    continue  # unavailable; see OPTIONAL
                if v is None or (lo is not None and v < lo) or (hi is not None and v > hi):
                    fails.append(name)
        fails = list(dict.fromkeys(fails))
        status = c.get("status")
        old_trip_limit = trip and status == "fail" and any(m.get("status") == "fail" for m in c["measurements"])
        if status != "pass" and not fails and not old_trip_limit:
            problems.append(f"{c['corner_id']}: status {c.get('status')}")
        if any(v is None for n, v in values.items() if n not in OPTIONAL):
            problems.append(f"{c['corner_id']}: unmeasured value")
        points[key] = (values, fails, [d["code"] for d in c.get("diagnostics", [])])
    problems += [f"missing point {k}" for k in grid if k not in points and k not in incomplete]

    if block in REDUCTIONS:
        figures = REDUCTIONS[block][1]
        columns = [(n, u, s) for n, u, s, _, _ in figures]
        limits = [(n, u, None if lo is None else lo * s, None if hi is None else hi * s)
                  for n, u, s, lo, hi in figures]
        if block in VALUES_SWING:
            limits.append(("capture_end_s", "ms", specs["capture_end_s"]["limits"]["min"] * 1e3, None))
    else:
        units = {"dB": ("dB", 1), "Hz": ("MHz", 1e-6), "deg": ("deg", 1), "rad": ("rad", 1),
                 "V/us": ("V/us", 1), "s": ("ns", 1e9), "V": ("mV", 1e3), "A": ("uA", 1e6), "ratio": ("", 1)}
        columns, limits = [], []
        for m in request["measurements"]:
            u, s = units[m["unit"]]
            columns.append((m["name"], u, s))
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
    jobs, shards = shard_view(env)
    pdk_cmp = per_shard(shards, lambda w: (w.get("pdk_stamp_comparison") or {}).get("status") or "n/a") if shards else None
    # a client that resolved an unstamped install records no version: the PDK that ran is then the worker's own stamp
    pdk_version = (prov.get("pdk") or {}).get("version") or per_shard(
        shards, lambda w: (w.get("pdk") or {}).get("stamp_text")) or None
    build = (per_shard(shards, lambda w: f"banner {(w.get('engine_build_comparison') or {}).get('status')}, "
                f"binary {(w.get('engine_build_comparison') or {}).get('digest')}") if shards else "")
    requested_sections = {section for _, sections in requested_corner_sections(request) for section in sections}
    mos = " / ".join("`typical` (tt)" if section == "typical" else f"`{section}`"
                     for section in MOS_SECTIONS if section in requested_sections) or "none explicitly selected"
    mim = any("cap_mim" in text(data) for data in netlists.values())
    mim_summary = "none (no capacitor model instantiated; bench loads are ideal)"
    if mim:
        selected = mim_sections(request)
        mim_summary = ", ".join(f"`{section}`" for section in selected)
        if grid is GRID and len(selected) == 1:
            mim_summary += " only, at every point of this record"
    kind = ("PVT" if grid is GRID else "PVT x MIM" if grid is SWING_GRID
            else "anchor-points" if grid is ANCHORS
            else "reference-window" if block in REF_WINDOW else "single-point")

    def label(k):
        return f"{k[0]}/{k[1]}C/{k[2]:.2f}V"

    head = [f"# {block} {kind} record {rid}", ""]
    if supersedes:
        head.append(f"- **Supersedes** {supersedes}")
    if block in REF_WINDOW:
        drive = REF_WINDOW[block]
        head += [f"- **Deck**: `sd_mod`, the reference modulator with its transistor clock generator, on the"
                 f" `{drive}` drive over the first {REF_SHORT_CLOCKS.get(block, REF_CLOCKS)} clocks from reset at a 0.25 ns largest step."
                 " An envelope over part of a capture can only be smaller than over all of it: a fraction"
                 " over the limit here is a miss of `sd_mod` itself, and a point with no missed fraction"
                 " is **not** a pass.",
                 f"- **OTA range input**: `{range_name}` sha256 `{range_digest}`"]
    elif block in VALUES_SWING:
        if block in SWING_DC:
            level = SWING_DC[block]
            where = ("the row 2.7 endpoint, -2 dBFS; an endpoint of the 129 DC levels of"
                     " spec row 2.9's B check" if abs(level) == SWING_DC_ENDPOINT_V else
                     "one of the 129 DC levels of spec row 2.9's B check, between its endpoints"
                     if level else "the centre of the 129 DC levels of spec row 2.9's B check")
            drive = f"on a DC differential input of {level:+.1f} V ({where}), at its level from the reset release on"
        else:
            drive = (f"on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting"
                     f" {SWING_DRIVES[block]} at the reset release")
        head += [f"- **Deck**: `sd_mod_fast` uses ideal phases, {drive}. Its"
                 " comparison with `sd_mod` at the"
                 " three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine`"
                 " and, where one is recorded, `equiv_tone_half` and `equiv_tone_half_neg`"
                 " records; `sim/README.md` states"
                 " the windows they cover. Equivalence at other PVT points and at other MIM"
                 " sections is not established.",
                 f"- **OTA range input**: `{range_name}` sha256 `{range_digest}`"]
    if block in SWING_DECISION or block in REF_WINDOW:
        head.append("- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2`"
                    " from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision"
                    " requires a separate rail validity check and the input at the strobe."
                    " `decision_error_flag` is the maximum windowed disagreement and"
                    " `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`."
                    " These maxima give no count of individual clocks.")
        flagged = [k for k in grid if k in points and points[k][0][DECISION_FLAG] > 0]
        unmeasured = [k for k in grid if k not in points]
        clean = len(grid) - len(unmeasured) - len(flagged)
        summary = f"- **Late-window threshold disagreements by point**: {clean} without, {len(flagged)} with"
        if flagged:
            peak = max(flagged, key=lambda k: points[k][0][DECISION_AMPLITUDE])
            amplitude = points[peak][0][DECISION_AMPLITUDE] * 1e3
            summary += f" (maximum windowed `|x2|` {amplitude:.4g} mV at {label(peak)})"
        summary += f", {len(unmeasured)} unmeasured or incomplete"
        if 0 < len(unmeasured) <= 8:
            summary += f" ({', '.join(label(k) for k in unmeasured)})"
        head.append(summary)
    if block in HALF_WAVE_START:
        # the acquisition is part of the figures: say what the capture holds
        decimate = request["options"]["waveform_decimate"]
        step_ns = float(request["analysis"]["args"].split()[3].rstrip("n"))
        clocks_us = equiv_eval.HALF_WAVE_CLOCKS * equiv_eval.PERIOD_S * 1e6
        first = (f"from a rising zero crossing at the reset release, for the tone's first"
                 f" half-wave: {equiv_eval.HALF_WAVE_CLOCKS} clocks ({clocks_us:g} µs) from reset"
                 " through the peak to the next zero crossing"
                 if HALF_WAVE_START[block] == "rising" else
                 f"from a falling zero crossing at the reset release, for the tone's first"
                 f" half-wave, the negative one: {equiv_eval.HALF_WAVE_CLOCKS} clocks"
                 f" ({clocks_us:g} µs) from reset through the -1.6 V peak to the next zero"
                 " crossing. This is the drive of `equiv_tone_half` at a 180 deg start phase"
                 " from reset, not its second half-wave, which follows 2048 clocks of the loop's"
                 " history")
        head += [f"- **Deck**: `sd_mod` (reference, transistor clock generator) beside `sd_mod_fast`"
                 " (ideal phases) in one transient on the row 2.9 drive, a 1 kHz differential sine of"
                 f" 1.6 V peak {first}. The waveform is decimated by"
                 f" {decimate}: every {decimate}-th solver sample (largest step {step_ns:g} ns)"
                 " leaves the fleet, so the envelopes, the strobe timing and the `x2` samples"
                 f" about each strobe are taken at {decimate * step_ns:g} ns resolution; of the"
                 " comparators' internal nodes only the tail nodes are exported."]
    if trip:
        head += ["- **Deck**: two `sd_comparator` instances share one input. DUT `a` takes the ideal"
                 " 0.5 ns strobe of `comparator.spice`; DUT `b` takes `phi1` of `sd_clkgen` on the"
                 " modulator benches' clock, loaded with 200 fF per output (the clkgen bench's load,"
                 " not the modulator's switch gates). Each trial is two overdrive cycles at -0.3 V"
                 " (`up`, prior decision 0) or +0.3 V (`dn`, prior decision 1), then two at one"
                 " test level; `q` is read after the second overdrive cycle, the first test cycle"
                 " (`trip`) and the second (`repeat`, a same-input prior). Levels step by 0.5 mV"
                 " over -10 to +10 mV. `_hold_v` and `_reverse_v` bracket the first change of"
                 " decision in trial order and `_transitions` counts every change; more than one"
                 " makes the threshold ambiguous. `n/a` marks a side outside the tested levels"
                 " (counted in `_open_sides`), and an offset or hysteresis bound that is ambiguous"
                 " or needs such a side. A read between 0.1 and 0.9 VDD is unresolved. The input"
                 " is an ideal source at VCM: the kickback of"
                 " a regenerating latch onto the integrator is not in this bench, and the real-clock"
                 " loop's decision errors (`equiv_dc`) are not bounded by it.",
                 f"- **Acquisition** was {acquisition_source}."]
    coverage = f"{len(points)}/{len(grid)} points"
    if incomplete:
        coverage += f" graded, {len(incomplete)} incomplete"
    lines = [*head,
             f"- **Verdict**: {status} ({coverage}, {missed} with a missed limit, "
             f"{len(problems)} run problems)",
             "- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist",
             f"- **PDK**: gf180mcuD, `{json.dumps(pdk_version)}`"
             + (f" (worker stamp vs client: {pdk_cmp})" if pdk_cmp else ""),
             f"- **Simulator**: ngspice {env.get('engine_version')} on the {env.get('engine_host')} host"
             + (f" (worker build vs client: {build})" if build else "")
             + f"; klt `{prov.get('klt_version') or prov.get('tool', {}).get('version')}`",
             (f"- **Batch jobs**: " + ", ".join(f"`{j}`" for j in jobs) + f" ({len(jobs)} shards)"
              if len(jobs) > 1 else f"- **Batch job**: `{jobs[0]}`" if jobs
              else "- **Batch job**: none (run locally)"),
             f"- **Requested model sections**: MOS {mos} from `libs.tech/ngspice/sm141064.ngspice`"
             f" with `design.ngspice`; MIM: {mim_summary}",
              "- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V" if grid is GRID
              else "- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)"
              if grid is SWING_GRID
              else "- **Grid**: three anchor points (typical/27C/3.30V, ss/125C/2.97V, ff/-40C/3.63V); not the 45-point grid"
              if grid is ANCHORS
              else f"- **Grid**: the {len(grid)} points of the request, where `reduced_deck_bound` leaves"
              " the reduced deck's verdict open; not the 135-point grid" if block in REF_WINDOW
              else "- **Grid**: one nominal point (typical/27C/3.30V); this is not PVT evidence",
              ""]
    lines += [f"- `{p.relative_to(ROOT)}` sha256 `{sha(data)}`" for p, data in netlists.items()]
    if grading_data:
        lines += [f"- Grading request `{(bench / f'{block}.request.json').relative_to(ROOT)}` sha256 "
                  f"`{sha(grading_data)}`; run request `{request_path.relative_to(ROOT)}` sha256 "
                  f"`{sha(request_data)}` ({' and '.join(sorted(RUN_KEYS))} differ only)"]
    else:
        lines += [f"- Grading request `{request_path.relative_to(ROOT)}` sha256 `{sha(request_data)}`"]
    lines += ["", "## Limits", "", "| Figure | Unit | Min | Max |", "|---|---|---:|---:|"]
    lines += [f"| {n} | {u} | {'' if lo is None else f'{lo:g}'} | {'' if hi is None else f'{hi:g}'} |"
              for n, u, lo, hi in limits if lo is not None or hi is not None]
    lines += ["", "## Range over the grid", "", "| Figure | Unit | Min (point) | Max (point) |",
              "|---|---|---|---|"]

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
        if k in incomplete:
            lines.append(f"| {label(k)} | INCOMPLETE ({incomplete[k]}) |")
            continue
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

    write_record(out, rid, lines, report)
    print(f"{status}: sim/{folder}/records/{rid}.md")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bench")
    parser.add_argument("report", help="klt report JSON or archived .report.json.gz")
    parser.add_argument("--range-report", type=Path, help="specific ota_range.report.json.gz for swing")
    parser.add_argument("--supersedes", metavar="NOTE", help="prior record and reason for this correction")
    parser.add_argument("--request", type=Path, metavar="PATH",
                        help="reduced copy of the bench's request the fleet ran (corners and batch differ only)")
    args = parser.parse_args()
    sys.exit(main(args.bench, args.report, args.range_report, args.supersedes, args.request))
