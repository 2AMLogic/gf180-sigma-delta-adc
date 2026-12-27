"""``sim/record_pcm.py``: the ``pcm_capture`` deck-list report to a record."""

import ast
import contextlib
import gzip
import io
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modulator"))
import pcm_capture  # noqa: E402
import pcm_eval  # noqa: E402
import noise_budget  # noqa: E402
import record_pcm  # noqa: E402
from test_pcm import sigma_delta  # noqa: E402
from test_pcm_capture import capture_text, consistent_x2  # noqa: E402
from test_record_subblocks import STAMP, stamped  # noqa: E402

VDD = {"tt_27C_3v30": 3.3, "ss_125C_2v97": 2.97, "ff_-40C_3v63": 3.63}
REAL_BENCH = pcm_capture.BENCH  # the two-job tests point pcm_capture.BENCH at a temporary copy
# a fleet worker's environment, as a collected deck-list report carries it: the PDK it ran by stamp
# (a deck-list report has no ``provenance`` block) and no engine build comparison
WORKER = {"pdk_stamp_comparison": {"status": "match"},
          "pdk": {"variant": "gf180mcuD", "root": "/opt/pdk", "stamp_text": "open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"}}
STDOUT = """Doing analysis at TEMP = 27.000000 and TNOM = 27.000000

  Measurements for Transient Analysis

capture_end_s       =  {end:.12e} at=  {end:.12e}
x1_max              =  1.000000000000e+00 at=  1.000000000000e-05
x1_min              = -1.000000000000e+00 at=  2.000000000000e-05
x2_max              =  3.000000000000e-01 at=  1.000000000000e-05
x2_min              = -3.000000000000e-01 at=  2.000000000000e-05
idd_avg             = -6.500000000000e-04 from=  9.785620000000e-06 to=  {end:.12e}
"""


class Module(unittest.TestCase):
    def test_no_top_level_definition_is_shadowed(self):
        # a second definition silently replaces the first, leaving an integrity gate that never runs
        tree = ast.parse(Path(record_pcm.__file__).read_text())
        names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [])


class MeasurementsTest(unittest.TestCase):
    def test_every_card_is_read_and_a_double_run_reads_its_last_block(self):
        block = STDOUT.format(end=1e-3)
        twice = block + block.replace("1.000000000000e+00 at", "2.000000000000e+00 at")
        m = record_pcm.measurements(twice)
        self.assertEqual(m["x1_max"], 2.0)
        self.assertEqual(m["capture_end_s"], 1e-3)
        self.assertEqual(m["idd_avg"], -6.5e-4)
        self.assertEqual(set(m), set(record_pcm.MEAS))

    def test_a_card_ngspice_did_not_answer_is_none(self):
        m = record_pcm.measurements(STDOUT.format(end=1e-3).replace("x2_max              =  3.000000000000e-01 at=  1.000000000000e-05\n", "Error: measure  x2_max  max(TRIG) : no such vector as 'v(x2)'\n"))
        self.assertIsNone(m["x2_max"])
        self.assertEqual(m["x2_min"], -0.3)
        self.assertIsNone(record_pcm.measurements("")["capture_end_s"])

    def test_a_reached_end_is_the_exact_instant_ngspice_prints(self):
        # the 64-clock local probe of the two-job decks: the tail reached its end and printed it exactly
        # (measureprec 12, 13 significant digits), while the binary difference of the deck's instants sat an ulp above it
        self.assertGreater(pcm_capture.stop_s(64) - pcm_capture.t_a(32), record_pcm.instant_s(31))
        self.assertTrue(record_pcm.reached(float(f"{record_pcm.instant_s(31):.12e}"), 31))
        self.assertFalse(record_pcm.reached(math.nextafter(record_pcm.instant_s(31), 0.0), 31))  # an ulp short is short
        self.assertFalse(record_pcm.reached(record_pcm.instant_s(30), 31))  # a clock short
        self.assertFalse(record_pcm.reached(None, 31))
        # the record's three instants print without loss, so the strict comparison holds for them
        for periods in (pcm_capture.FIRST_SAMPLE + pcm_capture.CLOCKS - 1, pcm_capture.FIRST_SAMPLE + pcm_capture.HEAD_CLOCKS,
                        pcm_capture.CLOCKS - 1 - pcm_capture.HEAD_CLOCKS):
            instant = record_pcm.instant_s(periods)
            self.assertEqual(float(f"{instant:.12e}"), instant)
            self.assertEqual(Decimal(periods) * Decimal(repr(pcm_capture.PERIOD_S)), Decimal(periods) / Decimal(4096000))


class RecordPcmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.artifacts = self.root / "out"
        self.records = self.root / "records"
        for patcher in (mock.patch.object(record_pcm.subprocess, "run", return_value=(
                subprocess.CompletedProcess((), 0, stdout="abc1234\n"))),):
            patcher.start()
            self.addCleanup(patcher.stop)
        _, self.decks, self.includes = record_pcm.committed()
        self.units = {}

    def unit(self, anchor_id, clocks, **overrides):
        """One unit's evidence for ``clocks`` post-reset decisions of an ideal -3 dBFS loop."""
        vdd = VDD[anchor_id]
        bits = sigma_delta(2 * pcm_capture.PEAK_V / 2.0, clocks, 1 / 4096)
        x2 = consistent_x2(bits)
        # the deck decides against its own input once per 4096 clocks, by 20 mV
        x2[::4096] = [-v for v in x2[::4096]]
        capture = capture_text(bits, high=vdd, x2=x2)
        end = (pcm_capture.FIRST_SAMPLE + clocks - 1) * pcm_capture.PERIOD_S
        folder = self.artifacts / anchor_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "bits.txt").write_text(capture)
        (folder / "stdout.bin").write_text(STDOUT.format(end=end))
        unit = {"id": anchor_id, "status": "pass", "exit_code": 0, "deck": next(a[4] for a in pcm_capture.ANCHORS if a[0] == anchor_id),
                "deck_sha256": record_pcm.sha(self.decks[anchor_id]), "stdout": f"{anchor_id}/stdout.bin",
                "outputs": ["bits.txt"], "missing_outputs": [],
                "output_sha256": {"bits.txt": record_pcm.sha(capture.encode())},
                "include_sha256": dict(self.includes)}
        unit.update(overrides)
        self.units[anchor_id] = unit
        return bits, capture

    def report(self):
        """The deck-list report of the units built so far."""
        return {
            "schema_version": 4, "mode": "decks", "backend": "batch", "engine": "ngspice", "status": "pass",
            "unit_count": len(self.units), "units": list(self.units.values()),
            "outdir": {"path": None, "scope": "external"},
            "environment": {"engine": "ngspice", "engine_version": "47", "engine_host": "worker", "klt_version": "0.10.14.dev18",
                            "remote": {"job_id": "klt-sim-0123456789ab", "client_klt_version": "0.10.14.dev20",
                                       "worker_environment": WORKER}}}

    def record(self):
        report = self.root / "report.json"
        report.write_text(json.dumps(self.report()))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = record_pcm.main(str(report), str(self.artifacts), self.records)
        text = out.getvalue().strip()
        files = list(self.records.glob("*.md"))
        self.assertEqual(len(files), 1, text)
        return rc, files[0].read_text(), files[0].name

    def test_a_full_capture_at_every_anchor_passes_with_the_graded_figures(self):
        expected = {}
        for anchor_id, _, _, vdd, _ in pcm_capture.ANCHORS:
            bits, capture = self.unit(anchor_id, pcm_capture.CLOCKS)
            expected[anchor_id] = pcm_eval.capture_figures(capture, vdd, pcm_capture.RESET_S, pcm_capture.RECORD_WORDS,
                                                           steps=pcm_capture.CAPTURE_STEPS)
        rc, text, name = self.record()
        self.assertEqual(rc, 0)
        self.assertIn("PASS (3/3 anchors graded, 0 incomplete, 0 run problems)", text)
        self.assertIn("coherent tone bin 16 of 512 at 32 kS/s", text)
        self.assertIn("- **Batch job**: `klt-sim-0123456789ab`", text)
        # the PDK by the worker's stamp and both klt versions; a deck-list report carries no engine build comparison
        self.assertIn("- **PDK**: gf180mcuD, `\"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7\"` (worker stamp vs client: match)", text)
        self.assertIn("; klt `0.10.14.dev18` on the worker, `0.10.14.dev20` on the client", text)
        self.assertNotIn("worker build vs client", text)
        self.assertIn("**Decision accounting**: the capture also reads the comparator's input `x2`", text)
        # every budget term beside the residual, with its basis, and the estimate labelled as one
        terms = noise_budget.terms()
        for name_, (v, basis) in terms.items():
            self.assertIn(f"`{name_}` {v:.4g} V^2 ({math.sqrt(v) * 1e6:.1f} uV rms; {basis})", text)
        self.assertIn(f"RSS {noise_budget.total_v2():.4g} V^2 ({math.sqrt(noise_budget.total_v2()) * 1e6:.1f} uV rms)", text)
        self.assertIn("`sndr_with_noise_budget_db` is an estimate", text)
        self.assertIn(f"`sim/modulator/testbench/{pcm_capture.ANCHORS[0][4]}` sha256 `{record_pcm.sha(self.decks['tt_27C_3v30'])}`", text)
        self.assertIn("reuse.lock.json", text)
        self.assertIn("sha256", text)
        rows = {line.split("|")[1].strip(): line for line in text.split("## Every point")[1].splitlines()
                if line.startswith("| ") and "Anchor" not in line}
        for anchor_id, fig in expected.items():
            cells = [c.strip() for c in rows[anchor_id].strip("|").split("|")][1:]
            self.assertEqual(len(cells), len(record_pcm.FIGURES))
            self.assertEqual(int(cells[0]), pcm_capture.CLOCKS)
            self.assertEqual((cells[1], cells[2], cells[3]), ("512", "16", f"{pcm_capture.stop_s(pcm_capture.CLOCKS) * 1e3:.6g}"))
            self.assertEqual(int(cells[4]), -(-pcm_capture.CLOCKS // 4096))
            self.assertEqual(float(cells[5]), 100.0)  # the misdecided |x2| in mV
            self.assertEqual(float(cells[6]), float(f"{fig['qd_sndr_db']:.6g}"))
            self.assertEqual(float(cells[8]), float(f"{fig['qd_sfdr_db']:.6g}"))
            self.assertEqual(float(cells[11]), float(f"{fig['sndr_with_noise_budget_db']:.6g}"))
            self.assertEqual(float(cells[13]), -1.0)  # x1_min in V
            self.assertEqual(float(cells[16]), -0.65)  # idd_avg in mA
        self.assertTrue((self.records / name.replace(".md", ".report.json.gz")).exists())
        self.assertTrue((self.records / name.replace(".md", ".report.json.gz")).read_bytes()[:2] == b"\x1f\x8b")

    def test_a_short_capture_is_incomplete_at_every_anchor(self):
        for anchor_id, *_ in pcm_capture.ANCHORS:
            self.unit(anchor_id, 422)
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (0/3 anchors graded, 3 incomplete, 3 run problems)", text)
        self.assertEqual(text.count("INCOMPLETE (capture_end_s="), 3)
        self.assertIn("(requires 0.016509765625 s)", text)
        self.assertIn("not graded)", text)

    def test_a_full_capture_with_unreadable_comparator_input_is_incomplete(self):
        with mock.patch(f"{__name__}.consistent_x2", return_value=[float("nan")] * pcm_capture.CLOCKS):
            self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn("| tt_27C_3v30 | INCOMPLETE (non-finite x2", text)

    def test_a_unit_that_failed_or_brought_nothing_home_is_incomplete(self):
        for anchor_id, *_ in pcm_capture.ANCHORS:
            self.unit(anchor_id, pcm_capture.CLOCKS)
        self.units["ss_125C_2v97"].update(status="timeout", exit_code=None)
        self.units["ff_-40C_3v63"].update(outputs=[], missing_outputs=["bits.txt"])
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (1/3 anchors graded, 2 incomplete, 2 run problems)", text)
        self.assertIn("INCOMPLETE (unit status timeout (exit None))", text)
        self.assertIn("INCOMPLETE (no bits.txt came home (missing: ['bits.txt']))", text)
        self.assertEqual(text.split("## Every point")[1].count("| tt_27C_3v30 |"), 1)

    def test_a_missing_unit_is_missing(self):
        self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (1/3 anchors graded, 0 incomplete, 2 run problems)", text)
        self.assertEqual(text.split("## Every point")[1].count("| MISSING |"), 2)

    def test_a_longer_capture_is_not_the_record_either(self):
        # 529 words grade, but the record is the 67,584 clocks the decks run
        self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        longer_clocks = pcm_capture.CLOCKS + pcm_capture.FRAME
        self.unit("ss_125C_2v97", longer_clocks)
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn(f"INCOMPLETE ({longer_clocks} post-reset clocks (requires {pcm_capture.CLOCKS}))", text)

    def test_the_raw_and_archived_forms_of_a_report_give_one_record(self):
        """``report.json`` and its archive give one verdict and one pair of files, for a full
        capture and for a short one; the raw form keeps the report's own key order, the
        archive's are sorted, and each pair goes to its own directory."""
        self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        self.unit("ss_125C_2v97", 422)
        report = self.root / "report.json"
        report.write_text(json.dumps(self.report()))
        archived = self.root / "pcm_capture.report.json.gz"
        archived.write_bytes(gzip.compress(json.dumps(self.report(), sort_keys=True).encode(), mtime=0))
        pairs = []
        for path in (report, archived):
            records = self.root / f"records-{path.suffix.strip('.')}"
            with stamped(record_pcm), contextlib.redirect_stdout(io.StringIO()) as out:
                rc = record_pcm.main(str(path), str(self.artifacts), records)
            markdown, = records.glob("*.md")
            archive = markdown.with_name(markdown.name.removesuffix(".md") + ".report.json.gz")
            pairs.append((rc, out.getvalue(), sorted(p.name for p in records.iterdir()),
                          markdown.read_text(), archive.read_bytes()))
        rc, printed, files, text, archived_bytes = pairs[0]
        self.assertEqual(pairs[0], pairs[1])
        rid = f"{STAMP}-abc1234-pcm_capture"
        self.assertEqual((rc, printed, files), (1, f"FAIL: sim/modulator/records/{rid}.md\n", [f"{rid}.md", f"{rid}.report.json.gz"]))
        self.assertIn("FAIL (1/3 anchors graded, 1 incomplete, 2 run problems)", text)
        self.assertIn(f"| tt_27C_3v30 | {pcm_capture.CLOCKS} |", text)
        self.assertEqual(json.loads(gzip.decompress(archived_bytes))["unit_count"], 2)

    def test_a_capture_or_deck_that_is_not_what_was_committed_is_refused(self):
        self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        self.unit("ss_125C_2v97", pcm_capture.CLOCKS, output_sha256={"bits.txt": "0" * 64})
        self.unit("ff_-40C_3v63", pcm_capture.CLOCKS, deck_sha256="f" * 64)
        bad_digest, bad_deck = dict(self.units), dict(self.units)
        del bad_deck["ss_125C_2v97"]
        for units, message in ((bad_digest, "bits.txt differs from its recorded digest"),
                               (bad_deck, "did not run the committed deck (deck digest differs)")):
            self.units = units
            with self.assertRaisesRegex(SystemExit, re.escape(message)):
                self.record()
            self.assertFalse(self.records.exists() and list(self.records.glob("*.md")))

    def test_an_unrelated_netlist_or_a_stale_deck_is_refused(self):
        self.unit("tt_27C_3v30", pcm_capture.CLOCKS)
        self.units["tt_27C_3v30"]["include_sha256"] = dict(self.includes, **{"sd_mod.spice": "0" * 64})
        with self.assertRaisesRegex(SystemExit, "include closure differs from the committed netlists"):
            self.record()
        with mock.patch.object(pcm_capture, "deck", return_value="* stale\n"):
            self.units["tt_27C_3v30"]["include_sha256"] = dict(self.includes)
            with self.assertRaisesRegex(SystemExit, "is not what sim/modulator/pcm_capture.py writes"):
                self.record()
        self.assertFalse(self.records.exists() and list(self.records.glob("*.md")))

    def test_a_taken_record_id_keeps_the_first_pair(self):
        """A second record of the same id, from a later report, changes neither file of the
        first, and a Markdown whose archive is gone is taken too."""
        self.unit("tt_27C_3v30", 422)
        report = self.root / "report.json"
        report.write_text(json.dumps(self.report()))
        with stamped(record_pcm), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(record_pcm.main(str(report), str(self.artifacts), self.records), 1)
        first = {p.name: p.read_bytes() for p in self.records.iterdir()}
        rid = f"{STAMP}-abc1234-pcm_capture"
        self.assertEqual(sorted(first), [f"{rid}.md", f"{rid}.report.json.gz"])
        self.unit("ss_125C_2v97", 422)
        report.write_text(json.dumps(self.report()))
        with (stamped(record_pcm), contextlib.redirect_stdout(io.StringIO()),
              self.assertRaises(FileExistsError)):
            record_pcm.main(str(report), str(self.artifacts), self.records)
        self.assertEqual({p.name: p.read_bytes() for p in self.records.iterdir()}, first)
        (self.records / f"{rid}.report.json.gz").unlink()
        with (stamped(record_pcm), contextlib.redirect_stdout(io.StringIO()),
              self.assertRaises(FileExistsError)):
            record_pcm.main(str(report), str(self.artifacts), self.records)
        self.assertEqual((self.records / f"{rid}.md").read_bytes(), first[f"{rid}.md"])

    def two_job(self, anchor_id, state_t=None, tail_from=None, seam_v=0.0):
        """Round A's head and state units and round B's tail unit for one anchor, from one
        ideal -3 dBFS capture of the whole record; returns ``round_a`` and ``round_b`` unit lists."""
        vdd = VDD[anchor_id]
        section, temperature_c = next((a[1], a[2]) for a in pcm_capture.ANCHORS if a[0] == anchor_id)
        bits = sigma_delta(2 * pcm_capture.PEAK_V / 2.0, pcm_capture.CLOCKS, 1 / 4096)
        x2 = consistent_x2(bits)
        x2[::4096] = [-v for v in x2[::4096]]
        whole = capture_text(bits, high=vdd, x2=x2).splitlines(keepends=True)
        steps, k = pcm_capture.CAPTURE_STEPS, pcm_capture.FIRST_SAMPLE + pcm_capture.HEAD_CLOCKS
        t_a = pcm_capture.t_a(pcm_capture.HEAD_CLOCKS)
        tail_stop = pcm_capture.stop_s(pcm_capture.CLOCKS) - t_a
        head, tail = "".join(whole[:k * steps + 1]), whole[k * steps:]
        step = pcm_capture.PERIOD_S / steps
        tail = [f"{r * step:.12e} {row.split()[1]} {r * step:.12e} {row.split()[3]}\n" for r, row in enumerate(tail)]
        if seam_v:
            cells = tail[0].split()
            cells[3] = f"{float(cells[3]) + seam_v:.12e}"
            tail[0] = " ".join(cells) + "\n"
        tail = "".join(tail)
        # the state at the splice: two points, the last at t_a (or elsewhere, to be refused)
        names = ["time", "v(xmod.s1n)", "i(v.dd)", "v(q)"]
        points = [[0.0, 0.0, 0.0, 0.0], [t_a if state_t is None else state_t, 0.1, 1e-3, 3.3]]
        state = (f"Title: s\nPlotname: Transient Analysis\nFlags: real\nNo. Variables: {len(names)}\nNo. Points: 2\nVariables:\n"
                 + "".join(f"\t{i}\t{n}\t{'time' if i == 0 else 'voltage'}\n" for i, n in enumerate(names))
                 + "Binary:\n").encode() + b"".join(struct.pack(f"<{len(names)}d", *q) for q in points)
        ic = pcm_capture.read_state(state)[1]
        tail_deck = (pcm_capture.tail_deck(section, temperature_c, vdd, pcm_capture.HEAD_CLOCKS, pcm_capture.CLOCKS, ic)
                     if tail_from is None else pcm_capture.tail_deck(section, temperature_c, vdd, pcm_capture.HEAD_CLOCKS, pcm_capture.CLOCKS, tail_from)).encode()
        tb = self.root / "tb"
        tb.mkdir(exist_ok=True)
        (tb / "sd_mod_ideal_clk.spice").write_bytes((REAL_BENCH / "sd_mod_ideal_clk.spice").read_bytes())
        for a, *_ in pcm_capture.ANCHORS:  # the recorder verifies every anchor's head and state deck
            for part in ("head", "state"):
                (tb / pcm_capture.segment_name(a, part)).write_bytes((REAL_BENCH / pcm_capture.segment_name(a, part)).read_bytes())
        (tb / pcm_capture.segment_name(anchor_id, "tail")).write_bytes(tail_deck)
        (tb / "pcm_capture_b.request.json").write_text(json.dumps(pcm_capture.request_b(), indent=1) + "\n")
        for patcher in (mock.patch.object(pcm_capture, "BENCH", tb), mock.patch.object(pcm_capture, "ROUND_B", tb / "pcm_capture_b.request.json")):
            patcher.start()
            self.addCleanup(patcher.stop)

        def unit(name, deck, folder, output, data, stdout, request_deck):
            (self.artifacts / name).mkdir(parents=True, exist_ok=True)
            (self.artifacts / name / output).write_bytes(data)
            (self.artifacts / name / "stdout.bin").write_text(stdout)
            return {"id": name, "status": "pass", "exit_code": 0, "deck": request_deck, "deck_sha256": record_pcm.sha(deck),
                    "stdout": f"{name}/stdout.bin", "outputs": [output], "missing_outputs": [],
                    "output_sha256": {output: record_pcm.sha(data)}, "include_sha256": dict(self.includes)}

        section, temperature_c = next((a[1], a[2]) for a in pcm_capture.ANCHORS if a[0] == anchor_id)
        round_a = [unit(f"{anchor_id}_head", record_pcm.committed_two_job()[1][anchor_id], anchor_id, "bits.txt", head.encode(),
                        STDOUT.format(end=t_a), pcm_capture.segment_name(anchor_id, "head")),
                   unit(f"{anchor_id}_state", record_pcm.committed_two_job()[2][anchor_id], anchor_id, pcm_capture.STATE_FILE, state,
                        STDOUT.format(end=t_a), pcm_capture.segment_name(anchor_id, "state"))]
        round_b = [unit(f"{anchor_id}_tail", tail_deck, anchor_id, "bits.txt", tail.encode(),
                        STDOUT.format(end=tail_stop), pcm_capture.segment_name(anchor_id, "tail"))]
        return round_a, round_b, state

    @staticmethod
    def decks_report(units, job):
        return {"schema_version": 4, "mode": "decks", "backend": "batch", "engine": "ngspice", "status": "pass",
                "unit_count": len(units), "units": units, "outdir": {"path": None, "scope": "external"},
                "environment": {"engine": "ngspice", "engine_version": "47", "engine_host": "worker", "klt_version": "0.10.14.dev18",
                                "remote": {"job_id": job, "client_klt_version": "0.10.14.dev20",
                                           "worker_environment": WORKER}}}

    def two_job_record(self, round_a, round_b):
        self.artifacts.mkdir(exist_ok=True)
        a, b = self.artifacts / "round-a.json", self.root / "round-b.json"  # round A's artifacts sit beside its report
        a.write_text(json.dumps(self.decks_report(round_a, "klt-sim-0000000000aa")))
        b.write_text(json.dumps(self.decks_report(round_b, "klt-sim-0000000000bb")))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = record_pcm.main(str(b), str(self.artifacts), self.records, str(a))
        files = list(self.records.glob("*.md"))
        self.assertEqual(len(files), 1, out.getvalue())
        return rc, files[0].read_text(), files[0].name

    def test_a_capture_that_spans_two_jobs_grades_as_one(self):
        rounds = [self.two_job(a[0]) for a in pcm_capture.ANCHORS]
        rc, text, name = self.two_job_record([u for r in rounds for u in r[0]], [u for r in rounds for u in r[1]])
        self.assertEqual(rc, 0)
        self.assertIn("PASS (3/3 anchors graded, 0 incomplete, 0 run problems)", text)
        self.assertIn("- **Batch jobs**: round A `klt-sim-0000000000aa`; round B `klt-sim-0000000000bb`", text)
        self.assertIn(f"in two jobs: a head deck to the splice {pcm_capture.ns(pcm_capture.t_a(pcm_capture.HEAD_CLOCKS))} and a tail", text)
        self.assertIn("- Grading requests `sim/modulator/testbench/pcm_capture_a.request.json` sha256 `"
                      + record_pcm.sha(pcm_capture.ROUND_A.read_bytes()) + "`; `sim/modulator/testbench/pcm_capture_b.request.json`", text)
        for a, *_ in pcm_capture.ANCHORS:
            for part in ("head", "state", "tail"):
                self.assertIn(f"`sim/modulator/testbench/{pcm_capture.segment_name(a, part)}` sha256 `", text)
        # the figures are those of the one-job capture of the same loop, and the archive holds both rounds and the states
        rows = {line.split("|")[1].strip(): line for line in text.split("## Every point")[1].splitlines()
                if line.startswith("| ") and "Anchor" not in line}
        cells = [c.strip() for c in rows["tt_27C_3v30"].strip("|").split("|")][1:]
        self.assertEqual((cells[0], cells[1], cells[2], cells[3]), (str(pcm_capture.CLOCKS), "512", "16", f"{pcm_capture.stop_s(pcm_capture.CLOCKS) * 1e3:.6g}"))
        self.assertEqual(int(cells[4]), -(-pcm_capture.CLOCKS // 4096))
        self.assertEqual(float(cells[16]), -0.65)
        archive = json.loads(gzip.decompress((self.records / name.replace(".md", ".report.json.gz")).read_bytes()))
        self.assertEqual(sorted(archive), ["round_a", "round_b", "states_hex", "unit_records"])
        self.assertEqual(archive["states_hex"]["tt_27C_3v30"], rounds[0][2].hex())
        self.assertEqual(archive["unit_records"], {})  # the reports carried every unit's content hashes
        self.assertIn("- **Unit records**: the report carries each graded unit's content hashes itself; no completion record was read", text)

    def collected(self, unit, output="bits.txt", **overrides):
        """Report unit ``unit`` as a client collects it from the fleet: its content hashes
        ``null`` in the report and held by the completion record the worker wrote beside its
        outputs (``<unit>/unit.json``), which is returned."""
        data = (self.artifacts / unit["id"] / output).read_bytes()
        record = {"record_version": 1,
                  "key": {"engine": "ngspice", "deck": unit["deck"], "deck_sha256": unit["deck_sha256"], "inputs": {},
                          "includes": unit["include_sha256"], "outputs": sorted(unit["outputs"]), "timeout_s": 7100.0},
                  "output_sha256": {output: record_pcm.sha(data)},
                  "result": {k: v for k, v in unit.items() if k not in ("output_sha256", "input_sha256", "include_sha256")}}
        record.update(overrides)
        (self.artifacts / unit["id"] / record_pcm.UNIT_RECORD).write_text(json.dumps(record))
        unit.update(output_sha256={output: None}, input_sha256=None, include_sha256=None, stdout_sha256=None, stderr_sha256=None)
        return record

    def test_units_collected_from_the_fleet_bind_through_their_completion_records(self):
        """A fleet report carries no content hashes; the units' ``unit.json`` records bind the
        graded capture to the committed netlists and to the file on disk, and are archived."""
        expected, records = {}, {}
        for anchor_id, _, _, vdd, _ in pcm_capture.ANCHORS:
            _, capture = self.unit(anchor_id, pcm_capture.CLOCKS)
            expected[anchor_id] = pcm_eval.capture_figures(capture, vdd, pcm_capture.RESET_S, pcm_capture.RECORD_WORDS,
                                                           steps=pcm_capture.CAPTURE_STEPS)["qd_sndr_db"]
            records[anchor_id] = self.collected(self.units[anchor_id])
        rc, text, name = self.record()
        self.assertEqual(rc, 0)
        self.assertIn("PASS (3/3 anchors graded, 0 incomplete, 0 run problems)", text)
        rows = {line.split("|")[1].strip(): line for line in text.split("## Every point")[1].splitlines()
                if line.startswith("| ") and "Anchor" not in line}
        for anchor_id, sndr in expected.items():
            cells = [c.strip() for c in rows[anchor_id].strip("|").split("|")][1:]
            self.assertEqual(float(cells[6]), float(f"{sndr:.6g}"))
            self.assertIn(f"`{anchor_id}` unit.json sha256 `{record_pcm.sha(json.dumps(records[anchor_id], sort_keys=True).encode())}`, "
                          f"`bits.txt` `{records[anchor_id]['output_sha256']['bits.txt']}`", text)
        self.assertIn("- **Unit records**: the report carries no content hashes for a unit the client collected from the fleet", text)
        archive = json.loads(gzip.decompress((self.records / name.replace(".md", ".report.json.gz")).read_bytes()))
        self.assertEqual(archive["unit_records"], records)
        self.assertIsNone(archive["units"][0]["include_sha256"])  # the report is archived as collected

    def test_a_two_job_capture_collected_from_the_fleet_grades_as_one(self):
        rounds = [self.two_job(a[0]) for a in pcm_capture.ANCHORS]
        round_a = [u for r in rounds for u in r[0]]
        round_b = [u for r in rounds for u in r[1]]
        self.records = self.root / "reference"
        rc, reference, _ = self.two_job_record([dict(u) for u in round_a], [dict(u) for u in round_b])
        self.assertEqual(rc, 0)
        for unit in round_a + round_b:
            output = pcm_capture.STATE_FILE if unit["id"].endswith("_state") else "bits.txt"
            self.collected(unit, output)
        self.records = self.root / "collected"
        rc, text, name = self.two_job_record(round_a, round_b)
        self.assertEqual(rc, 0)
        self.assertEqual(text.split("## Every point")[1], reference.split("## Every point")[1])
        self.assertEqual(text.count("` unit.json sha256 `"), 9)
        archive = json.loads(gzip.decompress((self.records / name.replace(".md", ".report.json.gz")).read_bytes()))
        self.assertEqual(sorted(archive["unit_records"]), sorted(u["id"] for u in round_a + round_b))
        self.assertEqual(archive["unit_records"]["ss_125C_2v97_state"]["output_sha256"], {pcm_capture.STATE_FILE: record_pcm.sha(rounds[1][2])})

    def test_a_collected_unit_without_its_own_completion_record_is_refused(self):
        for anchor_id, *_ in pcm_capture.ANCHORS:
            self.unit(anchor_id, pcm_capture.CLOCKS)
            self.collected(self.units[anchor_id])
        self.unit("ff_-40C_3v63", pcm_capture.CLOCKS)
        good = self.collected(self.units["ff_-40C_3v63"])
        path = self.artifacts / "ff_-40C_3v63" / record_pcm.UNIT_RECORD
        foreign = dict(good, result=dict(good["result"], id="tt_27C_3v30"))
        other_deck = json.loads(json.dumps(good))
        other_deck["key"]["deck_sha256"] = "f" * 64
        other_includes = json.loads(json.dumps(good))
        other_includes["key"]["includes"] = dict(self.includes, **{"sd_mod.spice": "0" * 64})
        other_status = json.loads(json.dumps(good))
        other_status["result"]["status"] = "timeout"
        for content, message in ((None, "ff_-40C_3v63: the report carries no content hashes and its unit.json is missing or unreadable"),
                                 (json.dumps(foreign), "ff_-40C_3v63: unit.json is not this unit's completion record"),
                                 (json.dumps(other_deck), "ff_-40C_3v63: unit.json is not this unit's completion record"),
                                 (json.dumps(other_status), "ff_-40C_3v63: unit.json is not this unit's completion record"),
                                 (json.dumps(other_includes), "ff_-40C_3v63: the unit's include closure differs from the committed netlists")):
            if content is None:
                path.unlink()
            else:
                path.write_text(content)
            with self.assertRaisesRegex(SystemExit, re.escape(message)):
                self.record()
            self.assertFalse(self.records.exists() and list(self.records.glob("*.md")))
        # the record's digest of the capture binds the file on disk
        path.write_text(json.dumps(good))
        (self.artifacts / "ff_-40C_3v63" / "bits.txt").write_text((self.artifacts / "ff_-40C_3v63" / "bits.txt").read_text() + "\n")
        with self.assertRaisesRegex(SystemExit, "ff_-40C_3v63: bits.txt differs from its recorded digest"):
            self.record()
        self.assertFalse(self.records.exists() and list(self.records.glob("*.md")))

    def test_a_collected_unit_that_failed_without_a_completion_record_is_incomplete(self):
        """A unit the job's ceiling killed wrote no completion record; it is incomplete, as a
        failed unit whose hashes the report carries is, and the other anchors still grade."""
        for anchor_id, *_ in pcm_capture.ANCHORS:
            self.unit(anchor_id, pcm_capture.CLOCKS)
            self.collected(self.units[anchor_id])
        self.units["ss_125C_2v97"].update(status="timeout", exit_code=None, outputs=[], missing_outputs=["bits.txt"])
        (self.artifacts / "ss_125C_2v97" / record_pcm.UNIT_RECORD).unlink()
        rc, text, _ = self.record()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (2/3 anchors graded, 1 incomplete, 1 run problems)", text)
        self.assertIn("INCOMPLETE (unit status timeout (exit None))", text)

    def test_a_state_off_the_splice_is_incomplete(self):
        good = [self.two_job(a[0]) for a in pcm_capture.ANCHORS]
        # the slow anchor's state deck stopped one clock short of the splice
        off = self.two_job("ss_125C_2v97", state_t=pcm_capture.t_a(pcm_capture.HEAD_CLOCKS) - pcm_capture.PERIOD_S)
        round_a = [u for r in good for u in r[0] if not u["id"].startswith("ss_")] + off[0]
        rc, text, _ = self.two_job_record(round_a, [u for r in good for u in r[1]])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (2/3 anchors graded, 1 incomplete, 1 run problems)", text)
        self.assertIn("ss_125C_2v97 | INCOMPLETE (state ends at", text)
        self.assertIn("pcm_capture_ss_125C_2v97_tail.spice` (not written: no state)", text)

    def test_a_seam_that_does_not_match_is_incomplete(self):
        good = [self.two_job(a[0]) for a in pcm_capture.ANCHORS]
        seam = self.two_job("ff_-40C_3v63", seam_v=1e-3)  # the tail's first row is 1 mV off the head's last
        round_a = [u for r in good for u in r[0] if not u["id"].startswith("ff_")] + seam[0]
        round_b = [u for r in good for u in r[1] if not u["id"].startswith("ff_")] + seam[1]
        rc, text, _ = self.two_job_record(round_a, round_b)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (2/3 anchors graded, 1 incomplete, 1 run problems)", text)
        self.assertIn("ff_-40C_3v63 | INCOMPLETE (the tail's first row is not the head's last", text)

    def test_a_tail_that_did_not_restart_from_round_a_s_state_is_refused(self):
        good = [self.two_job(a[0]) for a in pcm_capture.ANCHORS]
        elsewhere = {"q": 0.0, "xmod.s1n": 0.5}
        other = self.two_job("tt_27C_3v30", tail_from=elsewhere)
        # round B's tail unit ran the deck written from another state: not the committed one
        round_b = [u for r in good for u in r[1] if not u["id"].startswith("tt_")] + other[1]
        with self.assertRaisesRegex(SystemExit, "tt_27C_3v30_tail: the unit did not run the committed deck"):
            self.two_job_record([u for r in good for u in r[0]], round_b)
        self.assertFalse(self.records.exists() and list(self.records.glob("*.md")))

    def test_only_a_deck_list_report_is_recorded(self):
        with self.assertRaisesRegex(SystemExit, "not a deck-list report"):
            record_pcm.main(str(self._write({"schema_version": 4, "mode": "corners"})), str(self.artifacts), self.records)
        with self.assertRaisesRegex(SystemExit, "error envelope"):
            record_pcm.main(str(self._write({"mode": "decks", "error": {"code": "batch_no_capacity"}})), str(self.artifacts), self.records)

    def _write(self, report):
        path = self.root / "other.json"
        path.write_text(json.dumps(report))
        return path


if __name__ == "__main__":
    unittest.main()
