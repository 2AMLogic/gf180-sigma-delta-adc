from collections import Counter
import gzip
import json
import math
import re
import sys
import unittest
from pathlib import Path

import range_eval
import swing_eval

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import record_subblocks  # noqa: E402

RANGE = {n: 1.4 for n in swing_eval.NODES}
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty")


def report_corners(record):
    with gzip.open(record.with_suffix(".report.json.gz"), "rt") as stream:
        return json.load(stream)["corners"]


def measured(corner):
    return {m["name"]: m["value"] for m in corner["measurements"]}


def x1_vdd_percent(corner):
    values = measured(corner)
    swing = 2 * max(abs(values["x1_min"]), abs(values["x1_max"]))
    return 100 * swing / corner["supply_v"]["vdd"]


def ota_node_ranges(sim, report_name):
    record = sim / "ota/records" / report_name.replace(".report.json.gz", ".md")
    return {(c["process"], c["temperature_c"], c["supply_v"]["vdd"]):
            range_eval.evaluate(measured(c))["node_range_v"] for c in report_corners(record)}


def names(text):
    return re.findall(r"`(\w+)`", text)


def measurements(x1p_peak=2.05, x2p_peak=1.75):
    """One corner's ``.meas`` values, under the names the recorder receives.

    Each node swings from VCM to its peak, its partner to the mirror image."""
    values = {"idd_avg": -250e-6}
    for k, peak in (("x1", x1p_peak), ("x2", x2p_peak)):
        values.update({f"{k}p_min": 1.65, f"{k}p_max": peak,
                       f"{k}n_min": 3.3 - peak, f"{k}n_max": 1.65,
                       f"{k}_min": 0.0, f"{k}_max": 2 * peak - 3.3})
    return values


class SwingTest(unittest.TestCase):
    def test_first_endpoint_summary_matches_its_shard_reports(self):
        sim = Path(__file__).resolve().parents[1]
        section = (sim / "README.md").read_text().split("**Captures through their endpoint", 1)[1]
        sources, table = section.split("| Batch job |", 1)
        cells = [cell.strip() for cell in table.splitlines()[2].strip("|").split("|")]
        node_swings = []
        diff_swings = []
        currents_ua = []
        points = {}
        range_inputs = set()
        for record in re.findall(r"\((modulator/records/[^)]+-swing_tone\.md)\)", sources):
            range_inputs.update(re.findall(r"`([^`]+-ota_range\.report\.json\.gz)`", (sim / record).read_text()))
            for corner in report_corners(sim / record):
                self.assertNotIn(corner["corner_id"], points)
                values = measured(corner)
                points[corner["corner_id"]] = (corner, values)
                for node in ("x1p", "x1n"):
                    lo, hi = values[f"{node}_min"], values[f"{node}_max"]
                    node_swings.append(2 * max(abs(lo - swing_eval.VCM_V), abs(hi - swing_eval.VCM_V)))
                diff_swings.append(2 * max(abs(values["x1_min"]), abs(values["x1_max"])))
                currents_ua.append(-1e6 * values["idd_avg"])

        # one range per PVT point serves every MIM section
        range_name, = range_inputs
        ranges = ota_node_ranges(sim, range_name)
        node_ranges = []
        under_vdd_limit = set()
        x2_misses = {}
        tally = {}
        for corner_id, (corner, values) in points.items():
            process, temp, vdd = corner["process"], corner["temperature_c"], corner["supply_v"]["vdd"]
            node_range = ranges[(process.split("_")[0], temp, vdd)]
            node_ranges.append(node_range)
            tally[process] = tally.get(process, 0) + 1
            extrema = {n: (values[f"{n}_min"], values[f"{n}_max"])
                       for n in swing_eval.NODES + swing_eval.INTEGRATORS}
            figures = swing_eval.from_extrema(extrema, vdd, dict.fromkeys(swing_eval.NODES, node_range))
            if figures["x1_vdd_frac"] <= swing_eval.LIMIT:
                under_vdd_limit.add(corner_id)
            missed = {n for n in ("x2p", "x2n") if f"{n}_range_frac" in figures["failed"]}
            if missed:
                x2_misses[corner_id] = missed

        self.assertEqual(cells[1], str(len(points)))
        self.assertEqual(cells[2], f"{min(node_swings):.3f}–{max(node_swings):.3f}")
        self.assertEqual(cells[3], f"{min(diff_swings):.3f}–{max(diff_swings):.3f}")
        self.assertEqual(cells[4], f"{min(node_ranges):.3f}–{max(node_ranges):.3f}")
        self.assertEqual(cells[-1], f"{min(currents_ua):.1f}–{max(currents_ua):.1f}")

        prose = " ".join(section.split())
        # the per-family point tally
        stated = re.search(rf"The {len(points)} points are: (.+?)\.", prose)
        claimed = {name: int(count) for name, count in re.findall(r"`(\w+)` (\d+)", stated.group(1))}
        self.assertEqual(claimed, tally)
        if len(points) < 135:
            unmeasured = re.search(rf"(\d+) of the 135 points remain unmeasured", prose).group(1)
            self.assertEqual(int(unmeasured), 135 - len(points))
        else:
            self.assertIn("every point of the grid is measured", prose)

        # the points whose differential x1 swing is within the limit
        count, listed = re.search(r"under 70 % only at (\w+) 3\.63 V points \(([^;]+);", prose).groups()
        claimed = [f"{name}/3.630V/{temp}C"
                   for group, temp in re.findall(r"((?:`\w+`(?:, | and )?)+) at (-?\d+)C", listed)
                   for name in names(group)]
        self.assertEqual(sorted(claimed), sorted(under_vdd_limit))
        self.assertEqual(count, WORDS[len(under_vdd_limit)])

        # the x2 node misses: both nodes at some hot points, one node alone at others
        count, both = re.search(r"miss at (\w+) hot 2\.97 V points: both nodes at (.+?) at 125C", prose).groups()
        claimed = {f"{name}/2.970V/125C": {"x2p", "x2n"} for name in names(both)}
        for node, corner_id in re.findall(r"`(x2[pn])` alone at `([^`]+)`", prose):
            claimed[corner_id.replace("/125C/2.97V", "/2.970V/125C")] = {node}
        self.assertEqual(claimed, x2_misses)
        self.assertEqual(count, WORDS[len(x2_misses)])

    def test_trip_bracket_table_matches_the_linked_record(self):
        sim = Path(__file__).resolve().parents[1]
        readme = (sim / "README.md").read_text()
        section = readme.split("**The three points the ramp could not measure.**", 1)[1]
        table = section.split("**Accounting in the swing and PCM captures.**", 1)[0]
        record = (sim / "comparator/records/20261227-052625-1c25ab6-comparator_trip.md").read_text()
        header, _, *rows = record.split("## Every point", 1)[1].strip().splitlines()
        columns = [c.strip().split(" (")[0] for c in header.strip("|").split("|")]
        points = {}
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            points[cells[0]] = dict(zip(columns, cells))
        for point in ("ff/125C/3.30V", "fs/-40C/2.97V", "sf/-40C/2.97V"):
            v = points[point]
            for dut in "ab":
                for direction in ("up", "dn"):
                    self.assertEqual(v[f"{dut}_{direction}_transitions"], "1")
                    self.assertEqual(v[f"{dut}_{direction}_prior_failures"], "0")
            brackets = [f"{v[f'{d}_{way}_hold_v']} / {v[f'{d}_{way}_reverse_v']}"
                        for d in "ab" for way in ("up", "dn")]
            strobe = " / ".join(v[f"strobe_b_{k}_s"] for k in ("lag", "rise", "high"))
            self.assertIn(f"| `{point}` | " + " | ".join(brackets + [strobe]) + " |", table)

    def test_probed_swing_captures_record_no_decision_disagreement(self):
        sim = Path(__file__).resolve().parents[1]
        readme = (sim / "README.md").read_text()
        link = r"\((modulator/records/[^)]+-swing_(?:decision|peak_pos|peak_neg|dc_[a-z0-9]+)\.md)\)"
        cited = set(re.findall(link, readme))
        # the near-peak starts share deck names and corner IDs with the exact peaks
        near = set(re.findall(link, readme.split("**Archived near-peak starts.**", 1)[1]
                              .split("**Captures through their endpoint", 1)[0]))
        anchors = {"typical/3.300V/27C", "ss/2.970V/125C", "ff/3.630V/-40C"}

        def probed(record, drive):
            """Corner IDs of one record that reached the endpoint with both probe values and no disagreement."""
            request = json.loads((sim / f"modulator/testbench/{drive}.request.json").read_text())
            endpoint = next(m for m in request["measurements"] if m["name"] == "capture_end_s")["limits"]["min"]
            found = []
            for corner in report_corners(sim / record):
                values = measured(corner)
                end = values.get("capture_end_s")
                if end is None or end < endpoint:  # lost or short captures count for nothing
                    continue
                where = f"{record} {corner['corner_id']}"
                self.assertEqual(values.get("decision_error_flag"), 0, where)
                self.assertIsNotNone(values.get("decision_error_max_abs_x2_v"), where)
                found.append(corner["corner_id"])
            return found

        def records_of(drive, group):
            return sorted(r for r in group if r.endswith(f"-{drive}.md"))

        for drive, group in [(d, cited) for d in ("swing_decision", "swing_dc_pos", "swing_dc_neg",
                                                  "swing_dc_zero", "swing_dc_p08", "swing_dc_n08")] + [
                             (d, near) for d in ("swing_peak_pos", "swing_peak_neg")]:
            records = records_of(drive, group)
            self.assertTrue(records, drive)
            for record in records:
                self.assertCountEqual(probed(record, drive), anchors, record)

        for drive in ("swing_peak_pos", "swing_peak_neg"):
            request = json.loads((sim / f"modulator/testbench/{drive}.request.json").read_text())["corners"]
            grid = {f"{p['name']}/{vdd:.3f}V/{temp}C" for p in request["process"]
                    for vdd in request["supply_v"]["vdd"] for temp in request["temperature_c"]}
            self.assertEqual(len(grid), 135)
            points = {c for record in records_of(drive, cited - near) for c in probed(record, drive)}
            self.assertEqual(points, grid, drive)

    def test_exact_peak_coverage_matches_the_linked_reports(self):
        sim = Path(__file__).resolve().parents[1]
        readme = (sim / "README.md").read_text()
        crossing = readme.split("**Captures through their endpoint", 1)[1].split("| Batch job |", 1)[0]
        rising = {c["corner_id"]: x1_vdd_percent(c)
                  for record in re.findall(r"\((modulator/records/[^)]+-swing_tone\.md)\)", crossing)
                  for c in report_corners(sim / record)}
        section = readme.split("**The exact peaks at 3.30 V and 3.63 V.**", 1)[1].split("## The FFT record", 1)[0]
        counts = {}
        extrema_by_phase = {}
        anchors = {}
        for phase, suffix in (("positive", "pos"), ("negative", "neg")):
            peak = section.split(f"**The {phase} peak at 3.30 V and 3.63 V:", 1)[1].split("\n**", 1)[0]
            records = re.findall(rf"\((modulator/records/[^)]+-swing_peak_{suffix}\.md)\)", peak)
            request = json.loads((sim / f"modulator/testbench/swing_peak_{suffix}.request.json").read_text())
            endpoint = next(m for m in request["measurements"] if m["name"] == "capture_end_s")
            points = {}
            extrema = {}
            margins = []
            x1_fractions = []
            for record in records:
                range_name, = re.findall(r"`([^`]+-ota_range\.report\.json\.gz)`", (sim / record).read_text())
                ranges = ota_node_ranges(sim, range_name)
                for corner in report_corners(sim / record):
                    values = measured(corner)
                    end = values["capture_end_s"]
                    if end is None or end < endpoint["limits"]["min"]:
                        continue
                    process, temp, vdd = corner["process"], corner["temperature_c"], corner["supply_v"]["vdd"]
                    point = f"{process}/{temp}C/{vdd:.2f}V"
                    self.assertNotIn(point, points)
                    percent = x1_vdd_percent(corner)
                    baseline = rising[corner["corner_id"]]
                    points[point] = (f"{percent:.1f} %", f"{baseline:.1f} %")
                    extrema[point] = {name: values[name] for name in
                                      ("x1_min", "x1_max", "x1p_min", "x1p_max", "x1n_min", "x1n_max",
                                       "x2p_min", "x2p_max", "x2n_min", "x2n_max")}
                    margins.append(percent - baseline)
                    node_range = ranges[(process.split("_")[0], temp, vdd)]
                    for node in ("x1p", "x1n"):
                        swing = 2 * max(abs(values[f"{node}_{extreme}"] - swing_eval.VCM_V)
                                        for extreme in ("min", "max"))
                        x1_fractions.append(swing / node_range)
            rows = [line.split("|") for line in peak.splitlines() if line.startswith("| `")]
            self.assertCountEqual([row[1].strip(" `") for row in rows], points)
            for row in rows:
                point = row[1].strip(" `")
                self.assertEqual((row[3].strip(), row[6].strip()), points[point], point)
            # both exact peaks are measured at the fast and at the nominal anchor
            anchors[phase] = (points["ff/-40C/3.63V"][0], points["typical/27C/3.30V"][0])
            counts[phase] = len(points)
            extrema_by_phase[phase] = extrema
            self.assertGreater(min(x1_fractions), swing_eval.LIMIT)
            peak_prose = " ".join(peak.split())
            self.assertIn(f"{min(margins):.1f} to {max(margins):.1f} points of VDD", peak_prose)
            self.assertIn("Both `x1` nodes exceed the 70 % limit at every point.", peak_prose)
            over_range = sum(fraction > 1.0 for fraction in x1_fractions)
            self.assertIn(f"Of the {len(x1_fractions)} node measurements, {over_range} exceed "
                          "the full OTA linear range.", peak_prose)

        prose = " ".join(readme.split())
        start = prose.split("**Exact peaks at reset release.**", 1)[1].split("**Archived near-peak starts.**", 1)[0]
        summary = prose.split("## What these records do not cover", 1)[1]
        coverage = f"{counts['positive']} (positive) and {counts['negative']} (negative) of 90 points each"
        self.assertIn(coverage, start)
        self.assertIn("Both exact peaks are measured at both anchors: at the fast anchor "
                      "`ff/-40C/3.63V` the positive peak costs "
                      f"{anchors['positive'][0]} of VDD and the negative peak {anchors['negative'][0]}, "
                      "and at the nominal anchor `tt/27C/3.30V` the positive peak "
                      f"{anchors['positive'][1]} and the negative peak {anchors['negative'][1]}", start)
        self.assertIn(coverage, summary)
        pending = 180 - sum(counts.values())
        if pending:
            self.assertIn(f"the other {pending} exact-peak points", summary)
        else:
            # complete: nothing of the exact peaks is pending and the summary says so
            self.assertNotIn("exact-peak points", summary)
            self.assertIn("with the 45 at 2.97 V at all 270 points of the grid", summary)
        self.assertIn(f"({coverage}) and the PCM capture decks", prose)

        # the two peaks against each other where both are measured
        positive, negative = extrema_by_phase["positive"], extrema_by_phase["negative"]
        both = sorted(set(positive) & set(negative))
        differential, node_x1, node_x2 = {}, {}, {}
        for point in both:
            p, n = positive[point], negative[point]
            differential[point] = 1e3 * max(abs(p["x1_min"] + n["x1_max"]), abs(p["x1_max"] + n["x1_min"]))
            for stage, apart_mv in (("x1", node_x1), ("x2", node_x2)):
                apart_mv[point] = 1e3 * max(abs(p[f"{stage}{side}_{extreme}"] - n[f"{stage}{other}_{extreme}"])
                                            for side, other in (("p", "n"), ("n", "p"))
                                            for extreme in ("min", "max"))
        mirror = [point for point in both if differential[point] <= 1.4]
        mid = [point for point in both if 1.4 < differential[point] <= 20.0]
        apart = [point for point in both if differential[point] > 20.0]
        against = " ".join(section.split("**The two peaks against each other at 3.30 V and 3.63 V.**", 1)[1]
                           .split("**What the supplies show.**", 1)[0].split())
        self.assertIn(f"Both peaks are measured at {len(both)} points", against)
        temperatures = Counter(point.rsplit("/", 2)[1] for point in both)
        self.assertIn(f"({temperatures['125C']} at 125 C, {temperatures['-40C']} at -40 C and "
                      f"{temperatures['27C']} at 27 C)", against)
        self.assertIn(f"At {len(mirror)} the differential `x1` extrema mirror within 1.4 mV", against)
        # quoted bounds round outward, so they contain the unrounded measurements
        def span(values, group):
            picked = [values[point] for point in group]
            return f"{math.floor(10 * min(picked)) / 10:.1f} to {math.ceil(10 * max(picked)) / 10:.1f} mV"

        listed = re.search(r"At (`[^`]+`(?:, `[^`]+`)* and `[^`]+`) they differ by "
                           f"{span(differential, mid)}", against)
        self.assertCountEqual(re.findall(r"`([^`]+)`", listed.group(1)), mid)
        self.assertIn(f"At the other {len(apart)} they differ by {span(differential, apart)}", against)

        def node_sentence(stage):
            found = [sentence for sentence in against.split(". ")
                     if sentence.startswith(f"The `{stage}` node voltages")]
            self.assertEqual(len(found), 1, f"expected one node-voltage sentence for {stage}")
            return found[0]

        self.assertIn(f"(at most {math.ceil(100 * max(node_x1[point] for point in mirror)) / 100:.2f} mV apart "
                      f"at the {len(mirror)}, {span(node_x1, mid)} at the {WORDS[len(mid)]}, "
                      f"{span(node_x1, apart)} at the other {len(apart)})", node_sentence("x1"))
        self.assertIn(f"up to {math.ceil(10 * max(node_x2[point] for point in mirror)) / 10:.1f} mV apart "
                      f"at the {len(mirror)}, {span(node_x2, mid)} at the {WORDS[len(mid)]} and "
                      f"{span(node_x2, apart)} at the other {len(apart)}", node_sentence("x2"))
        wider = {"positive": 0, "negative": 0}
        points_of_vdd = []
        for point in apart:
            share = {phase: 100 * 2 * max(abs(e["x1_min"]), abs(e["x1_max"])) / float(point.rsplit("/", 1)[1].rstrip("V"))
                     for phase, e in (("positive", positive[point]), ("negative", negative[point]))}
            wider["positive" if share["positive"] > share["negative"] else "negative"] += 1
            points_of_vdd.append(abs(share["positive"] - share["negative"]))
        self.assertIn(f"with the positive start the wider at {WORDS[wider['positive']]} and the negative "
                      f"start at {WORDS[wider['negative']]}", against)
        self.assertIn(f"{min(points_of_vdd):.1f} to {max(points_of_vdd):.1f} points of VDD", against)
        # the union over both peaks, against 2.97 V
        low = readme.split("**The peak start phases at 2.97 V.**", 1)[1] \
            .split("**The +1.6 V endpoint at the three anchors**", 1)[0]
        buckets, share, margin, fraction, ota_range = {}, {}, {}, {}, {}
        measured_points = Counter()
        for supplies, text in (("low", low), ("high", section)):
            for suffix in ("pos", "neg"):
                for record in set(re.findall(rf"\((modulator/records/[^)]+-swing_peak_{suffix}\.md)\)", text)):
                    range_name, = re.findall(r"`([^`]+-ota_range\.report\.json\.gz)`", (sim / record).read_text())
                    ranges = ota_node_ranges(sim, range_name)
                    for corner in report_corners(sim / record):
                        values = measured(corner)
                        if values["capture_end_s"] is None or values["capture_end_s"] < endpoint["limits"]["min"]:
                            continue
                        process, temp, vdd = corner["process"], corner["temperature_c"], corner["supply_v"]["vdd"]
                        node_range = ranges[(process.split("_")[0], temp, vdd)]
                        measured_points[supplies] += 1
                        buckets.setdefault((vdd, temp), []).append(
                            2 * max(abs(values["x1_min"]), abs(values["x1_max"])))
                        share.setdefault(supplies, []).append(x1_vdd_percent(corner))
                        margin.setdefault(supplies, []).append(x1_vdd_percent(corner) - rising[corner["corner_id"]])
                        ota_range.setdefault(supplies, []).append(node_range)
                        fraction.setdefault(supplies, []).extend(
                            2 * max(abs(values[f"{node}_{extreme}"] - swing_eval.VCM_V)
                                    for extreme in ("min", "max")) / node_range for node in ("x1p", "x1n"))
        self.assertEqual(measured_points, {"low": 90, "high": sum(counts.values())})
        supplies_show = " ".join(section.split("**What the supplies show.**", 1)[1].split())

        def bounds(values, digits):
            return f"{min(values):.{digits}f} to {max(values):.{digits}f}"

        for vdd, temp in ((v, t) for v in (3.3, 3.63) for t in (125, -40, 27)):
            self.assertIn(f"{bounds(buckets[(vdd, temp)], 2)} Vpp at {vdd:.2f} V and {temp} C", supplies_show)
        low_vpp = [vpp for (vdd, _), group in buckets.items() if vdd == 2.97 for vpp in group]
        self.assertIn(f"against {bounds(low_vpp, 2)} Vpp at 2.97 V", supplies_show)
        self.assertIn(f"from {bounds(share['low'], 1)} % at 2.97 V to {bounds(share['high'], 1)} % here",
                      supplies_show)
        self.assertIn(f"from {bounds(margin['low'], 1)} points to {bounds(margin['high'], 1)}.", supplies_show)
        self.assertIn(f"({bounds(ota_range['low'], 2)} Vpp at 2.97 V, {bounds(ota_range['high'], 2)} Vpp "
                      "at 3.30 V and above)", supplies_show)
        self.assertIn(f"from {bounds(fraction['low'], 3)} at 2.97 V to {bounds(fraction['high'], 3)} here",
                      supplies_show)
        self.assertIn(f"miss at every one of the {measured_points['high']} points", supplies_show)
        total = sum(measured_points.values())
        self.assertIn(f"at all {total} points measured of 270", supplies_show)

    def test_dc_half_level_summary_includes_all_three_anchors(self):
        sim = Path(__file__).resolve().parents[1]
        readme = (sim / "README.md").read_text()
        record, = re.findall(r"\((modulator/records/[^)]+-swing_dc_n08\.md)\)", readme)
        percentages = [x1_vdd_percent(corner) for corner in report_corners(sim / record)]
        self.assertEqual(len(percentages), 3)
        summary = " ".join(readme.split("## What these records do not cover", 1)[1].split())
        self.assertIn(f"{min(percentages):.1f} to {max(percentages):.1f} % of VDD", summary)

    def test_dc_zero_and_positive_half_level_tables_match_their_reports(self):
        sim = Path(__file__).resolve().parents[1]
        readme = (sim / "README.md").read_text()
        section = readme.split("**Zero input and the +0.8 V level at the three anchors**", 1)[1]
        section = section.split("At the slow anchor the `x1` nodes", 1)[0]
        summary = " ".join(readme.split("## What these records do not cover", 1)[1].split())
        anchors = {("typical", 27): "tt/27C/3.30V", ("ss", 125): "ss/125C/2.97V", ("ff", -40): "ff/-40C/3.63V"}
        for drive, level in (("swing_dc_zero", "0 V"), ("swing_dc_p08", "+0.8 V")):
            record, = re.findall(rf"\((modulator/records/[^)]+-{drive}\.md)\)", section)
            corners = report_corners(sim / record)
            self.assertEqual(len(corners), 3)
            percentages = []
            for corner in corners:
                anchor = anchors[(corner["process"], corner["temperature_c"])]
                percentages.append(x1_vdd_percent(corner))
                row, = [r for r in section.splitlines() if r.startswith(f"| `{anchor}` | {level} |")]
                self.assertIn(f"| {percentages[-1]:.1f} % |", row)
            self.assertIn(f"{min(percentages):.1f} to {max(percentages):.1f} %", summary)

    def test_endpoint_measures_elapsed_time_through_the_last_requested_clock(self):
        path = Path(__file__).resolve().parents[1] / "modulator/testbench/swing_tone.request.json"
        request = json.loads(path.read_text())
        end_ns = 9785.625 + 2**14 * 244.140625
        self.assertEqual(float(request["analysis"]["args"].split()[1].removesuffix("n")), end_ns)
        measure = next(m for m in request["measurements"] if m["name"] == "capture_end_s")
        self.assertEqual(measure["spice"], ".meas tran capture_end_s MAX time")
        self.assertEqual(measure["unit"], "s")
        self.assertAlmostEqual(measure["limits"]["min"], end_ns * 1e-9, delta=1e-15)

    def test_every_extremum_is_taken_from_reset_release_to_the_endpoint(self):
        path = Path(__file__).resolve().parents[1] / "modulator/testbench/swing_tone.request.json"
        cards = {m["name"]: m["spice"] for m in json.loads(path.read_text())["measurements"]}
        for signal in swing_eval.NODES + swing_eval.INTEGRATORS:
            for extreme in ("max", "min"):
                name = f"{signal}_{extreme}"
                self.assertEqual(cards[name], f".meas tran {name} {extreme.upper()} v({signal}) "
                                              "FROM=9785.62n TO=4009785.6250n")

    def test_swing_within_limits_passes_and_keeps_the_supply_current(self):
        m = record_subblocks.swing_figures(measurements(), 3.3, RANGE)
        self.assertEqual(m["failed"], [])
        for node in swing_eval.NODES:
            self.assertAlmostEqual(m[f"{node}_range_frac"], (0.8 if node[1] == "1" else 0.2) / 1.4)
        self.assertAlmostEqual(m["x1_vdd_frac"], 1.6 / 3.3)
        self.assertAlmostEqual(m["x2_vdd_frac"], 0.4 / 3.3)
        self.assertEqual(m["idd_avg"], -250e-6)

    def test_excess_swing_fails_node_and_differential_limits(self):
        m = record_subblocks.swing_figures(measurements(x1p_peak=2.90), 3.3, RANGE)
        self.assertEqual(m["failed"], ["x1_vdd_frac", "x1n_range_frac", "x1p_range_frac"])

    def test_missing_extremum_is_an_error(self):
        for signal in swing_eval.NODES + swing_eval.INTEGRATORS:
            for extreme in ("min", "max"):
                values = measurements()
                del values[f"{signal}_{extreme}"]
                with self.subTest(signal=signal, extreme=extreme), self.assertRaises(ValueError):
                    record_subblocks.swing_figures(values, 3.3, RANGE)

    def test_missing_linear_range_is_an_error(self):
        for node in swing_eval.NODES:
            ranges = {n: v for n, v in RANGE.items() if n != node}
            with self.subTest(node=node), self.assertRaises(ValueError):
                record_subblocks.swing_figures(measurements(), 3.3, ranges)

if __name__ == "__main__":
    unittest.main()
