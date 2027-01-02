"""Negative controls for the offline check, in a disposable copy of the inputs."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SignoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        pins = json.loads((ROOT / "signoff/freshness.json").read_bytes())
        for name in [
            *pins,
            "signoff/freshness.json",
            "signoff/run_signoff.py",
            "layout/toolchain.json",
        ]:
            relative = (ROOT / name).resolve().relative_to(ROOT)
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def check(self, error=None):
        run = subprocess.run(
            [sys.executable, "-IB", "signoff/run_signoff.py", "--check"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run.returncode, int(error is not None), run.stdout + run.stderr)
        if error:
            self.assertIn(error, run.stderr)

    def test_report_bytes(self):
        self.check()
        evidence = json.loads((self.root / "signoff/block-manifest.json").read_bytes())["evidence"]
        # Whitespace leaves the JSON and every provenance.input hash intact.
        reports = {
            part["file"]
            for entry in evidence.values()
            for part in (entry if isinstance(entry, list) else [entry])
        }
        for name in sorted(reports):
            with self.subTest(path=name):
                path = (self.root / name).resolve()
                path.relative_to(self.root)
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                self.check(name)
                path.write_bytes(original)

    def test_wrong_ratification(self):
        path = self.root / "signoff/block-manifest.json"
        data = json.loads(path.read_bytes())
        data["specification"]["rows"]["2.1"]["status"] = "proposed"
        path.write_text(json.dumps(data))
        self.check("spec/target-spec.md")

    def test_edited_grade(self):
        path = self.root / "signoff/tier-report.json"
        original = path.read_bytes()
        path.write_bytes(original.replace(b'"status": "unmet"', b'"status": "met"', 1))
        self.check("signoff/tier-report.json")

    def test_stale_rtl(self):
        with (self.root / "rtl/decimator_coef.v").open("ab") as stream:
            stream.write(b" ")
        self.check("synthesis")


class ReadmeTest(unittest.TestCase):
    def test_verdict_and_partition_rows(self):
        report = json.loads((ROOT / "signoff/tier-report.json").read_bytes())
        readme = (ROOT / "signoff/README.md").read_text(encoding="utf-8")
        tier = report["tier"] or "Below T1"
        count = f"{report['t1_met_count']} of {report['t1_item_count']} T1 rows met"
        self.assertIn(f"{tier} · {count}", readme)
        passed, remaining = readme.split("## Remaining T1 work")
        for section, status in [(passed, "met"), (remaining, "unmet")]:
            expected = [
                f"{row['id']} {row['partition']}"
                for row in report["items"]
                if row["tier"] == "T1" and row["status"] == status
            ]
            self.assertCountEqual(re.findall(r"^\| (\d+ \w+) \|", section, re.MULTILINE), expected)


if __name__ == "__main__":
    unittest.main()
