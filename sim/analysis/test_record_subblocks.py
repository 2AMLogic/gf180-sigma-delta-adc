"""``record_subblocks`` reads each request, waveform, deck and include once.

A file replaced on disk after that read cannot make a record's digest differ
from the bytes its limits and figures came from (issue #22).  The recorder runs
against a temporary ROOT, so no record is written into the repository.
"""

import contextlib
import gzip
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "sim"))
import record_subblocks  # noqa: E402

PHASES = ("phi1", "phi1b", "phi1d", "phi1db", "phi2", "phi2b", "phi2d", "phi2db")
SLEW_PAYLOAD = "20261226-063448-bd63c20-ota_slew.report.json.gz"
BOM = b"\xef\xbb\xbf"


def waveform(scale):
    """A klt sim waveform JSON holding the eight clock phases, scaled by ``scale``."""
    return {"variables": [{"name": "time"}, *[{"name": f"v({p})"} for p in PHASES]],
            "points": [[t, *[scale * 3.3 * ((n + i) % 8 < 4) for i in range(8)]]
                       for n, t in enumerate((0.0, 5e-9, 10e-9, 15e-9))]}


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
            shutil.copytree(d, self.root / d.relative_to(REPO))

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
        self.assertIn(f"- `sim/ota/testbench/ota_slew.request.json` sha256 "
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
        report = self.root / "report.json"
        report.write_text(json.dumps({"corners": [corner]}))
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
        records = self.root / "sim" / "ota" / "records"
        records.mkdir(parents=True)
        name = "20261226-065003-bd63c20-ota_range.report.json.gz"
        original = (REPO / "sim" / "ota" / "records" / name).read_bytes()
        selected = records / name
        selected.write_bytes(original)
        (records / "later-ota_range.report.json.gz").write_bytes(b"unrelated newer report")
        seen = self.replace_after_first_read(selected, b"replacement")
        shard = REPO / "sim/modulator/records/20261226-134136-c85b1f8-swing_tone.report.json.gz"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("swing_tone", str(shard), selected)

        text = self.record("swing_tone", "modulator")
        self.assertEqual(seen, [selected])
        self.assertEqual(rc, 1)  # this archived shard really misses the swing limit
        self.assertIn(f"`{name}` sha256 `{hashlib.sha256(original).hexdigest()}`", text)
        old = shard.with_name(shard.name.removesuffix(".report.json.gz") + ".md").read_text()
        self.assertEqual(text.split("## Limits")[1], old.split("## Limits")[1])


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
        report = self.root / "report.json"
        report.write_text(json.dumps({"corners": corners}))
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

    def test_equal_but_short_clock_counts_fail_at_the_bench_entry_point(self):
        rc, text = self.grade(clocks=119)
        self.assertEqual(rc, 1)
        self.assertIn("| clocks |  | 120 | 120 |", text)
        self.assertIn("| clocks |  |", text.split("## Every point")[1])


class RecorderTextSemanticsTest(RecorderFixture):
    """The captured bytes are decoded as a text read of the file would decode them."""

    def dac_sign(self, wave_prefix=b""):
        """Replay a synthetic nominal DAC point with a stub reducer; (exit code, record)."""
        wave = self.root / "wave.json"
        wave.write_bytes(wave_prefix + b"{}")
        corner = {"corner_id": "typical/3.300V/27C", "process": "typical", "temperature_c": 27,
                  "supply_v": {"vdd": 3.3}, "measurements": [], "status": "pass",
                  "artifacts": {"waveform": str(wave)}}
        report = self.root / "report.json"
        report.write_text(json.dumps({"corners": [corner]}))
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


if __name__ == "__main__":
    unittest.main()
