"""``sim/record_pcm.py``: the ``pcm_capture`` deck-list report to a record."""

import contextlib
import gzip
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modulator"))
import pcm_capture  # noqa: E402
import pcm_eval  # noqa: E402
import record_pcm  # noqa: E402
from test_pcm import sigma_delta  # noqa: E402
from test_pcm_capture import capture_text, consistent_x2  # noqa: E402
from test_record_subblocks import STAMP, stamped  # noqa: E402

VDD = {"tt_27C_3v30": 3.3, "ss_125C_2v97": 2.97, "ff_-40C_3v63": 3.63}
STDOUT = """Doing analysis at TEMP = 27.000000 and TNOM = 27.000000

  Measurements for Transient Analysis

capture_end_s       =  {end:.12e} at=  {end:.12e}
x1_max              =  1.000000000000e+00 at=  1.000000000000e-05
x1_min              = -1.000000000000e+00 at=  2.000000000000e-05
x2_max              =  3.000000000000e-01 at=  1.000000000000e-05
x2_min              = -3.000000000000e-01 at=  2.000000000000e-05
idd_avg             = -6.500000000000e-04 from=  9.785620000000e-06 to=  {end:.12e}
"""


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
                            "remote": {"job_id": "klt-sim-0123456789ab", "worker_environment": {"pdk_stamp_comparison": {"status": "match"}}}}}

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
        self.assertIn("**Decision accounting**: the capture also reads the comparator's input `x2`", text)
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
