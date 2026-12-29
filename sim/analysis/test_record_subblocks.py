"""``record_subblocks`` reads each request, waveform, deck and include once.

A file replaced on disk after that read cannot make a record's digest differ
from the bytes its limits and figures came from (issue #22).  The recorder runs
against a temporary ROOT, so no record is written into the repository.
"""

import contextlib
import datetime
import gzip
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "sim"))
import record_subblocks  # noqa: E402
import test_comparator as trip_model  # noqa: E402
from test_equiv import X1 as FIXTURE_X1, X2 as FIXTURE_X2, Y as FIXTURE_Y  # noqa: E402
from test_equiv import VDD as FIXTURE_VDD, waveform as equiv_waveform  # noqa: E402

PHASES = ("phi1", "phi1b", "phi1d", "phi1db", "phi2", "phi2b", "phi2d", "phi2db")
SLEW_PAYLOAD = "20261226-063448-bd63c20-ota_slew.report.json.gz"
BOM = b"\xef\xbb\xbf"
STAMP = "20261227-000000"


def waveform(scale):
    """A klt sim waveform JSON holding the eight clock phases, scaled by ``scale``."""
    return {"variables": [{"name": "time"}, *[{"name": f"v({p})"} for p in PHASES]],
            "points": [[t, *[scale * 3.3 * ((n + i) % 8 < 4) for i in range(8)]]
                       for n, t in enumerate((0.0, 5e-9, 10e-9, 15e-9))]}


def stamped(module, stamp=STAMP):
    """Patch a recorder's ``datetime`` so every record it writes takes the id ``<stamp>-<head>-<bench>``."""
    class DateTime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.strptime(stamp, "%Y%m%d-%H%M%S").replace(tzinfo=tz)

    return mock.patch.object(module, "datetime", SimpleNamespace(datetime=DateTime, timezone=datetime.timezone))


class RecorderFixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for patcher in (mock.patch.object(record_subblocks, "ROOT", self.root),
                        mock.patch.object(record_subblocks.subprocess, "run", return_value=(
                            subprocess.CompletedProcess((), 0, stdout="abc1234\n")))):
            patcher.start()
            self.addCleanup(patcher.stop)

    def mirror(self, bench):
        """Copy a testbench directory and the committed netlists under the temporary ROOT."""
        for d in (bench, REPO / "design" / "netlist"):
            shutil.copytree(d, self.root / d.relative_to(REPO), dirs_exist_ok=True)

    def waveform_report(self, block, corners, template=None):
        """Give synthetic waveforms the same report schema as klt, for the fixture deck.

        ``template`` names the bench whose earliest archived report is the schema
        when ``block`` has none yet; its deck entry is rewritten to ``block``'s
        request deck, so the closure still names every committed netlist."""
        folder = "clkgen" if block == "clkgen" else "modulator"
        source = min((REPO / "sim" / folder / "records").glob(f"*-{template or block}.report.json.gz"))
        report = json.loads(gzip.decompress(source.read_bytes()))
        for c in corners:
            c["measurements"] = report["corners"][0]["measurements"]
        report["corners"] = corners
        env = report["environment"]
        if template:
            deck = (f"sim/{folder}/testbench/"
                    + json.loads((REPO / "sim" / folder / "testbench" / f"{block}.request.json").read_text())["netlist"])
            report["netlist"]["path"] = env["netlist_closure"][0]["path"] = deck
        for entry in env["netlist_closure"]:
            if entry.get("scope") == "repo":
                entry["sha256"] = hashlib.sha256((self.root / entry["path"]).read_bytes()).hexdigest()
        env["netlist_sha256"] = env["netlist_closure"][0]["sha256"]
        report["provenance"]["input"]["content_hash"] = "sha256:" + env["netlist_sha256"]
        path = self.root / "report.json"
        path.write_text(json.dumps(report))
        return path

    def record(self, block, folder):
        """The one Markdown record the recorder wrote."""
        records = list((self.root / "sim" / folder / "records").glob("*.md"))
        self.assertEqual(len(records), 1, "the recorder must write exactly one record")
        return records[0].read_text()


class RecorderReadsOnceTest(RecorderFixture):
    def replace_after_first_read(self, path, replacement):
        """Rewrite ``path`` with ``replacement`` right after it is next read; any later
        read of it returns ``replacement``.  Returns what marks that the read happened."""
        read_bytes, read_text = Path.read_bytes, Path.read_text
        seen = []

        def then_replace(p, data):
            if p == path and not seen:
                seen.append(p)
                path.write_bytes(replacement)
            return data

        for name, wrapper in (("read_bytes", lambda p: then_replace(p, read_bytes(p))),
                              ("read_text", lambda p, *a, **k: then_replace(p, read_text(p, *a, **k)))):
            patcher = mock.patch.object(Path, name, wrapper)
            patcher.start()
            self.addCleanup(patcher.stop)
        return seen

    def test_a_request_replaced_after_its_first_read_cannot_split_limit_from_digest(self):
        """The OTA slew replay: a 99 V/us request swapped in after the first read leaves
        the 20 V/us limit next to the digest of the request that carried it."""
        bench = REPO / "sim" / "ota" / "testbench"
        self.mirror(bench)
        request = self.root / "sim" / "ota" / "testbench" / "ota_slew.request.json"
        original = request.read_bytes()
        swapped = json.loads(original)
        next(m for m in swapped["measurements"] if m["name"] == "slew_v_per_us")["limits"]["min"] = 99
        seen = self.replace_after_first_read(request, json.dumps(swapped).encode())
        # one known passing payload: records are append-only, and a later (perhaps
        # failing) simulation must not change what this test replays
        payload = REPO / "sim" / "ota" / "records" / SLEW_PAYLOAD
        report = self.root / "report.json"
        report.write_bytes(gzip.decompress(payload.read_bytes()))

        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("ota_slew", str(report))

        text = self.record("ota_slew", "ota")
        self.assertEqual(seen, [request], "the recorder never read the request")
        self.assertEqual(rc, 0)
        self.assertIn("| slew_v_per_us | V/us | 20 |  |", text)
        self.assertIn(f"- Grading request `sim/ota/testbench/ota_slew.request.json` sha256 "
                      f"`{hashlib.sha256(original).hexdigest()}`", text)

    def test_a_waveform_replaced_after_its_first_read_cannot_split_figures_from_digest(self):
        """A synthetic clock-generator point: its waveform swapped in after the first read
        leaves the reduction and the digest on the same bytes."""
        self.mirror(REPO / "sim" / "clkgen" / "testbench")
        wave = self.root / "wave.json"
        original = json.dumps(waveform(1.0)).encode()
        wave.write_bytes(original)
        seen = self.replace_after_first_read(wave, json.dumps(waveform(2.0)).encode())
        corner = {"corner_id": "typical/3.300V/27C", "process": "typical", "temperature_c": 27,
                  "supply_v": {"vdd": 3.3}, "measurements": [], "status": "pass",
                  "artifacts": {"waveform": str(wave)}}
        report = self.waveform_report("clkgen", [corner])
        reduced = []

        def stub(w, vdd):
            reduced.append(w)
            return {"deadtime_s": 2e-9, "deadtime_50pct_s": 2e-9, "bottom_plate_lag_s": 1e-9,
                    "phi1d_on_s": 110e-9, "phi2d_on_s": 110e-9, "idd_avg": 50e-6}

        with mock.patch.dict(record_subblocks.WAVEFORM, {"clkgen": (stub, record_subblocks.CLKGEN)}):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = record_subblocks.main("clkgen", str(report))

        text = self.record("clkgen", "clkgen")
        self.assertEqual(seen, [wave], "the recorder never read the waveform")
        self.assertEqual(rc, 1, "the other 44 points are missing, so the grid fails")
        self.assertNotIn("no waveform figures", text)
        self.assertEqual(reduced, [json.loads(original)])
        self.assertIn(f"- {corner['corner_id']}: `{hashlib.sha256(original).hexdigest()}`", text)

    def test_swing_replays_the_selected_range_and_digests_the_bytes_used(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        self.mirror(REPO / "sim" / "ota" / "testbench")
        records = self.root / "sim" / "ota" / "records"
        records.mkdir(parents=True)
        name = "20261226-065003-bd63c20-ota_range.report.json.gz"
        original = (REPO / "sim" / "ota" / "records" / name).read_bytes()
        selected = records / name
        selected.write_bytes(original)
        (records / "later-ota_range.report.json.gz").write_bytes(b"unrelated newer report")
        seen = self.replace_after_first_read(selected, b"replacement")
        shard = REPO / "sim/modulator/records/20261226-134136-c85b1f8-swing_tone.report.json.gz"
        report = json.loads(gzip.decompress(shard.read_bytes()))
        # The archived extrema predate the endpoint measurement. Add synthetic timing
        # to one corner only; the seven siblings must remain incomplete.
        endpoint = {"name": "capture_end_s", "unit": "s", "status": "pass", "value": 0.004009785625}
        report["corners"][0]["measurements"].append(endpoint)
        report["corners"][1]["measurements"].append(dict(endpoint, value=11.73875e-6))
        payload = self.root / "report.json"
        payload.write_text(json.dumps(report))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("swing_tone", str(payload), selected)

        text = self.record("swing_tone", "modulator")
        self.assertEqual(seen, [selected])
        self.assertEqual(rc, 1)
        self.assertIn(f"`{name}` sha256 `{hashlib.sha256(original).hexdigest()}`", text)
        self.assertIn("1/135 points graded, 7 incomplete, 1 with a missed limit", text)
        self.assertEqual(text.count("| INCOMPLETE"), 7)
        self.assertIn("INCOMPLETE (capture_end_s=1.173875e-05", text)
        self.assertIn("INCOMPLETE (expected capture_end_s in s)", text)
        # The endpoint-complete corner must retain the archived fractions from
        # the selected range characterization.
        prior = shard.with_name(shard.name.removesuffix(".report.json.gz") + ".md").read_text()
        label = "| typical_mimss/-40C/3.63V |"
        old_row = next(line for line in prior.splitlines() if line.startswith(label)).split("|")
        new_row = next(line for line in text.splitlines() if line.startswith(label)).split("|")
        self.assertEqual(new_row[:-4], old_row[:-3])  # endpoint column follows idd_avg
        self.assertEqual(new_row[-3:], old_row[-3:])
        self.assertIn("x1p_range_frac, x1n_range_frac", text)

    def test_a_reduced_run_request_is_graded_by_the_bench_and_names_both_files(self):
        """A run from ``swing_tone_rest.request.json`` (the points an earlier client left
        unmeasured) is graded by the bench's deck, measurements and limits; the record
        names the grading request and the run request, each by the digest of its bytes."""
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        self.mirror(REPO / "sim" / "ota" / "testbench")
        records = self.root / "sim" / "ota" / "records"
        records.mkdir(parents=True)
        name = "20261226-065003-bd63c20-ota_range.report.json.gz"
        selected = records / name
        selected.write_bytes((REPO / "sim" / "ota" / "records" / name).read_bytes())
        # Replay a partial report from the 55 requested points.
        merged = REPO / "sim/modulator/records/20261227-113456-098bb69-swing_tone.report.json.gz"
        report = json.loads(gzip.decompress(merged.read_bytes()))
        report["corners"] = report["corners"][:8]
        payload = self.root / "report.json"
        payload.write_text(json.dumps(report))
        testbench = self.root / "sim" / "modulator" / "testbench"
        grading = testbench / "swing_tone.request.json"
        grading_bytes = grading.read_bytes()
        # the committed reduced request is the bench's with its corners narrowed
        rest = testbench / "swing_tone_rest.request.json"
        rest_bytes = rest.read_bytes()
        self.assertEqual({k: v for k, v in json.loads(rest_bytes).items() if k not in record_subblocks.RUN_KEYS},
                         {k: v for k, v in json.loads(grading_bytes).items() if k not in record_subblocks.RUN_KEYS})
        seen = self.replace_after_first_read(rest, b"{}")

        with (stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO())):
            rc = record_subblocks.main("swing_tone", str(payload), selected, None, rest)

        text = self.record("swing_tone", "modulator")
        self.assertEqual(seen, [rest], "the run request must be read once")
        self.assertEqual(rc, 1, "the other 127 points are missing, so the grid fails")
        self.assertIn("**Verdict**: FAIL (8/135 points, 8 with a missed limit, 127 run problems)", text)
        self.assertIn(f"- Grading request `sim/modulator/testbench/swing_tone.request.json` sha256 "
                      f"`{hashlib.sha256(grading_bytes).hexdigest()}`; run request "
                      f"`sim/modulator/testbench/swing_tone_rest.request.json` sha256 "
                      f"`{hashlib.sha256(rest_bytes).hexdigest()}` (batch and corners differ only)", text)
        # the bench's own request as the run request is the default grading, in one line
        with (stamped(record_subblocks, "20261227-000001"), contextlib.redirect_stdout(io.StringIO())):
            record_subblocks.main("swing_tone", str(payload), selected, None, grading)
        plain = (self.root / "sim" / "modulator" / "records" / "20261227-000001-abc1234-swing_tone.md").read_text()
        self.assertIn(f"- Grading request `sim/modulator/testbench/swing_tone.request.json` sha256 "
                      f"`{hashlib.sha256(grading_bytes).hexdigest()}`\n", plain)
        self.assertNotIn("run request", plain)
        # a run request named from the repository root, as the README gives the command
        rest.write_bytes(rest_bytes)  # the read-once probe above replaced it after its first read
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)
        with (stamped(record_subblocks, "20261227-000002"), contextlib.redirect_stdout(io.StringIO())):
            record_subblocks.main("swing_tone", str(payload), selected, None,
                                  Path("sim/modulator/testbench/swing_tone_rest.request.json"))
        relative = (self.root / "sim" / "modulator" / "records" / "20261227-000002-abc1234-swing_tone.md").read_text()
        self.assertEqual(relative.splitlines()[15], text.splitlines()[15])

    def test_a_run_request_that_changes_the_grading_or_sits_elsewhere_is_refused(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        self.mirror(REPO / "sim" / "ota" / "testbench")
        records = self.root / "sim" / "ota" / "records"
        records.mkdir(parents=True)
        name = "20261226-065003-bd63c20-ota_range.report.json.gz"
        (records / name).write_bytes((REPO / "sim" / "ota" / "records" / name).read_bytes())
        testbench = self.root / "sim" / "modulator" / "testbench"
        original = (testbench / "swing_tone.request.json").read_bytes()
        payload = self.root / "report.json"
        payload.write_text("{}")
        # a changed limit is a different grading, not a reduced run
        changed = json.loads(original)
        next(m for m in changed["measurements"] if m["name"] == "capture_end_s")["limits"]["min"] = 0.0
        elsewhere = testbench / "elsewhere.request.json"
        elsewhere.write_text(json.dumps(changed))
        with self.assertRaises(SystemExit) as refused:
            record_subblocks.main("swing_tone", str(payload), None, None, elsewhere)
        self.assertIn("differs from", str(refused.exception))
        self.assertIn("beyond ['batch', 'corners']", str(refused.exception))
        # the bench's own request outside its directory is not a run request
        moved = self.root / "swing_tone.request.json"
        moved.write_bytes(original)
        with self.assertRaises(SystemExit) as refused:
            record_subblocks.main("swing_tone", str(payload), None, None, moved)
        self.assertIn("is not beside", str(refused.exception))
        self.assertEqual(sorted(p.name for p in (self.root / "sim").rglob("*.md")), [])


class SwingSourceTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ngspice"), "requires ngspice")
    def test_differential_voltage_at_reset_release(self):
        """Run the actual source cards without the PDK or the rest of the modulator."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        for bench, expected in (("swing_decision", 0.0), ("swing_peak_pos", 1.6), ("swing_peak_neg", -1.6),
                                ("swing_dc_pos", 1.6), ("swing_dc_neg", -1.6), ("swing_dc_zero", 0.0),
                                ("swing_dc_p08", 0.8), ("swing_dc_n08", -0.8)):
            with self.subTest(bench=bench):
                deck = (testbench / f"{bench}.spice").read_text().splitlines()
                sources = [line for line in deck if line.startswith(("Vinp ", "Vinn ", "Vrst "))]
                release = next(line for line in sources if line.startswith("Vrst ")).split()[5]
                probe = "\n".join(["Swing input at reset", *sources, "Ein vin 0 vinp vinn 1",
                                   ".tran 1n 10u", f".meas tran diff FIND v(vin) AT={release}", ".end", ""])
                result = subprocess.run(["ngspice", "-b"], input=probe, text=True, capture_output=True, check=True)
                measurement = next(line for line in result.stdout.splitlines() if line.startswith("diff "))
                self.assertAlmostEqual(float(measurement.split("=")[1]), expected, places=6)


class SwingDecisionProbeTest(RecorderFixture):
    """The row 2.9 start phases and the late-window threshold comparison against ``x2``."""

    ANCHORS = (("typical", 27, 3.3), ("ss", 125, 2.97), ("ff", -40, 3.63))
    SHARD = "20261227-074635-3b162c8-swing_tone.report.json.gz"
    PROBE_SOURCES = ["Vwin dwin 0 PULSE(0 1 100n 0.1n 0.1n 40n 244.140625n)",
                     "Bdec dq 0 V=v(q) > v(vdd)/2 ? 1 : 0",
                     "Bsgn ds 0 V=abs(v(x2p)-v(x2n)) > 5m ? ((v(x2p) > v(x2n)) ? 1 : 0) : ((v(q) > v(vdd)/2) ? 1 : 0)",
                     "Berr derr 0 V=v(dwin)*abs(v(dq)-v(ds))",
                     "Berrx derrx 0 V=v(derr)*abs(v(x2p)-v(x2n))"]
    CARDS = {"decision_error_flag": ".meas tran decision_error_flag MAX v(derr) FROM=9785.62n TO=4009785.6250n",
             "decision_error_max_abs_x2_v":
                 ".meas tran decision_error_max_abs_x2_v MAX v(derrx) FROM=9785.62n TO=4009785.6250n"}

    @staticmethod
    def cards(deck):
        return [line for line in deck.read_text().splitlines() if line and not line.startswith("*")]

    def test_the_probe_decks_are_the_swing_deck_plus_the_probe_and_their_start_phase(self):
        """``swing_decision.spice`` is ``swing_tone.spice`` with five sources that sense voltages and load
        nothing, and two more saved vectors. Only the sine sources change in the peak decks, and only
        the input sources in the DC decks."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        tone = self.cards(testbench / "swing_tone.spice")
        decision = self.cards(testbench / "swing_decision.spice")
        self.assertEqual([line for line in decision if line not in self.PROBE_SOURCES and not line.startswith(".save")],
                         [line for line in tone if not line.startswith(".save")])
        self.assertEqual([line for line in decision if line in self.PROBE_SOURCES], self.PROBE_SOURCES)
        self.assertEqual([line for line in decision if line.startswith(".save")],
                         [" ".join([next(line for line in tone if line.startswith(".save")), "v(derr) v(derrx)"])])
        self.assertIn('.include "sd_mod_ideal_clk.spice"', decision)
        for name, deg in (("swing_peak_pos.spice", "90"), ("swing_peak_neg.spice", "270")):
            peak = self.cards(testbench / name)
            # SIN(offset amplitude frequency delay damping phase), with the delay at reset release.
            self.assertEqual(peak, [line.replace(" 1k 9785.625n)", f" 1k 9785.625n 0 {deg})")
                                    for line in decision])
        self.assertIn('Vinp vinp 0 SIN(1.65 0.8 1k 9785.625n)', tone)
        # VCM is 1.65 V: each DC deck holds vinp and vinn at VCM +- half its differential level
        for bench, level in record_subblocks.SWING_DC.items():
            sources = (f"Vinp vinp 0 {1.65 + level / 2:g}", f"Vinn vinn 0 {1.65 - level / 2:g}")
            dc = self.cards(testbench / f"{bench}.spice")
            self.assertEqual([line for line in dc if not line.startswith(("Vinp ", "Vinn "))],
                             [line for line in decision if not line.startswith(("Vinp ", "Vinn "))], bench)
            self.assertEqual([line for line in dc if line.startswith(("Vinp ", "Vinn "))], list(sources), bench)
        self.assertEqual(record_subblocks.SWING_DC, {"swing_dc_pos": 1.6, "swing_dc_neg": -1.6, "swing_dc_zero": 0.0,
                                                     "swing_dc_p08": 0.8, "swing_dc_n08": -0.8})
        release = next(line for line in decision if line.startswith("Vrst ")).split()[5]
        self.assertEqual(float(release.rstrip("n")) * 1e-9, record_subblocks.equiv_eval.RESET_S)

    def test_the_requests_carry_the_two_cards_and_the_anchor_copies_differ_in_corners_and_batch_only(self):
        testbench = REPO / "sim" / "modulator" / "testbench"
        swing = json.loads((testbench / "swing_tone.request.json").read_text())
        anchors = [{"process": {"name": p, "sections": [p, "mimcap_typical"]}, "temperature_c": t, "supply_v": {"vdd": v}}
                   for p, t, v in self.ANCHORS]
        for bench in record_subblocks.SWING_DECISION:
            grading = json.loads((testbench / f"{bench}.request.json").read_text())
            self.assertEqual({k: v for k, v in grading.items() if k not in ("netlist", "measurements")},
                             {k: v for k, v in swing.items() if k not in ("netlist", "measurements")})
            self.assertEqual(grading["netlist"], f"{bench}.spice")
            self.assertEqual(grading["measurements"][:-2], swing["measurements"])
            self.assertEqual([m["spice"] for m in grading["measurements"][-2:]], list(self.CARDS.values()))
            self.assertEqual(grading["measurements"][-2]["limits"], {"max": 0})
            self.assertNotIn("limits", grading["measurements"][-1])
            run = json.loads((testbench / f"{bench}_anchors.request.json").read_text())
            strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
            self.assertEqual(strip(run), strip(grading))
            self.assertEqual(run["corners"]["units"], anchors)
            self.assertEqual(run["batch"]["max_units_per_job"], 3)
        self.assertEqual(record_subblocks.SWING_DECISION,
                         {"swing_decision", "swing_peak_pos", "swing_peak_neg", "swing_dc_pos", "swing_dc_neg",
                          "swing_dc_zero", "swing_dc_p08", "swing_dc_n08"})

    def test_the_2v97_copies_hold_the_297_v_points_of_each_peak_phase_worst_first(self):
        """``swing_peak_<peak>_<v>.request.json`` is the bench's request with its corners narrowed to
        the 45 points at one supply (``2v97``, ``3v30`` or ``3v63``), hot first, in shards of at most
        eight: the first two shards of each hold its fifteen 125 C points (which shard the fleet
        admits first is not the list's)."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
        for bench in ("swing_peak_pos", "swing_peak_neg"):
            for tag, vdd in (("2v97", 2.97), ("3v30", 3.3), ("3v63", 3.63)):
                with self.subTest(bench=bench, supply=tag):
                    grading = json.loads((testbench / f"{bench}.request.json").read_text())
                    run = json.loads((testbench / f"{bench}_{tag}.request.json").read_text())
                    self.assertEqual(strip(run), strip(grading))
                    full = {(p["name"], t, v) for p in grading["corners"]["process"]
                            for t in grading["corners"]["temperature_c"] for v in grading["corners"]["supply_v"]["vdd"]}
                    units = run["corners"]["units"]
                    points = [(u["process"]["name"], u["temperature_c"], u["supply_v"]["vdd"]) for u in units]
                    self.assertEqual(len(points), 45)
                    self.assertEqual(set(points), {point for point in full if point[2] == vdd})
                    # every process name carries its MIM section (spec row 1.4)
                    self.assertEqual({u["process"]["name"]: u["process"]["sections"] for u in units},
                                     {mos + suffix: [mos, mim] for mos in ("ss", "fs", "sf", "ff", "typical")
                                      for mim, suffix in record_subblocks.MIM})
                    # hot, then cold, then 27 C, each block in the order ss, fs, sf, ff, typical
                    self.assertEqual([t for _, t, _ in points], sorted((t for _, t, _ in points),
                                                                       key=lambda t: (125, -40, 27).index(t)))
                    self.assertEqual([p.split("_")[0] for p, _, _ in points[:15]], ["ss"] * 3 + ["fs"] * 3 + ["sf"] * 3
                                     + ["ff"] * 3 + ["typical"] * 3)
                    self.assertEqual(run["batch"], dict(grading["batch"], max_units_per_job=8, max_concurrent_jobs=2))
        # the three supplies are the whole grid beside the shard copies (the next test lists those)
        self.assertEqual({q.name for q in testbench.glob("swing_peak_*_?v??.request.json")},
                         {f"swing_peak_{bench}_{tag}.request.json" for bench in ("pos", "neg")
                          for tag in ("2v97", "3v30", "3v63")})

    def test_the_shard_copies_hold_units_of_the_2v97_request_and_differ_in_corners_and_batch_only(self):
        """A shard whose client ended before the fleet ran it is collected by a copy of the 2.97 V
        request narrowed to that shard's units, in the request's own order, so the report names
        exactly what the job measured. The ``_ondemand`` copies also set ``batch.capacity``, after
        Spot reclaimed two of the units' first instances."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
        # (copy, bench, first unit, last unit, its temperatures, batch.capacity)
        copies = (("swing_peak_pos_2v97_hot", "swing_peak_pos", 0, 15, {125, -40}, None),
                  ("swing_peak_pos_2v97_125c_a", "swing_peak_pos", 0, 7, {125}, None),
                  ("swing_peak_pos_2v97_125c_b", "swing_peak_pos", 8, 15, {125, -40}, None),
                  ("swing_peak_pos_2v97_27c_a", "swing_peak_pos", 31, 37, {27}, None),
                  ("swing_peak_pos_2v97_27c_b", "swing_peak_pos", 38, 44, {27}, None),
                  ("swing_peak_neg_2v97_hot", "swing_peak_neg", 8, 15, {125, -40}, None),
                  ("swing_peak_neg_2v97_n40c_a", "swing_peak_neg", 16, 23, {-40}, None),
                  ("swing_peak_neg_2v97_n40c_b", "swing_peak_neg", 24, 30, {-40, 27}, None),
                  ("swing_peak_neg_2v97_27c", "swing_peak_neg", 31, 44, {27}, None),
                  ("swing_peak_neg_2v97_27c_a_ondemand", "swing_peak_neg", 31, 37, {27}, "on-demand"),
                  ("swing_peak_neg_2v97_27c_b", "swing_peak_neg", 38, 44, {27}, None))
        # every copy beside the two 2.97 V requests is one of these
        self.assertEqual({q.name for q in testbench.glob("swing_peak_*_2v97_*.request.json")},
                         {f"{name}.request.json" for name, *_ in copies})
        for name, bench, first, last, temperatures, capacity in copies:
            with self.subTest(copy=name):
                run = json.loads((testbench / f"{name}.request.json").read_text())
                narrow = json.loads((testbench / f"{bench}_2v97.request.json").read_text())
                grading = json.loads((testbench / f"{bench}.request.json").read_text())
                self.assertEqual(strip(run), strip(narrow))
                self.assertEqual(strip(run), strip(grading))
                self.assertEqual(run["corners"], {"units": narrow["corners"]["units"][first : last + 1]})
                self.assertEqual(len(run["corners"]["units"]), last - first + 1)
                self.assertEqual({u["temperature_c"] for u in run["corners"]["units"]}, temperatures)
                self.assertEqual(run["batch"], dict(narrow["batch"], **({} if capacity is None else {"capacity": capacity})))
        anchors = json.loads((testbench / "swing_dc_pos_anchors.request.json").read_text())
        ondemand = json.loads((testbench / "swing_dc_pos_anchors_ondemand.request.json").read_text())
        self.assertEqual(strip(ondemand), strip(anchors))
        self.assertEqual(ondemand["corners"], anchors["corners"])
        self.assertEqual(ondemand["batch"], dict(anchors["batch"], capacity="on-demand"))

    def test_the_nominal_copies_hold_the_nominal_anchor_of_each_peak_at_3v30(self):
        """``swing_peak_<peak>_3v30_nominal.request.json`` holds the nominal anchor ``typical/27C/3.30V``
        alone, as one job: the anchor sits in its request's last shard, and the exact peak there is what
        the +1.6 V and -1.6 V endpoints at that anchor are compared with."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
        for bench in ("swing_peak_pos", "swing_peak_neg"):
            with self.subTest(bench=bench):
                run = json.loads((testbench / f"{bench}_3v30_nominal.request.json").read_text())
                narrow = json.loads((testbench / f"{bench}_3v30.request.json").read_text())
                self.assertEqual(strip(run), strip(narrow))
                anchor = next(u for u in narrow["corners"]["units"] if u["process"]["name"] == "typical"
                              and u["temperature_c"] == 27)
                self.assertEqual(narrow["corners"]["units"].index(anchor), 42)
                self.assertEqual(run["corners"], {"units": [anchor]})
                self.assertEqual(run["batch"], dict(narrow["batch"], max_units_per_job=1, max_concurrent_jobs=1))
        self.assertEqual({q.name for q in testbench.glob("swing_peak_*_nominal.request.json")},
                         {"swing_peak_pos_3v30_nominal.request.json", "swing_peak_neg_3v30_nominal.request.json"})

    def test_the_3v30_shard_copy_holds_the_second_hot_shard_of_the_negative_peak(self):
        """``swing_peak_neg_3v30_125c_b.request.json`` is the 3.30 V negative-peak request narrowed to units
        8-15, one job: that shard finished while its client was interrupted elsewhere in the member, so it
        was collected by job id through this copy."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
        run = json.loads((testbench / "swing_peak_neg_3v30_125c_b.request.json").read_text())
        narrow = json.loads((testbench / "swing_peak_neg_3v30.request.json").read_text())
        self.assertEqual(strip(run), strip(narrow))
        self.assertEqual(run["corners"], {"units": narrow["corners"]["units"][8:16]})
        self.assertEqual([u["temperature_c"] for u in run["corners"]["units"]], [125] * 7 + [-40])
        self.assertEqual(run["batch"], dict(narrow["batch"], max_concurrent_jobs=1))

    # the six shards the fleet splits each 45-unit peak request into, in the request's unit order
    SHARDS = (("125c_a", 0, 7, {125}), ("125c_b", 8, 15, {125, -40}), ("n40c_a", 16, 23, {-40}),
              ("n40c_b", 24, 30, {-40, 27}), ("27c_a", 31, 37, {27}), ("27c_b", 38, 44, {27}))

    def test_the_shard_copies_at_3v30_and_3v63_each_hold_one_whole_shard(self):
        """Every ``swing_peak_<peak>_3v<30|63>_<shard>.request.json`` is its per-supply request narrowed to one
        whole shard of the six the fleet splits it into, as one job, so that a shard whose client is gone is
        submitted and collected by job id through the same file. The inventory is deliberate."""
        testbench = REPO / "sim" / "modulator" / "testbench"
        strip = lambda r: {k: v for k, v in r.items() if k not in record_subblocks.RUN_KEYS}  # noqa: E731
        shards = {name: (first, last, temperatures) for name, first, last, temperatures in self.SHARDS}
        inventory = {
            "swing_peak_neg": {"3v30": ("125c_a", "125c_b", "n40c_a", "n40c_b", "27c_a", "27c_b"),
                               "3v63": ("125c_a", "125c_b", "n40c_b", "27c_a", "27c_b")},
            "swing_peak_pos": {"3v30": ("n40c_a", "27c_a", "27c_b"),
                               "3v63": ("125c_a", "n40c_b", "27c_a", "27c_b")},
        }
        expected = {f"{bench}_{supply}_{shard}.request.json" for bench, supplies in inventory.items()
                    for supply, shards_of_supply in supplies.items() for shard in shards_of_supply}
        copies = {q.name for q in testbench.glob("swing_peak_*_3v??_*.request.json")}
        self.assertEqual(copies, expected | {"swing_peak_pos_3v30_nominal.request.json",
                                             "swing_peak_neg_3v30_nominal.request.json"})
        for bench, supplies in inventory.items():
            for supply, pieces in supplies.items():
                narrow = json.loads((testbench / f"{bench}_{supply}.request.json").read_text())
                for piece in pieces:
                    with self.subTest(copy=f"{bench}_{supply}_{piece}"):
                        run = json.loads((testbench / f"{bench}_{supply}_{piece}.request.json").read_text())
                        first, last, temperatures = shards[piece]
                        self.assertEqual(strip(run), strip(narrow))
                        self.assertEqual(run["corners"], {"units": narrow["corners"]["units"][first : last + 1]})
                        self.assertEqual(len(run["corners"]["units"]), last - first + 1)
                        self.assertEqual({u["temperature_c"] for u in run["corners"]["units"]}, temperatures)
                        self.assertEqual(run["batch"], dict(narrow["batch"], max_concurrent_jobs=1))

    def probe_report(self, flags=(0.0, 1.0, 0.0), absent=()):
        """A three-anchor report of ``bench``: the archived shard's first corner at each anchor, with the
        two decision rows (flag, largest |x2|) appended, except at the anchor indices in ``absent``."""
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        report = json.loads(gzip.decompress((REPO / "sim/modulator/records" / self.SHARD).read_bytes()))
        corners = []
        for i, ((p, t, v), flag) in enumerate(zip(self.ANCHORS, flags)):
            corner = json.loads(json.dumps(report["corners"][0]))
            corner.update(process=p, temperature_c=t, supply_v={"vdd": v}, corner_id=f"{p}/{v:.3f}V/{t}C")
            for name, value in (("decision_error_flag", flag), ("decision_error_max_abs_x2_v", 0.0125 * flag)):
                if i not in absent:
                    # as klt reports them: the flagged card fails its limit, the |x2| card has none and passes
                    corner["measurements"].append({"name": name, "unit": "V" if name.endswith("_v") else "",
                                                   "value": value, "status": "fail" if name == "decision_error_flag" and value else "pass"})
            corners.append(corner)
        report["corners"] = corners
        env = report["environment"]
        for entry in env["netlist_closure"]:
            if entry.get("scope") == "repo":
                entry["sha256"] = hashlib.sha256((self.root / entry["path"]).read_bytes()).hexdigest()
        return report

    def grade(self, bench, report, run_request=True):
        self.mirror(REPO / "sim" / "ota" / "testbench")
        env = report["environment"]
        deck = f"sim/modulator/testbench/{bench}.spice"
        env["netlist_closure"][0]["path"] = deck
        env["netlist_sha256"] = env["netlist_closure"][0]["sha256"] = hashlib.sha256(
            (self.root / deck).read_bytes()).hexdigest()
        report["provenance"]["input"]["content_hash"] = "sha256:" + env["netlist_sha256"]
        report["netlist"]["path"] = deck
        payload = self.root / "report.json"
        payload.write_text(json.dumps(report))
        records = self.root / "sim" / "ota" / "records"
        records.mkdir(parents=True)
        name = "20261226-065003-bd63c20-ota_range.report.json.gz"
        (records / name).write_bytes((REPO / "sim/ota/records" / name).read_bytes())
        request = self.root / f"sim/modulator/testbench/{bench}_anchors.request.json" if run_request else None
        with (stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO())):
            rc = record_subblocks.main(bench, str(payload), records / name, None, request)
        return rc, self.record(bench, "modulator")

    def test_the_record_counts_the_points_with_and_without_a_flagged_decision(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        rc, text = self.grade("swing_decision", self.probe_report())
        self.assertEqual(rc, 1)
        self.assertIn("**Verdict**: FAIL (3/135 points, 3 with a missed limit, 132 run problems)", text)
        self.assertIn("the probe compares `q > VDD/2` with the sign of `x2`", text)
        self.assertIn("rail validity", text)
        self.assertIn("sine of 1.6 V peak) starting from a rising zero crossing at the reset release", text)
        self.assertIn("**Late-window threshold disagreements by point**: 2 without, 1 with"
                      " (maximum windowed `|x2|` 12.5 mV at ss/125C/2.97V), 132 unmeasured or incomplete", text)
        self.assertIn("| decision_error_flag |  |  | 0 |", text)
        self.assertNotIn("decision_error_max_abs_x2_v", text.split("## Limits")[1].split("## Range")[0])  # no limit
        rows = {line.split("|")[1].strip(): line.split("|") for line in text.splitlines()
                if line.startswith("| ") and "C/" in line and "MISSING" not in line}
        self.assertEqual(rows["typical/27C/3.30V"][-5:-2], [" 0 ", " 0 ", " x1p_range_frac, x1n_range_frac, x1_vdd_frac "])
        self.assertEqual(rows["ss/125C/2.97V"][-5:-3], [" 1 ", " 12.5 "])
        self.assertEqual(rows["ss/125C/2.97V"][-3].split(", ")[0], " decision_error_flag")
        # the grading and run requests are both named, as for any reduced run
        self.assertIn("run request `sim/modulator/testbench/swing_decision_anchors.request.json` sha256", text)

    def test_each_peak_deck_is_graded_as_its_own_bench_and_names_its_start_phase(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        endpoint = ("on a DC differential input of {v:+.1f} V (the row 2.7 endpoint, -2 dBFS; an endpoint of"
                    " the 129 DC levels of spec row 2.9's B check), at its level from the reset release on")
        between = ("on a DC differential input of {v:+.1f} V (one of the 129 DC levels of spec row 2.9's B"
                   " check, between its endpoints), at its level from the reset release on")
        centre = ("on a DC differential input of +0.0 V (the centre of the 129 DC levels of spec row 2.9's B"
                  " check), at its level from the reset release on")
        for bench, phrase in (("swing_peak_pos", "starting at the positive peak (+1.6 V differential, phase 90 deg)"),
                              ("swing_peak_neg", "starting at the negative peak (-1.6 V differential, phase 270 deg)"),
                              ("swing_dc_pos", endpoint.format(v=1.6)), ("swing_dc_neg", endpoint.format(v=-1.6)),
                              ("swing_dc_p08", between.format(v=0.8)), ("swing_dc_n08", between.format(v=-0.8)),
                              ("swing_dc_zero", centre)):
            with self.subTest(bench=bench):
                self.root.mkdir(exist_ok=True)
                rc, text = self.grade(bench, self.probe_report(flags=(0.0, 0.0, 0.0)), run_request=False)
                self.assertEqual(rc, 1, "the swing fractions still miss at these points")
                self.assertIn(f"# {bench} PVT x MIM record", text)
                self.assertIn(phrase, text)
                if bench in record_subblocks.SWING_DC:
                    self.assertNotIn("sine", text.splitlines()[2])
                self.assertIn("3 without, 0 with, 132 unmeasured or incomplete", text)
                shutil.rmtree(self.root / "sim")
                (self.root / "report.json").unlink()

    def test_a_client_without_a_pdk_version_names_the_stamp_of_the_pdk_that_ran(self):
        """A client that resolved an unstamped install records ``provenance.pdk.version`` as null. The record then
        names the worker's own PDK stamp, the PDK every unit ran on, and keeps the comparison that says so."""
        rc, text = self.grade("swing_dc_pos", self.probe_report(flags=(0.0, 0.0, 0.0)), run_request=False)
        self.assertIn('- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"`'
                      " (worker stamp vs client: match)", text)
        shutil.rmtree(self.root / "sim")
        (self.root / "report.json").unlink()
        report = self.probe_report(flags=(0.0, 0.0, 0.0))
        report["provenance"]["pdk"]["version"] = None
        report["environment"]["remote"] = {"fleet": [{"worker_environment": {
            "pdk": {"stamp_text": "open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"},
            "pdk_stamp_comparison": {"status": "not_comparable", "reason": "client_stamp_unavailable"}}}]}
        rc, text = self.grade("swing_dc_pos", report, run_request=False)
        self.assertIn('- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"`'
                      " (worker stamp vs client: not_comparable)", text)

    def test_a_point_without_the_decision_rows_is_incomplete_not_clean(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        rc, text = self.grade("swing_decision", self.probe_report(flags=(0.0, 0.0, 1.0), absent=(2,)))
        self.assertEqual(rc, 1)
        self.assertIn("**Verdict**: FAIL (2/135 points graded, 1 incomplete, 2 with a missed limit, 133 run problems)", text)
        self.assertIn("2 without, 0 with, 133 unmeasured or incomplete", text)
        self.assertIn("INCOMPLETE (expected decision_error_flag in )", text)
        self.assertEqual(text.count("| INCOMPLETE"), 1)

    def test_null_amplitude_excludes_both_zero_and_positive_flags_from_the_totals(self):
        report = self.probe_report(flags=(0.0, 1.0, 0.0))
        for corner in report["corners"][:2]:
            corner["measurements"][-1].update(value=None, status="error")
        rc, text = self.grade("swing_decision", report)
        self.assertEqual(rc, 1)
        self.assertIn("1/135 points graded, 2 incomplete, 1 with a missed limit, 134 run problems", text)
        self.assertIn("1 without, 0 with, 134 unmeasured or incomplete", text)
        self.assertEqual(text.count("| INCOMPLETE (invalid decision_error_max_abs_x2_v"), 2)

    def test_failed_probe_measurements_are_incomplete_even_with_numeric_values(self):
        report = self.probe_report(flags=(0.0, 0.5, 0.0))
        report["corners"][0]["measurements"][-2].update(status="error")
        report["corners"][2]["measurements"][-1].update(status="error")
        rc, text = self.grade("swing_decision", report)
        self.assertEqual(rc, 1)
        self.assertIn("0 without, 1 with (maximum windowed `|x2|` 6.25 mV at ss/125C/2.97V)", text)
        self.assertIn("134 unmeasured or incomplete", text)
        self.assertIn("| INCOMPLETE (invalid decision_error_flag", text)
        self.assertIn("| INCOMPLETE (invalid decision_error_max_abs_x2_v", text)

    def test_the_swing_bench_without_the_probe_grades_no_decision_figure(self):
        self.assertNotIn("swing_tone", record_subblocks.SWING_DECISION)
        self.assertNotIn("decision_error_flag", [n for n, *_ in record_subblocks.REDUCTIONS["swing_tone"][1]])


class ReferenceWindowRecordTest(RecorderFixture):
    """The ``ref_*`` benches: ``sd_mod`` over part of a capture, graded on their own points."""

    def test_the_grid_is_the_request_and_a_pass_is_not_claimed(self):
        testbench = REPO / "sim" / "modulator" / "testbench"
        self.mirror(testbench)
        for folder in ("testbench", "records"):
            shutil.copytree(REPO / "sim" / "ota" / folder, self.root / "sim" / "ota" / folder, dirs_exist_ok=True)
        archive, = (REPO / "sim" / "modulator" / "records").glob(
            "20261229-072152-*-ref_swing_tone.report.json.gz")
        run_request = self.root / "sim" / "modulator" / "testbench" / "ref_swing_tone_last3.request.json"
        with contextlib.redirect_stdout(io.StringIO()):
            status = record_subblocks.main("ref_swing_tone", str(archive), run_request=run_request)
        self.assertEqual(status, 1)
        text = self.record("ref_swing_tone", "modulator")
        self.assertIn("3/19 points, 3 with a missed limit, 16 run problems", text)
        self.assertIn("is **not** a pass", text)
        self.assertIn("not the 135-point grid", text)


class EquivalenceVerdictTest(RecorderFixture):
    def grade(self, **overrides):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        # Isolate the recorder's SI-unit verdict from the waveform reduction.
        values = {name: 0 for name, *_ in record_subblocks.EQUIV}
        values.update(clocks=120, x1_diff_max_v=0.001, x2_diff_max_v=0.001,
                      first_mismatch_abs_x2_v=0.005, x1_envelope_diff_frac=0.05, x2_envelope_diff_frac=0.05)
        values.update(overrides)
        wave = self.root / "wave.json"
        wave.write_text("{}")
        corners = [{"corner_id": p, "process": p, "temperature_c": t, "supply_v": {"vdd": v},
                    "measurements": [], "status": "pass", "artifacts": {"waveform": str(wave)}}
                   for p, t, v in record_subblocks.ANCHORS]
        report = self.waveform_report("equiv_dc", corners)
        with mock.patch.dict(record_subblocks.WAVEFORM, {"equiv_dc": (lambda w, vdd: values, record_subblocks.EQUIV)}):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = record_subblocks.main("equiv_dc", str(report))
        return rc, self.record("equiv_dc", "modulator")

    def test_exact_state_decision_and_envelope_limits_pass(self):
        rc, text = self.grade()
        self.assertEqual(rc, 0)
        self.assertIn("| x1_diff_max_v | mV |  | 1 |", text)
        self.assertIn("| x2_diff_max_v | mV |  | 1 |", text)
        self.assertIn("| first_mismatch_abs_x2_v | mV |  | 5 |", text)

    def test_values_just_above_the_limits_are_misses(self):
        def above(v):
            return math.nextafter(v, math.inf)

        rc, text = self.grade(x1_diff_max_v=above(0.001), x2_diff_max_v=above(0.001),
                              first_mismatch_abs_x2_v=above(0.005),
                              x1_envelope_diff_frac=above(0.05), x2_envelope_diff_frac=above(0.05))
        self.assertEqual(rc, 1)
        self.assertIn("| x1_diff_max_v, x2_diff_max_v, first_mismatch_abs_x2_v, "
                      "x1_envelope_diff_frac, x2_envelope_diff_frac |", text)

    def grade_waveform(self, time, nodes):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        corners = []
        for process, temp, vdd in record_subblocks.ANCHORS:
            wave = self.root / f"{process}.json"
            cols = [[v * vdd / FIXTURE_VDD for v in values] if n.endswith(("_p1", "_p2", "_q")) else values
                    for n, values in nodes.items()]
            wave.write_text(json.dumps({
                "variables": [{"name": "time"}, *[{"name": f"v({n})"} for n in nodes]],
                "points": list(zip(time, *cols)),
            }))
            corners.append({"corner_id": process, "process": process, "temperature_c": temp, "supply_v": {"vdd": vdd},
                            "status": "pass", "artifacts": {"waveform": str(wave)}})
        report = self.waveform_report("equiv_dc", corners)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("equiv_dc", str(report))
        return rc, self.record("equiv_dc", "modulator")

    def test_own_state_decision_errors_fail_after_an_ambiguous_split(self):
        x1 = [0.0] * 120
        x2 = [0.0, -0.02, 0.02, -0.02] * 30
        reference = [1, -1, 1, -1] * 30
        rc, text = self.grade_waveform(*equiv_waveform(x1, x2, reference, x1, x2, [-1] * 120))
        self.assertEqual(rc, 1)
        self.assertIn("3/3 points, 3 with a missed limit, 0 run problems", text)
        self.assertEqual(text.split("## Every point")[1].count("| fast_decision_errors |  |"), 3)

    def test_half_supply_reference_reads_fail_without_claiming_reversals(self):
        x1 = [0.0] * 120
        x2 = [0.03, -0.03] * 60
        bits = [1, -1] * 60
        time, nodes = equiv_waveform(x1, x2, bits, x1, x2, bits)
        nodes["a_q"] = [(0.51 if v else 0.49) * FIXTURE_VDD for v in nodes["a_q"]]
        rc, text = self.grade_waveform(time, nodes)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (3/3 points, 3 with a missed limit, 0 run problems)", text)
        header, *rows = [line for line in text.split("## Every point")[1].splitlines() if line.startswith("| ")]
        columns = header.split(" | ")
        self.assertEqual(len(rows), 3)
        for row in rows:
            figures = dict(zip(columns, row.split(" | ")))
            for name, value in (("matched_clocks", "0"), ("decision_mismatches", "0"),
                                ("ref_unresolved", "120"), ("fast_unresolved", "0"),
                                ("ref_reversal_min_abs_x2_v (mV)", "n/a")):
                self.assertEqual(figures[name], value)
            self.assertEqual(figures["Missed"], "ref_unresolved")

    def test_equal_but_short_clock_counts_fail_at_the_bench_entry_point(self):
        rc, text = self.grade(clocks=119)
        self.assertEqual(rc, 1)
        self.assertIn("| clocks |  | 120 | 120 |", text)
        self.assertIn("| clocks |  |", text.split("## Every point")[1])


class EquivalenceHalfWaveTest(RecorderFixture):
    """``equiv_tone_half``: the row 2.9 tone's first half-wave from a decimated capture."""

    bench = "equiv_tone_half"
    template = None  # the bench's own earliest record is the report schema
    start = "rising"
    deck = "equiv_tone.spice"
    half_wave = "half-wave: 2048 clocks (500 µs) from reset through the peak to the next zero crossing"

    def setUp(self):
        super().setUp()
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        clocks = record_subblocks.equiv_eval.HALF_WAVE_CLOCKS
        x1, x2, y = [(seq * (clocks // len(seq) + 1))[:clocks] for seq in (FIXTURE_X1, FIXTURE_X2, FIXTURE_Y)]
        self.time, self.nodes = equiv_waveform(x1, x2, y, x1, x2, y)

    def grade(self, decimate=2):
        corners = []
        for process, temp, vdd in record_subblocks.ANCHORS:
            wave = self.root / f"{process}.json"
            cols = [[v * vdd / FIXTURE_VDD for v in values] if n.endswith(("_p1", "_p2", "_q")) else values
                    for n, values in self.nodes.items()]
            wave.write_text(json.dumps({
                "variables": [{"name": "time"}, *[{"name": f"v({n})"} for n in self.nodes]],
                "points": list(zip(self.time, *cols)),
            }))
            corner = {"corner_id": process, "process": process, "temperature_c": temp, "supply_v": {"vdd": vdd},
                      "status": "pass", "artifacts": {"waveform": str(wave)}}
            if decimate is not None:
                corner["waveform_decimate"] = decimate  # klt echoes the stride the worker applied
            corners.append(corner)
        report = self.waveform_report(self.bench, corners, self.template)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main(self.bench, str(report))
        return rc, self.record(self.bench, "modulator")

    def test_request_captures_the_half_wave_and_thins_its_waveform(self):
        equiv = record_subblocks.equiv_eval
        request = json.loads((REPO / "sim" / "modulator" / "testbench" / f"{self.bench}.request.json").read_text())
        tstep, tstop, tstart, tmax = request["analysis"]["args"].split()
        self.assertEqual(tstop, f"{(equiv.RESET_S + equiv.HALF_WAVE_CLOCKS * equiv.PERIOD_S) * 1e9:.6f}n")
        self.assertEqual((tstep, tstart, tmax), ("0.25n", "0", "0.25n"))
        self.assertEqual(request["netlist"], self.deck)
        self.assertEqual(request["options"]["waveform_decimate"], equiv.WAVEFORM_DECIMATE)
        self.assertEqual(request["options"]["waveform_vectors"], equiv.WAVEFORM_VECTORS)
        self.assertEqual([(u["process"]["name"], u["temperature_c"], u["supply_v"]["vdd"])
                          for u in request["corners"]["units"]], record_subblocks.ANCHORS)
        self.assertLessEqual(request["options"]["timeout_s"], request["batch"]["job_timeout_s"])
        self.assertEqual(request["batch"]["image_profile"], "simlong")
        _, figures = record_subblocks.WAVEFORM[self.bench]
        self.assertEqual(figures[0], ("clocks", "", 1, equiv.HALF_WAVE_CLOCKS, equiv.HALF_WAVE_CLOCKS))
        self.assertEqual(figures[1:], record_subblocks.EQUIV[1:])
        self.assertEqual(record_subblocks.GRIDS[self.bench], record_subblocks.ANCHORS)
        self.assertEqual(record_subblocks.HALF_WAVE_START[self.bench], self.start)

    def test_identical_decks_over_the_half_wave_pass_and_the_record_names_the_capture(self):
        rc, text = self.grade()
        self.assertEqual(rc, 0)
        self.assertIn("anchor-points record", text)
        self.assertIn("PASS (3/3 points, 0 with a missed limit, 0 run problems)", text)
        self.assertIn("| clocks |  | 2048 | 2048 |", text)
        self.assertIn(f"1.6 V peak from a {self.start} zero crossing at the reset release, for the tone's first",
                      text)
        self.assertIn(self.half_wave, text)
        self.assertIn("decimated by 2: every 2-th solver sample (largest step 0.25 ns)", text)
        self.assertIn("at 0.5 ns resolution", text)

    def test_a_capture_the_worker_did_not_decimate_is_incomplete(self):
        rc, text = self.grade(decimate=None)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (0/3 points graded, 3 incomplete, 0 with a missed limit, 3 run problems)", text)
        self.assertEqual(text.count("INCOMPLETE (waveform_decimate=None (requires 2))"), 3)

    def test_a_capture_thinned_by_another_stride_is_incomplete(self):
        rc, text = self.grade(decimate=4)
        self.assertEqual(rc, 1)
        self.assertIn("0/3 points graded, 3 incomplete", text)
        self.assertEqual(text.count("INCOMPLETE (waveform_decimate=4 (requires 2))"), 3)
        self.assertNotIn("| MISSING |", text)

    def test_a_short_window_fails_the_clock_count(self):
        values = dict.fromkeys((name for name, *_ in record_subblocks.EQUIV_HALF), 0.0)
        values.update(clocks=120, matched_clocks=120)
        with mock.patch.dict(record_subblocks.WAVEFORM,
                             {self.bench: (lambda w, vdd: dict(values), record_subblocks.EQUIV_HALF)}):
            rc, text = self.grade()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (3/3 points, 3 with a missed limit, 0 run problems)", text)
        self.assertEqual(text.split("## Every point")[1].count("| 120 | 120 |"), 3)
        self.assertEqual(text.split("## Every point")[1].count("| clocks |  |"), 3)  # Missed, Diagnostics


class EquivalenceNegativeHalfWaveTest(EquivalenceHalfWaveTest):
    """``equiv_tone_half_neg``: the tone from a falling zero crossing, its negative half-wave first.

    The inherited tests run the recorder on this bench; its report schema is the
    rising deck's record, so no record of this bench is needed to grade one.
    """

    bench = "equiv_tone_half_neg"
    template = "equiv_tone_half"
    start = "falling"
    deck = "equiv_tone_neg.spice"
    half_wave = ("half-wave, the negative one: 2048 clocks (500 µs) from reset through the -1.6 V peak"
                 " to the next zero crossing. This is the drive of `equiv_tone_half` at a 180 deg"
                 " start phase from reset, not its second half-wave")

    def test_the_deck_is_the_tone_deck_with_its_input_inverted(self):
        testbench = REPO / "sim" / "modulator" / "testbench"
        cards = lambda name: [line for line in (testbench / name).read_text().splitlines()  # noqa: E731
                              if not line.startswith(("*", "Vinp", "Vinn"))]
        self.assertEqual(cards("equiv_tone_neg.spice"), cards("equiv_tone.spice"))
        # -0.8 sin(wt) on each side is the rising deck's input at a 180 deg start phase
        sources = lambda name: [line for line in (testbench / name).read_text().splitlines()  # noqa: E731
                                if line.startswith(("Vinp", "Vinn"))]
        self.assertEqual(sources("equiv_tone_neg.spice"),
                         ["Vinp vinp 0 SIN(1.65 -0.8 1k 9785.625n)", "Vinn vinn 0 SIN(1.65 0.8 1k 9785.625n)"])
        self.assertEqual(sources("equiv_tone.spice"),
                         ["Vinp vinp 0 SIN(1.65 0.8 1k 9785.625n)", "Vinn vinn 0 SIN(1.65 -0.8 1k 9785.625n)"])
        # the request is the half-wave request's with the deck alone changed
        half = json.loads((testbench / "equiv_tone_half.request.json").read_text())
        request = json.loads((testbench / "equiv_tone_half_neg.request.json").read_text())
        self.assertEqual((half.pop("netlist"), request.pop("netlist")), ("equiv_tone.spice", self.deck))
        self.assertEqual(request, half)


class ArchiveReplayTest(RecorderFixture):
    def setUp(self):
        super().setUp()
        self.mirror(REPO / "sim" / "ota" / "testbench")
        self.payload = REPO / "sim" / "ota" / "records" / SLEW_PAYLOAD

    def test_run_request_must_include_every_reported_corner_before_either_file_is_written(self):
        modulator = self.root / "sim/modulator"
        self.mirror(REPO / "sim/modulator/testbench")
        archive = REPO / "sim/modulator/records/20261228-072738-cbe390d-swing_peak_neg.report.json.gz"
        range_report = REPO / "sim/ota/records/20261226-065003-bd63c20-ota_range.report.json.gz"
        nominal = modulator / "testbench/swing_peak_neg_3v30_nominal.request.json"
        with self.assertRaisesRegex(SystemExit, "outside run request"):
            record_subblocks.main("swing_peak_neg", str(archive), range_report, run_request=nominal)
        self.assertFalse((modulator / "records").exists())

        # Keep the first seven corners valid and exclude only the last, one axis at a time.
        shard = modulator / "testbench/swing_peak_neg_3v30_125c_b.request.json"
        request = json.loads(shard.read_text())
        last = request["corners"]["units"][-1]
        for axis, value in (("process", "ss_mimff"), ("temperature_c", 125), ("supply_v", {"vdd": 3.63})):
            with self.subTest(axis=axis):
                request["corners"]["units"][-1] = dict(last, **{axis: value})
                shard.write_text(json.dumps(request))
                with self.assertRaisesRegex(SystemExit, "ss/3.300V/-40C.*outside run request"):
                    record_subblocks.main("swing_peak_neg", str(archive), range_report, run_request=shard)
                self.assertFalse((modulator / "records").exists())

    def test_reduced_swing_runs_report_the_requested_sections_and_grade_the_full_grid(self):
        modulator = Path("sim/modulator")
        self.mirror(REPO / modulator / "testbench")
        range_report = REPO / "sim/ota/records/20261226-065003-bd63c20-ota_range.report.json.gz"
        for block, archive, request, coverage, mos, mim in (
            ("swing_dc_n08", "20261228-054537-11d1c2c-swing_dc_n08", "swing_dc_n08_anchors", 3,
             "`typical` (tt) / `ff` / `ss`", "`mimcap_typical`"),
            ("swing_peak_neg", "20261228-050550-c8f5bfe-swing_peak_neg", "swing_peak_neg_3v30_125c_b", 8,
             "`typical` (tt) / `ff` / `ss` / `sf`", "`mimcap_ff`, `mimcap_ss`, `mimcap_typical`"),
        ):
            with self.subTest(block=block):
                payload = REPO / modulator / "records" / f"{archive}.report.json.gz"
                run = modulator / "testbench" / f"{request}.request.json"
                digest = hashlib.sha256((self.root / run).read_bytes()).hexdigest()
                with stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO()):
                    rc = record_subblocks.main(block, str(payload), range_report, run_request=self.root / run)
                self.assertEqual(rc, 1)
                record = self.root / modulator / "records" / f"{STAMP}-abc1234-{block}.md"
                text = record.read_text()
                self.assertIn(f"FAIL ({coverage}/135 points", text)
                self.assertIn(f"run request `{run}` sha256 `{digest}`", text)
                self.assertIn(f"- **Requested model sections**: MOS {mos} from "
                              f"`libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: {mim}\n", text)

    def test_wrong_bench_rejected_before_writing(self):
        with self.assertRaisesRegex(SystemExit, "does not identify .*ota_ac.spice"):
            record_subblocks.main("ota_ac", str(self.payload))
        self.assertFalse((self.root / "sim/ota/records").exists())

    def test_changed_deck_or_include_rejected(self):
        for name in ("sim/ota/testbench/ota_slew.spice", "design/netlist/sd_ota.spice"):
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b"\n* changed after execution\n")
            with self.subTest(name=name), self.assertRaisesRegex(SystemExit, name):
                record_subblocks.main("ota_slew", str(self.payload))
            path.write_bytes(original)
        self.assertFalse((self.root / "sim/ota/records").exists())

    def test_each_corner_requires_the_bench_measurements_in_the_declared_units(self):
        report = json.loads(gzip.decompress(self.payload.read_bytes()))
        report["corners"][1]["measurements"].pop()
        report["corners"][2]["measurements"][0]["unit"] = "ms"
        # An archive's old verdict must also respect the limits printed in the new record.
        report["corners"][3]["measurements"][-1]["value"] = 19
        path = self.root / "report.json"
        path.write_text(json.dumps(report))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("ota_slew", str(path)), 1)
        text = self.record("ota_slew", "ota")
        self.assertIn("43/45 points graded, 2 incomplete, 1 with a missed limit", text)
        self.assertIn("INCOMPLETE (expected slew_v_per_us in V/us)", text)
        self.assertIn("INCOMPLETE (expected t_lo in s)", text)

    def test_the_raw_and_archived_forms_of_a_report_give_one_record(self):
        """``report.json`` and its archive replay to one verdict and one pair of files, and the
        archived bytes are the scrubbed, sorted report whichever key order came in (the raw
        form is written in the reverse of the archive's).  Each pair is read back and
        removed, so the other form takes the same id."""
        report = json.loads(gzip.decompress(self.payload.read_bytes()))
        report["outdir"] = {"path": "/home/worker/klt/ota_slew", "scope": "external"}
        report["corners"][0]["artifacts"] = {"log": "/tmp/klt/ngspice.log"}
        raw = self.root / "report.json"
        raw.write_text(json.dumps(dict(reversed(list(report.items())))))
        archived = self.root / "ota_slew.report.json.gz"
        archived.write_bytes(gzip.compress(json.dumps(report, sort_keys=True).encode(), mtime=0))
        records = self.root / "sim" / "ota" / "records"
        pairs = []
        for path in (raw, archived):
            with stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO()) as out:
                rc = record_subblocks.main("ota_slew", str(path))
            markdown, = records.glob("*.md")
            archive = markdown.with_name(markdown.name.removesuffix(".md") + ".report.json.gz")
            pairs.append((rc, out.getvalue(), sorted(p.name for p in records.iterdir()),
                          archive.read_bytes(), markdown.read_text()))
            shutil.rmtree(records)
        self.assertEqual(pairs[0], pairs[1])
        rc, printed, files, archived_bytes, text = pairs[0]
        rid = f"{STAMP}-abc1234-ota_slew"
        self.assertEqual((rc, printed, files), (0, f"PASS: sim/ota/records/{rid}.md\n", [f"{rid}.md", f"{rid}.report.json.gz"]))
        saved = json.loads(gzip.decompress(archived_bytes))
        self.assertNotIn("artifacts", saved["corners"][0])
        self.assertEqual(saved["outdir"], {"path": "<host>/ota_slew", "scope": "external"})
        self.assertNotIn(b"/home/", archived_bytes)
        self.assertNotIn("/home/", text)

    def test_a_taken_record_id_keeps_the_first_pair(self):
        """A second record of the same id, from a later report, changes neither file of the
        first; replaying an archive reproduces its content, and a Markdown whose
        archive is gone is taken too."""
        records = self.root / "sim" / "ota" / "records"
        with stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("ota_slew", str(self.payload)), 0)
        first = {p.name: p.read_bytes() for p in records.iterdir()}
        rid = f"{STAMP}-abc1234-ota_slew"
        self.assertEqual(sorted(first), [f"{rid}.md", f"{rid}.report.json.gz"])
        # decompressed: the gzip header's OS byte differs between CPython versions
        self.assertEqual(gzip.decompress(first[f"{rid}.report.json.gz"]),
                         gzip.decompress(self.payload.read_bytes()))
        later = self.root / "later.json"
        later.write_text(json.dumps(dict(json.loads(gzip.decompress(self.payload.read_bytes())), rerun="a later replay")))
        with (stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO()),
              self.assertRaises(FileExistsError)):
            record_subblocks.main("ota_slew", str(later))
        self.assertEqual({p.name: p.read_bytes() for p in records.iterdir()}, first)
        (records / f"{rid}.report.json.gz").unlink()
        with (stamped(record_subblocks), contextlib.redirect_stdout(io.StringIO()),
              self.assertRaises(FileExistsError)):
            record_subblocks.main("ota_slew", str(later))
        self.assertEqual((records / f"{rid}.md").read_bytes(), first[f"{rid}.md"])

    def test_a_report_that_cannot_be_serialised_takes_no_record_id(self):
        with self.assertRaises(TypeError):
            record_subblocks.write_record(self.root, "rid", ["line"], {"value": object()})
        self.assertEqual(list(self.root.glob("rid*")), [])


class RecorderTextSemanticsTest(RecorderFixture):
    """The captured bytes are decoded as a text read of the file would decode them."""

    def dac_sign(self, wave_prefix=b""):
        """Replay a synthetic nominal DAC point with a stub reducer; (exit code, record)."""
        wave = self.root / "wave.json"
        wave.write_bytes(wave_prefix + b"{}")
        corner = {"corner_id": "typical/3.300V/27C", "process": "typical", "temperature_c": 27,
                  "supply_v": {"vdd": 3.3}, "measurements": [], "status": "pass",
                  "artifacts": {"waveform": str(wave)}}
        report = self.waveform_report("dac_sign", [corner])
        passing = {n: (lo if lo is not None else hi)
                   for n, _, _, lo, hi in record_subblocks.DAC_SIGN}
        stub = (lambda w, vdd: passing, record_subblocks.DAC_SIGN)
        with mock.patch.dict(record_subblocks.WAVEFORM, {"dac_sign": stub}):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = record_subblocks.main("dac_sign", str(report))
        return rc, self.record("dac_sign", "modulator")

    def test_a_cr_only_deck_still_finds_its_include_and_mim_instance(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        deck = self.root / "sim" / "modulator" / "testbench" / "dac_sign.spice"
        data = deck.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r")
        deck.write_bytes(data)
        netlist = self.root / "design" / "netlist" / "sd_mod.spice"

        rc, text = self.dac_sign()

        self.assertEqual(rc, 0)
        for path, raw in ((netlist, netlist.read_bytes()), (deck, data)):
            self.assertIn(f"- `{path.relative_to(self.root)}` sha256 "
                          f"`{hashlib.sha256(raw).hexdigest()}`", text)
        self.assertIn("`mimcap_typical`", text)
        self.assertNotIn("no capacitor model instantiated", text)

    def test_a_waveform_with_a_bom_is_still_rejected(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")

        rc, text = self.dac_sign(wave_prefix=BOM)

        self.assertEqual(rc, 1)
        self.assertIn("no waveform figures (JSONDecodeError)", text)

    def test_a_request_with_a_bom_is_still_rejected(self):
        self.mirror(REPO / "sim" / "modulator" / "testbench")
        request = self.root / "sim" / "modulator" / "testbench" / "dac_sign.request.json"
        request.write_bytes(BOM + request.read_bytes())

        with self.assertRaises(json.JSONDecodeError):
            self.dac_sign()


class ComparatorTripVerdictTest(RecorderFixture):
    """``comparator_trip``: the per-trial decisions become brackets, limits and a deck note."""

    def setUp(self):
        super().setUp()
        bench = REPO / "sim" / "comparator" / "testbench"
        self.mirror(bench)
        self.request_path = self.root / bench.relative_to(REPO) / "comparator_trip.request.json"
        records = bench.parent / "records"
        # the report the recorder pins by digest: it predates the acquisition check
        self.legacy = records / "20261226-174813-d0a894f-comparator_trip.report.json.gz"
        self.original_args = "0.5n 80078.125000n 0 0.5n"  # its request's transient

    def use_original_request(self):
        """Put the pinned legacy report's own transient into the mirrored request."""
        request = json.loads(self.request_path.read_bytes())
        request["analysis"]["args"] = self.original_args
        self.request_path.write_text(json.dumps(request))

    def trip_report(self, measurements):
        template = json.loads(gzip.decompress(self.legacy.read_bytes()))
        template.pop("comparator_trip_acquisition", None)  # bound to the generated corner deck below
        request = json.loads(self.request_path.read_bytes())
        deck = self.root / "corner.cir"
        deck.write_text("\n".join(["* klt sim -- generated corner deck",
                                   *(m["spice"] for m in request["measurements"]),
                                   ".control", f"tran {request['analysis']['args']}", ".endc", ".end", ""]))
        template["corners"] = [{"corner_id": "ff/3.300V/125C", "process": "ff", "temperature_c": 125,
                                "supply_v": {"vdd": 3.3}, "status": "pass", "diagnostics": [],
                                "measurements": measurements, "artifacts": {"deck": deck.name}}]
        report = self.root / "report.json"
        report.write_text(json.dumps(template))
        return report

    def grade(self, decisions, timings=trip_model.TIMINGS):
        report = self.trip_report(trip_model.rows(decisions, timings))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("comparator_trip", str(report))
        return rc, self.record("comparator_trip", "comparator")

    def test_closed_brackets_inside_the_limits_pass_at_the_point(self):
        rc, text = self.grade(trip_model.model(0.0005, 0.0))
        self.assertEqual(rc, 1)  # 44 points of the grid are missing
        self.assertIn("FAIL (1/45 points, 0 with a missed limit, 44 run problems)", text)
        row = next(line for line in text.splitlines() if line.startswith("| ff/125C/3.30V |"))
        self.assertIn("| 0 | 0.5 | 0.5 | 0.5 | 0 | 0 |", row)  # a: hold, reverse, last change of up then dn (mV)
        self.assertTrue(row.endswith("|  |  |"), row)  # nothing missed, no diagnostic
        self.assertIn("| a_up_hold_v | mV |", text)
        self.assertIn("- **Deck**: two `sd_comparator` instances share one input.", text)
        self.assertIn("| typical/-40C/2.97V | MISSING |", text)

    def test_an_open_side_is_not_a_run_problem_and_fails_through_the_interval(self):
        rc, text = self.grade(trip_model.model(0.0005, None))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (1/45 points, 1 with a missed limit, 44 run problems)", text)
        self.assertNotIn("unmeasured value", text)
        row = next(line for line in text.splitlines() if line.startswith("| ff/125C/3.30V |"))
        self.assertIn("| -10 | n/a | n/a |", row)  # dn: hold at the end of the range, no change
        # the bounds the open side leaves unknown are n/a; the others still grade
        self.assertIn("| a_dn_trip_error_max_v, b_dn_trip_error_max_v, a_dn_repeat_error_max_v, "
                      "b_dn_repeat_error_max_v, a_open_sides, b_open_sides |", row)

    def test_an_unread_measurement_is_incomplete_not_graded(self):
        decisions = trip_model.model(0.0005, 0.0)
        rc, text = self.grade({k: v for k, v in decisions.items() if k != "b_up1_p000"})
        self.assertEqual(rc, 1)
        self.assertIn("incomplete: expected b_up1_p000 in ratio", text)
        self.assertIn("| ff/125C/3.30V | INCOMPLETE", text)

    def test_a_null_decision_is_incomplete_not_graded(self):
        rc, text = self.grade(dict(trip_model.model(0.0005, 0.0), b_up1_p000=None))
        self.assertEqual(rc, 1)
        self.assertIn("incomplete: no value for b_up1_p000", text)
        self.assertIn("| ff/125C/3.30V | INCOMPLETE", text)
        self.assertIn("0 with a missed limit", text)

    def test_unresolved_reads_miss_the_limit(self):
        rc, text = self.grade({k: 0.51 if v else 0.49 for k, v in trip_model.model(0.0005, 0.0).items()})
        self.assertIn("1 with a missed limit", text)
        self.assertIn("a_up_unresolved", text.split("| ff/125C/3.30V |")[1].splitlines()[0])

    def test_missing_and_null_strobe_timings_make_the_point_incomplete(self):
        valid = trip_model.rows(trip_model.model(0.0005, 0.0))
        path = self.trip_report(valid)
        report = json.loads(path.read_bytes())
        corner, = report["corners"]
        cases = [(name, missing) for name in trip_model.TIMINGS for missing in (True, False)]
        report["corners"] = []
        for (name, missing), (p, t, v) in zip(cases, record_subblocks.GRID):
            rows = [row for row in valid if row["name"] != name]
            if not missing:
                rows.append({"name": name, "unit": "s", "status": "pass", "value": None})
            report["corners"].append(dict(corner, corner_id=f"{p}/{v:.3f}V/{t}C", process=p,
                                          temperature_c=t, supply_v={"vdd": v}, measurements=rows))
        path.write_text(json.dumps(report))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("comparator_trip", str(path)), 1)
        text = self.record("comparator_trip", "comparator")
        self.assertIn("0/45 points graded, 8 incomplete, 0 with a missed limit", text)
        for name, missing in cases:
            reason = f"expected {name} in s" if missing else f"no value for {name}"
            self.assertIn(f"INCOMPLETE ({reason})", text)

    def test_the_legacy_archive_replays_only_with_its_original_read_times(self):
        # the committed request runs a finer step than that report: it is refused
        with self.assertRaisesRegex(SystemExit, "legacy comparator_trip acquisition differs"):
            record_subblocks.main("comparator_trip", str(self.legacy))
        self.use_original_request()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("comparator_trip", str(self.legacy)), 1)
        text = self.record("comparator_trip", "comparator")
        self.assertIn("pinned legacy report and acquisition digests", text)
        self.assertIn("FAIL (5/45 points, 1 with a missed limit, 40 run problems)", text)
        with mock.patch.object(trip_model.trip_bench, "READ_S", 5e-9):
            self.request_path.write_text(json.dumps(trip_model.trip_bench.request()))
        with self.assertRaisesRegex(SystemExit, "legacy comparator_trip acquisition differs"):
            record_subblocks.main("comparator_trip", str(self.legacy))

    def test_a_bound_archive_replays_only_with_its_own_transient(self):
        # the 45-point report bound its acquisition at 0.5 ns; the committed request runs 0.1 ns
        bound = (REPO / "sim" / "comparator" / "records" / "20261226-203419-3105abf-comparator_trip.report.json.gz")
        with self.assertRaisesRegex(SystemExit, "archived comparator_trip acquisition differs"):
            record_subblocks.main("comparator_trip", str(bound))
        self.use_original_request()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("comparator_trip", str(bound)), 1)
        text = self.record("comparator_trip", "comparator")
        self.assertIn("verified against generated corner decks when archived", text)
        self.assertIn("FAIL (45/45 points, 16 with a missed limit, 0 run problems)", text)
        self.assertIn("- **Batch jobs**: `klt-sim-c12a80749596`, `klt-sim-c8dbd4d8e234`, "
                      "`klt-sim-65a5fced6794` (3 shards)", text)

    def test_raw_and_archived_reports_reject_a_different_observed_vector(self):
        measurements = trip_model.rows(trip_model.model(0.0005, 0.0))
        raw = self.trip_report(measurements)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("comparator_trip", str(raw)), 1)
        archive, = (self.root / "sim/comparator/records").glob("*.report.json.gz")
        saved = json.loads(gzip.decompress(archive.read_bytes()))
        self.assertIn("comparator_trip_acquisition", saved)
        self.assertNotIn("artifacts", saved["corners"][0])
        request = json.loads(self.request_path.read_bytes())
        card = request["measurements"][0]
        card["spice"] = card["spice"].replace("v(qan)", "v(qbn)")
        self.request_path.write_text(json.dumps(request))
        for payload in (raw, archive):
            with self.subTest(payload=payload.name), self.assertRaisesRegex(SystemExit, "acquisition .*differs"):
                record_subblocks.main("comparator_trip", str(payload))

    def test_a_bound_archive_can_be_regraded_with_new_limits(self):
        raw = self.trip_report(trip_model.rows(trip_model.model(0.0005, 0.0)))
        request = json.loads(self.request_path.read_bytes())
        request["measurements"][0]["limits"] = {"min": 0.1}
        self.request_path.write_text(json.dumps(request))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_subblocks.main("comparator_trip", str(raw)), 1)
        text = self.record("comparator_trip", "comparator")
        self.assertIn("1/45 points, 1 with a missed limit, 44 run problems", text)
        self.assertIn("| a_up0_m100 |  |", text)
        archive, = (self.root / "sim/comparator/records").glob("*.report.json.gz")
        saved = json.loads(gzip.decompress(archive.read_bytes()))
        saved["corners"][0]["measurements"][0]["status"] = "fail"
        saved["corners"][0]["status"] = "fail"
        archive.write_bytes(gzip.compress(json.dumps(saved).encode()))
        request["measurements"][0]["limits"] = {"max": 0.1}
        self.request_path.write_text(json.dumps(request))
        with (mock.patch.object(record_subblocks.subprocess, "run", return_value=(
                  subprocess.CompletedProcess((), 0, stdout="regrade\n"))),
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(record_subblocks.main("comparator_trip", str(archive)), 1)
        regraded, = (self.root / "sim/comparator/records").glob("*-regrade-*.md")
        self.assertIn("1/45 points, 0 with a missed limit, 44 run problems", regraded.read_text())


if __name__ == "__main__":
    unittest.main()
