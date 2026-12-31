#!/usr/bin/env python3
"""Test copies of the modulator for the row 2.9 design options (issue #72).

Each option edits a copy of the committed ``sd_mod`` netlist (the files under
``design/`` are never written) and builds, from that copy, the fast swing
decks for the three start phases and the ``ota_settle`` bench.  Everything is
generated into a work directory as a deck list; ``klt sim`` runs it on the batch
fleet and ``collect`` reduces the reports.

    python3 sim/modulator/swing_options.py generate WORK --clocks N [--options a,b]
    klt sim WORK/decks.json --wait-for-capacity 600 -o WORK/out
    python3 sim/modulator/swing_options.py collect WORK --json WORK/result.json

``WORK`` must lie inside the repository (``klt`` stages the included files).

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("sim/modulator", "sim/analysis", "sim/behavioral"):
    sys.path.insert(0, str(ROOT / sub))

import ideal_clk  # noqa: E402
import noise_budget  # noqa: E402
import reduced_deck_bound  # noqa: E402
import settling_eval  # noqa: E402
import swing_eval  # noqa: E402

BENCH = ROOT / "sim" / "modulator" / "testbench"
OTA_BENCH = ROOT / "sim" / "ota" / "testbench"
RANGE_RECORD = ROOT / "sim" / "ota" / "records" / "20261226-065003-bd63c20-ota_range.md"

# MIM side in um per capacitance: C = 1.99 fF/um^2 s^2 + 0.953 fF/um s (DR-0001 section 4)
SIDE_1PF = "22.18e-6"
SIDE_HALF_PF = "15.61e-6"

# Every option: rsw = series resistance in each charge-transfer path (ohm);
# cin = capacitance added from each first-amplifier input to VSS (pF, 1 pF MIM units);
# ci = factor on C_I1; cs = factor on the first stage's C_S (input and DAC).
# A factor that divides a1 and b1 by k multiplies c1 by k (C_S2 6 -> 6k units).
# ci2nd = factor on C_I2, which divides c1 and a2 alike; rsw2 = rsw of the second stage.
BASE = {"rsw": 0, "cin": 0, "ci": 1, "cs": 1, "ci2nd": 1, "rsw2": 0}
OPTIONS = {
    "base": {},
    "rsw3k": {"rsw": 3e3},
    "rsw10k": {"rsw": 10e3},
    "rsw25k": {"rsw": 25e3},
    "rsw60k": {"rsw": 60e3},
    "cin4p": {"cin": 4},
    "cin16p": {"cin": 16},
    "ci2": {"ci": 2},
    "cs05": {"cs": 0.5},
    "cs05_rsw10k": {"cs": 0.5, "rsw": 10e3},
    "cs05_rsw25k": {"cs": 0.5, "rsw": 25e3},
    "cs05_rsw60k": {"cs": 0.5, "rsw": 60e3},
    "cs05_cin4p": {"cs": 0.5, "cin": 4},
    "cs05_cin16p": {"cs": 0.5, "cin": 16},
    "ci2_rsw25k": {"ci": 2, "rsw": 25e3},
    "ci2_cin16p": {"ci": 2, "cin": 16},
    "cs05_rsw25k_cin4p": {"cs": 0.5, "rsw": 25e3, "cin": 4},
    "cs05_rsw10k_x2": {"cs": 0.5, "rsw": 10e3, "ci2nd": 1.5},
    "cs05_rsw10k_x2rsw": {"cs": 0.5, "rsw": 10e3, "ci2nd": 1.5, "rsw2": 10e3},
    "cs05_cin4p_x2": {"cs": 0.5, "cin": 4, "ci2nd": 1.5},
}

# The five screening points: (process name, model sections, temperature, VDD)
POINTS = (
    ("typical", ("typical", "mimcap_typical"), 27, 3.30),
    ("ss", ("ss", "mimcap_typical"), 125, 2.97),
    ("ff", ("ff", "mimcap_typical"), -40, 3.63),
    ("fs_mimss", ("fs", "mimcap_ss"), 125, 2.97),
    ("ff", ("ff", "mimcap_typical"), 125, 2.97),
)
DRIVES = ("swing_tone", "swing_peak_pos", "swing_peak_neg")
MODELS = "$PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice"
RELEASE_NS = 9785.625
PERIOD_NS = 244.140625
MIM = "cap_mim_2f0_m4m5_noshield"
COLUMNS = ("x1_vdd_frac", "x1p_range_frac", "x1n_range_frac",
           "x2_vdd_frac", "x2p_range_frac", "x2n_range_frac")


def params(name):
    return {**BASE, **OPTIONS[name]}


def point_id(point):
    name, _, temp, vdd = point
    return f"{name}/{temp}C/{vdd:.2f}V"


def ratios(p):
    """``(b1, a1, c1, a2)`` of an option (nominal capacitor values)."""
    k = p["ci"] / p["cs"]
    return {"b1": 1 / 16 / k, "a1": 1 / 16 / k, "c1": 3 / 32 * k / p["ci2nd"], "a2": 1 / 64 / p["ci2nd"]}


def _edit(text, pattern, repl, count):
    text, n = re.subn(pattern, repl, text, flags=re.M)
    if n != count:
        raise ValueError(f"{pattern!r}: {n} matches, expected {count}")
    return text


def _cap(name, a, b, pf):
    return f"X{name} {a} {b} {MIM} c_width={SIDE_1PF} c_length={SIDE_1PF} m={pf}"


def modulator(source, p):
    """``sd_mod.spice`` text with option ``p`` applied to the ``sd_mod`` subcircuit."""
    start, end = ideal_clk.subckt_span(source, "sd_mod")
    top = source[start:end]
    if p["rsw"]:
        for leg in ("S1P", "D1P", "S1N", "D1N"):
            top = _edit(top, rf"^(XX3{leg} \S+ \S+ \S+) vcm (vdd vss sd_tg)$",
                        rf"\1 t{leg} \2\nR{leg} t{leg} vcm {p['rsw']:g}", 1)
    if p["cs"] != 1:
        for cap in ("XCS1P", "XCD1P", "XCS1N", "XCD1N"):
            if p["cs"] != 0.5:
                raise ValueError("only cs = 0.5 is sized")
            top = _edit(top, rf"^({cap} .*)c_width={SIDE_1PF} c_length={SIDE_1PF}",
                        rf"\1c_width={SIDE_HALF_PF} c_length={SIDE_HALF_PF}", 1)
    if p["ci"] != 1:
        for cap in ("XCI1P", "XCI1N"):
            top = _edit(top, rf"^({cap} .*) m=16$", rf"\1 m={16 * p['ci']:g}", 1)
    k = p["ci"] / p["cs"]
    if k != 1:
        for cap in ("XCS2P", "XCS2N"):
            top = _edit(top, rf"^({cap} .*) m=6$", rf"\1 m={6 * k:g}", 1)
    if p["ci2nd"] != 1:
        for cap in ("XCI2P", "XCI2N"):
            top = _edit(top, rf"^({cap} .*) m=64$", rf"\1 m={64 * p['ci2nd']:g}", 1)
    if p["rsw2"]:
        for leg in ("S2P", "D2P", "S2N", "D2N"):
            top = _edit(top, rf"^(XX3{leg} \S+ \S+ \S+) vcm (vdd vss sd_tg)$",
                        rf"\1 t{leg} \2\nR{leg} t{leg} vcm {p['rsw2']:g}", 1)
    if p["cin"]:
        add = "\n".join((_cap("CX1P", "s1p", "vss", p["cin"]), _cap("CX1N", "s1n", "vss", p["cin"])))
        top = _edit(top, r"^\.ends$", add + "\n.ends", 1)
    return source[:start] + top + source[end:]


def settle_deck(bench, p):
    """``ota_settle.spice`` with option ``p`` on the first integrator."""
    text = bench.replace("../../../design/netlist/", "")
    if p["rsw"]:
        for leg in ("ip", "dp", "in", "dn"):
            text = _edit(text, rf"^(X3{leg} \S+ \S+ \S+) vcm (vdd 0 sd_tg)$",
                         rf"\1 t{leg} \2\nR{leg} t{leg} vcm {p['rsw']:g}", 1)
    if p["cs"] != 1:
        for cap in ("XCsip", "XCsdp", "XCsin", "XCsdn"):
            text = _edit(text, rf"^({cap} .*)c_width={SIDE_1PF} c_length={SIDE_1PF}",
                         rf"\1c_width={SIDE_HALF_PF} c_length={SIDE_HALF_PF}", 1)
    if p["ci"] != 1:
        for cap in ("XCip", "XCin"):
            text = _edit(text, rf"^({cap} .*) m=16$", rf"\1 m={16 * p['ci']:g}", 1)
    k = p["ci"] / p["cs"]
    if k != 1:  # the next stage samples k times the capacitance
        for cap in ("XCLp", "XCLn"):
            text = _edit(text, rf"^({cap} .*) m=1$", rf"\1 m={k:g}", 1)
    if p["cin"]:
        add = "\n".join((_cap("CXp", "sp", "0", p["cin"]), _cap("CXn", "sn", "0", p["cin"])))
        text = _edit(text, r"^\.end$", add + "\n.end", 1)
    return text


def tag(option, drive, point):
    name, _, temp, vdd = point
    return f"{drive.removeprefix('swing_')}-{option}-{name}_{temp}_{round(vdd * 100)}".replace("-40", "m40")


def pvt_cards(point):
    _, sections, temp, _ = point
    libs = "".join(f'.lib "{MODELS}" {section}\n' for section in sections)
    return f"{libs}.temp {temp}\n"


def at_point(deck, point, tail):
    """``deck`` at one screening point, with ``tail`` cards before ``.end``."""
    deck = _edit(deck, r"^Vdd vdd 0 3\.3$", f"Vdd vdd 0 {point[3]:g}", 1)
    return _edit(deck, r"^\.end$", lambda _: pvt_cards(point) + tail + ".end", 1)


def window_end_ns(clocks):
    return RELEASE_NS + clocks * PERIOD_NS


def swing_deck(option, drive, point, clocks, measurements):
    deck = (BENCH / f"{drive}.spice").read_text()
    deck = _edit(deck, r'^\.include "\.\./\.\./\.\./design/netlist/sd_mod\.spice"$',
                 f'.include "sd_mod-{option}.spice"', 1)
    deck = _edit(deck, r'^\.include "sd_mod_ideal_clk\.spice"$', f'.include "fast-{option}.spice"', 1)
    end = f"{window_end_ns(clocks):.4f}n"
    cards = [re.sub(r"TO=\S+", f"TO={end}", m["spice"]) for m in measurements
             if not m["name"].startswith("decision_")]
    return at_point(deck, point, f".tran 1n {end} 0 5n\n" + "\n".join(cards) + "\n")


def settle_point_deck(option_deck, point):
    control = (".tran 0.2n 12140.117n 0 0.5n\n.control\nrun\n"
               "wrdata settle.txt v(clk) v(vdd) v(p1) v(p2) v(d) v(ocm)\nquit\n.endc\n")
    return at_point(option_deck, point, control)


def generate(work, clocks, names, drives=DRIVES, settle=True):
    """Write the option netlists, one deck per option, start phase and point, and ``decks.json``."""
    work.mkdir(parents=True, exist_ok=True)
    source = (ROOT / "design" / "netlist" / "sd_mod.spice").read_text()
    template = json.loads((BENCH / "swing_tone.request.json").read_text())
    units = []
    for cell in ("sd_clkgen", "sd_ota", "sd_cmfb"):  # the settle bench's cells, unchanged
        (work / f"{cell}.spice").write_text((ROOT / "design" / "netlist" / f"{cell}.spice").read_text())
    for option in names:
        p = params(option)
        netlist = modulator(source, p)
        (work / f"sd_mod-{option}.spice").write_text(netlist)
        (work / f"fast-{option}.spice").write_text(ideal_clk.fast_deck(netlist))
        for drive in drives:
            for point in POINTS:
                unit = tag(option, drive, point)
                (work / f"{unit}.spice").write_text(
                    swing_deck(option, drive, point, clocks, template["measurements"]))
                units.append({"id": unit, "deck": f"{unit}.spice", "timeout_s": 6800})
        if settle:
            bench = settle_deck((OTA_BENCH / "ota_settle.spice").read_text(), p)
            for point in POINTS:
                unit = tag(option, "settle", point)
                (work / f"{unit}.spice").write_text(settle_point_deck(bench, point))
                units.append({"id": unit, "deck": f"{unit}.spice", "outputs": ["settle.txt"],
                              "timeout_s": 1800})
    request = {"backend": "batch", "engine": "ngspice", "models": {"pdk": "gf180mcuD"}, "decks": units,
               "options": {"max_workers": 16, "threads_per_worker": 1,
                           "ngspice_init": ["set measureprec=12", "set numdgt=12"]},
               "batch": {"image_profile": "simlong", "job_timeout_s": 7200, "capacity_wait_s": 600}}
    (work / "decks.json").write_text(json.dumps(request, indent=1) + "\n")
    (work / "meta.json").write_text(json.dumps({"clocks": clocks, "options": list(names)}) + "\n")
    return units


def linear_ranges():
    """``{(mos, temp, vdd string): node_range_v}`` from the ``ota_range`` record."""
    out, header = {}, None
    for line in RANGE_RECORD.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "Point":
            header = cells
        elif header and "/" in cells[0] and len(cells) > header.index(next(
                h for h in header if h.startswith("node_range_v"))):
            column = next(h for h in header if h.startswith("node_range_v"))
            mos, temp, vdd = cells[0].split("/")
            out[(mos, temp, vdd)] = float(cells[header.index(column)])
    return out


def range_for(point, ranges):
    name, _, temp, vdd = point
    mos = name.split("_")[0]
    keys = [k for k in ranges if k[0] in (mos, "tt" if mos == "typical" else mos)
            and k[1] == f"{temp}C" and k[2] == f"{vdd:.2f}V"]
    if len(keys) != 1:
        raise ValueError(f"no single linear range for {point_id(point)}: {keys}")
    return ranges[keys[0]]


def stdout_values(path):
    return {m[1]: float(m[2]) for m in re.finditer(
        r"^(\w+)\s*=\s*([-+]?[0-9.]+(?:e[-+]?\d+)?)", path.read_text(errors="replace"), re.M)}


def swing_point(folder, point, clocks, ranges):
    """Fractions and supply current of one unit, or ``None`` if not captured to the end."""
    log = folder / "stdout.bin"
    if not log.exists():
        return None
    v = stdout_values(log)
    if v.get("capture_end_s", 0) < window_end_ns(clocks) * 1e-9 - 1e-12:
        return None
    try:
        extrema = {k: (v[f"{k}_min"], v[f"{k}_max"]) for k in (*swing_eval.NODES, *swing_eval.INTEGRATORS)}
        idd = abs(v["idd_avg"]) * 1e3
    except KeyError:
        return None
    nr = range_for(point, ranges)
    out = swing_eval.from_extrema(extrema, point[3], {n: nr for n in swing_eval.NODES})
    return {**{c: out[c] for c in COLUMNS}, "idd_ma": idd}


def settle_point(folder, point, p):
    """``ota_settle`` figures of one unit, against the option's ideal step."""
    path = folder / "settle.txt"
    if not path.exists():
        return None
    names = ("v(clk)", "v(vdd)", "v(p1)", "v(p2)", "v(d)", "v(ocm)")
    rows = [[float(x) for x in line.split()] for line in path.read_text().splitlines() if line.strip()]
    waveform = {"variables": [{"name": n} for n in ("time", *names)],
                "points": [[r[0], *r[1::2]] for r in rows]}
    try:
        return settling_eval.evaluate(waveform, point[3],
                                      ideal_step_v=settling_eval.IDEAL_STEP_V * p["cs"] / p["ci"])
    except (ValueError, StopIteration, IndexError) as error:
        return {"error": str(error)}


def collect(outdirs, clocks, names):
    """``{option: {drive or "settle": {point: figures or None}}}`` from deck-run directories."""
    ranges = linear_ranges()

    def unit_dir(unit):
        found = [d for root in outdirs for d in root.rglob(unit) if d.is_dir()]
        return found[0] if found else Path("/nonexistent")

    out = {}
    for name in names:
        result = out.setdefault(name, {})
        for drive in DRIVES:
            points = {point_id(pt): swing_point(unit_dir(tag(name, drive, pt)), pt, clocks, ranges)
                      for pt in POINTS}
            if any(points.values()):
                result[drive] = {"clocks": clocks, "points": points}
        points = {point_id(pt): settle_point(unit_dir(tag(name, "settle", pt)), pt, params(name))
                  for pt in POINTS}
        if any(points.values()):
            result["settle"] = {"points": points}
    return out


def worst(option_result):
    """``{point: {column: (fraction, drive)}}``: the worst start phase per point and fraction."""
    out = {}
    for drive, result in option_result.items():
        if drive == "settle":
            continue
        for point, figures in result["points"].items():
            if figures is None:
                continue
            row = out.setdefault(point, {})
            for c in COLUMNS:
                if c not in row or figures[c] > row[c][0]:
                    row[c] = (figures[c], drive)
    return out


def noise(p):
    """DR-0001 section 3 non-quantization terms at 125 C with option ``p``, in V^2.

    The kT/C and first-OTA terms follow the record's formulas with the option's
    C_S (ff MIM) and a1; capacitance added at the OTA input enters the noise
    gain as C_in / C_S.  A series switch resistance does not change kT/C.  The
    allocations are carried over unchanged: none is extracted.
    """
    terms = {k: v for k, (v, _) in noise_budget.terms().items()}
    kt = noise_budget.K_BOLTZMANN * noise_budget.T_HOT_K
    a1 = ratios(p)["a1"]
    cs = noise_budget.C_S_F * p["cs"]
    gain = 1 / a1 + 2 + p["cin"] / p["cs"]
    terms["ktc_first_sampler"] = 4 * kt / (cs * noise_budget.N_BAND)
    terms["ota_thermal_first"] = (4 / 3) * kt / noise_budget.C_LOAD_F * gain ** 2 / noise_budget.N_BAND
    total = sum(terms.values())
    return {"ktc_v2": terms["ktc_first_sampler"], "ota_thermal_v2": terms["ota_thermal_first"],
            "non_quant_total_v2": total, "budget_frac": total / noise_budget.P_BUDGET_V2}


def behavioral(p, clocks=2 ** 18):
    """Ideal-loop SQNR at -2 dBFS with the option's ratios (no circuit effects)."""
    import modulator_check
    m = modulator_check.measure(0.8, ratios(p), clocks)
    return {"sqnr_db": m["sqnr_db"], "max_x1": m["max_x1"], "max_x2": m["max_x2"]}


def total_sndr_db(sqnr_db, noise_v2, signal_v2=1.6 ** 2 / 2):
    """Ideal quantization plus the budgeted noise; not a circuit SNDR."""
    return 10 * math.log10(signal_v2 / (signal_v2 / 10 ** (sqnr_db / 10) + noise_v2))


def merge(stages):
    """``{option: {drive or "settle": {point: figures}}}``, keeping each unit's longest window.

    ``stages`` is a list of work directories.  Every swing figure carries its
    own ``clocks``; the settling bench has a fixed window.
    """
    out = {}
    for work in stages:
        meta = json.loads((work / "meta.json").read_text())
        for name, per_drive in collect([work / "out"], meta["clocks"], meta["options"]).items():
            for drive, result in per_drive.items():
                for point, figures in result["points"].items():
                    if figures is None:
                        continue
                    held = out.setdefault(name, {}).setdefault(drive, {})
                    if drive != "settle":
                        figures = {**figures, "clocks": meta["clocks"]}
                        if held.get(point, {}).get("clocks", 0) >= figures["clocks"]:
                            continue
                    held[point] = figures
    return out


def committed_baseline():
    """The unchanged circuit at the five points from the committed records.

    Swing: the 2^14-clock ``swing_*`` records of the three start phases.
    Settling: ``ota_settle`` (typical MIM) and ``ota_settle_mimss``.
    """
    out = {}
    for drive in DRIVES:
        captures = reduced_deck_bound.latest(drive)
        out[drive] = {point_id(pt): {**{c: float(captures[point_id(pt)][1][c]) for c in COLUMNS},
                                     "idd_ma": abs(float(captures[point_id(pt)][1]["idd_avg"])),
                                     "clocks": 2 ** 14, "record": captures[point_id(pt)][0]}
                      for pt in POINTS}
    records = ROOT / "sim" / "ota" / "records"
    typical = reduced_deck_bound.rows(records / "20261226-072041-1d55915-ota_settle.md")
    mimss = reduced_deck_bound.rows(records / "20261226-064210-bd63c20-ota_settle_mimss.md")
    out["settle"] = {}
    for pt in POINTS:
        name, _, temp, vdd = pt
        table, key = (mimss, "fs") if name == "fs_mimss" else (typical, name)
        figure = table[f"{key}/{temp}C/{vdd:.2f}V"]["settle_err_int_pct"]
        out["settle"][point_id(pt)] = {"settle_err_int_pct": float(figure)}
    return out


def summarize(per_drive):
    """Per point: each fraction at its worst start phase, the phases and windows behind it."""
    out = {}
    for point in map(point_id, POINTS):
        runs = {d: per_drive[d][point] for d in DRIVES if point in per_drive.get(d, {})}
        settle = per_drive.get("settle", {}).get(point)
        row = {"settle": None if settle is None else settle.get("settle_err_int_pct")}
        if runs:
            for c in COLUMNS:
                drive = max(runs, key=lambda d: runs[d][c])
                row[c] = (runs[drive][c], drive.removeprefix("swing_"), runs[drive]["clocks"])
            row["idd_ma"] = max(r["idd_ma"] for r in runs.values())
            row["phases"] = {d.removeprefix("swing_"): r["clocks"] for d, r in runs.items()}
        out[point] = row
    return out


def verdict(rows):
    """Row 2.9 reading of one option's summary; a short window can reject but never pass."""
    over = sorted({c for row in rows.values() for c in COLUMNS if c in row and row[c][0] > swing_eval.LIMIT})
    if over:
        return "rejected: over 70 % on " + ", ".join(f"`{c}`" for c in over)
    complete = len(rows) == len(POINTS) and all(
        set(row.get("phases", {})) == {d.removeprefix("swing_") for d in DRIVES}
        and min(row["phases"].values()) >= 2 ** 14 for row in rows.values())
    return "within 70 % over 2^14 clocks" if complete else "not rejected; window too short or incomplete to pass"


def markdown(merged):
    """The comparison tables of the record, from :func:`merge`'s result."""
    cache, lines = {}, []
    names = [n for n in OPTIONS if n in merged]
    lines += ["## Comparison", "",
              "Each fraction is the largest over the five points and the start phases run; limit 0.70.",
              "Settling is the largest |error| over the points measured; limit 0.01 %.",
              "SQNR is the ideal behavioral loop at -2 dBFS (2^18 clocks) with the option's ratios.", "",
              "| Option | points with swing | windows (clocks) | " + " | ".join(f"`{c}`" for c in COLUMNS)
              + " | settling (%) | noise 125 C (V^2) | of budget | SQNR (dB) | supply (mA) | row 2.9 |",
              "|---|---:|---|" + "---:|" * 11 + "---|"]
    for name in names:
        rows = summarize(merged[name])
        p = params(name)
        key = tuple(ratios(p).values())
        cache[key] = cache.get(key) or behavioral(p)
        n = noise(p)
        have = [r for r in rows.values() if "x1_vdd_frac" in r]
        worst_cells = [f"{max(r[c][0] for r in have):.3f}" if have else "n/a" for c in COLUMNS]
        settle = [abs(r["settle"]) for r in rows.values() if r["settle"] is not None]
        windows = sorted({w for r in have for w in r["phases"].values()})
        supply = f"{max(r['idd_ma'] for r in have):.3f}" if have else "n/a"
        lines.append(f"| `{name}` | {len(have)}/5 | {', '.join(map(str, windows))} | " + " | ".join(worst_cells)
                     + f" | {f'{max(settle):.4f} ({len(settle)}/5)' if settle else 'n/a'}"
                     + f" | {n['non_quant_total_v2']:.3e} | {100 * n['budget_frac']:.0f} %"
                     + f" | {cache[key]['sqnr_db']:.2f}"
                     + f" | {supply}"
                     + f" | {verdict(rows) if have else 'not simulated'} |")
    for name in names:
        rows = summarize(merged[name])
        p = params(name)
        lines += ["", f"## `{name}`", "",
                  "Changes from the committed circuit: "
                  + (", ".join(f"{k} = {v:g}" for k, v in p.items() if v != BASE[k]) or "none") + ".", "",
                  "Each cell: fraction (start phase, window in post-reset clocks).", "",
                  "| Point | " + " | ".join(f"`{c}`" for c in COLUMNS) + " | settling (%) |",
                  "|---|" + "---|" * 7]
        for point, row in rows.items():
            cells = [f"{row[c][0]:.3f} ({row[c][1]}, {row[c][2]})" if c in row else "not run" for c in COLUMNS]
            settle = "not run" if row["settle"] is None else f"{row['settle']:+.4f}"
            lines.append(f"| {point} | " + " | ".join(cells) + f" | {settle} |")
    return "\n".join(lines) + "\n"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("generate", "collect", "analytic", "record"))
    parser.add_argument("work", type=Path)
    parser.add_argument("more", nargs="*", help="record: further work directories")
    parser.add_argument("--clocks", type=int, default=16384)
    parser.add_argument("--options", default=",".join(OPTIONS))
    parser.add_argument("--drives", default=",".join(DRIVES))
    parser.add_argument("--no-settle", action="store_true")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    names = args.options.split(",")
    work = args.work.resolve()
    if args.command == "record":
        stages = [work, *(Path(w).resolve() for w in args.more)]
        merged = merge(stages)
        merged["base"] = committed_baseline()
        print(markdown(merged))
        if args.json:
            args.json.write_text(json.dumps(merged, indent=1, sort_keys=True) + "\n")
        return 0
    if args.command == "analytic":
        cache = {}
        for name in names:
            p = params(name)
            r = ratios(p)
            key = tuple(r.values())
            cache[key] = cache.get(key) or behavioral(p)
            n = noise(p)
            print(f"{name:20s} ratios={r} sqnr={cache[key]['sqnr_db']:.2f} ktc={n['ktc_v2']:.3e} "
                  f"ota={n['ota_thermal_v2']:.3e} total={n['non_quant_total_v2']:.3e} "
                  f"frac={n['budget_frac']:.3f} sndr={total_sndr_db(cache[key]['sqnr_db'], n['non_quant_total_v2']):.2f}")
        return 0
    if args.command == "generate":
        generate(work, args.clocks, names, args.drives.split(","), not args.no_settle)
        return 0
    meta = json.loads((work / "meta.json").read_text())
    result = collect([work / "out"], meta["clocks"], meta["options"])
    if args.json:
        args.json.write_text(json.dumps({"clocks": meta["clocks"], "options": result}, indent=1) + "\n")
    for name, per_drive in result.items():
        rows = worst(per_drive)
        complete = sum(f is not None for d, r in per_drive.items() if d != "settle" for f in r["points"].values())
        top = {c: max((rows[p][c][0], p) for p in rows) for c in COLUMNS} if rows else {}
        settle = [abs(f["settle_err_int_pct"]) for f in per_drive.get("settle", {}).get("points", {}).values()
                  if f and "error" not in f]
        idd = [f["idd_ma"] for d, r in per_drive.items() if d != "settle" for f in r["points"].values() if f]
        print(f"{name:20s} {complete:2d} " + " ".join(f"{c.replace('_frac', '')}={v:.3f}" for c, (v, _) in top.items())
              + (f" settle={max(settle):.4f}%({len(settle)})" if settle else "")
              + (f" idd={max(idd):.3f}" if idd else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
