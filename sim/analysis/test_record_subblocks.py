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


def waveform(scale):
    """A klt sim waveform JSON holding the eight clock phases, scaled by ``scale``."""
    return {"variables": [{"name": "time"}, *[{"name": f"v({p})"} for p in PHASES]],
            "points": [[t, *[scale * 3.3 * ((n + i) % 8 < 4) for i in range(8)]]
                       for n, t in enumerate((0.0, 5e-9, 10e-9, 15e-9))]}


class RecorderReadsOnceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for patcher in (mock.patch.object(record_subblocks, "ROOT", self.root),
                        mock.patch.object(record_subblocks.subprocess, "run", return_value=(
                            subprocess.CompletedProcess((), 0, stdout="abc1234\n")))):
            patcher.start()
            self.addCleanup(patcher.stop)

    def mirror(self, bench, deck):
        """Copy a testbench directory, and the netlists ``deck`` includes, under the temporary ROOT."""
        shutil.copytree(bench, self.root / bench.relative_to(REPO))
        for p in record_subblocks.includes(bench / deck, (bench / deck).read_bytes()):
            (self.root / p.relative_to(REPO)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, self.root / p.relative_to(REPO))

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

    def record(self, block):
        """The one Markdown record the recorder wrote."""
        records = list((self.root / "sim" / ("ota" if block.startswith("ota_") else block)
                        / "records").glob("*.md"))
        self.assertEqual(len(records), 1, "the recorder must write exactly one record")
        return records[0].read_text()

    def test_a_request_replaced_after_its_first_read_cannot_split_limit_from_digest(self):
        """The OTA slew replay: a 99 V/us request swapped in after the first read leaves
        the 20 V/us limit next to the digest of the request that carried it."""
        bench = REPO / "sim" / "ota" / "testbench"
        self.mirror(bench, "ota_slew.spice")
        request = self.root / "sim" / "ota" / "testbench" / "ota_slew.request.json"
        original = request.read_bytes()
        swapped = json.loads(original)
        next(m for m in swapped["measurements"] if m["name"] == "slew_v_per_us")["limits"]["min"] = 99
        seen = self.replace_after_first_read(request, json.dumps(swapped).encode())
        payload = sorted((REPO / "sim" / "ota" / "records").glob("*-ota_slew.report.json.gz"))[-1]
        report = self.root / "report.json"
        report.write_bytes(gzip.decompress(payload.read_bytes()))

        with contextlib.redirect_stdout(io.StringIO()):
            rc = record_subblocks.main("ota_slew", str(report))

        text = self.record("ota_slew")
        self.assertEqual(seen, [request], "the recorder never read the request")
        self.assertEqual(rc, 0)
        self.assertIn("| slew_v_per_us | V/us | 20 |  |", text)
        self.assertIn(f"- `sim/ota/testbench/ota_slew.request.json` sha256 "
                      f"`{hashlib.sha256(original).hexdigest()}`", text)

    def test_a_waveform_replaced_after_its_first_read_cannot_split_figures_from_digest(self):
        """A synthetic clock-generator point: its waveform swapped in after the first read
        leaves the reduction and the digest on the same bytes."""
        self.mirror(REPO / "sim" / "clkgen" / "testbench", "clkgen.spice")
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

        text = self.record("clkgen")
        self.assertEqual(seen, [wave], "the recorder never read the waveform")
        self.assertEqual(rc, 1, "the other 44 points are missing, so the grid fails")
        self.assertNotIn("no waveform figures", text)
        self.assertEqual(reduced, [json.loads(original)])
        self.assertIn(f"- {corner['corner_id']}: `{hashlib.sha256(original).hexdigest()}`", text)


if __name__ == "__main__":
    unittest.main()
