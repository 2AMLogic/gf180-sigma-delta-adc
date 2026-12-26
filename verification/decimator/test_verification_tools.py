"""Regression tests for the provenance, coverage and response checks."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import folded
import response

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


class VerificationChecks(unittest.TestCase):
    def test_disagreeing_blob_fails_offline_check(self):
        lock = json.loads((REPO / "reuse.lock.json").read_text())
        files = {"scripts/reuse-check.py", "REUSE.md"}
        for entry in lock["imports"]:
            files.add(entry["decision"])
            if "local" in entry:
                files.add(entry["local"])
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory)
            for path in files:
                dest = fixture / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO / path, dest)
            lock_file = fixture / "reuse.lock.json"
            command = [sys.executable, "-I", str(fixture / "scripts/reuse-check.py")]
            lock_file.write_text(json.dumps(lock))
            subprocess.run(command, check=True, capture_output=True)
            entry = next(item for item in lock["imports"] if item["path"] == "rtl/decimator.v")
            entry["blob"] = "0" * 40
            lock_file.write_text(json.dumps(lock))
            result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("rtl/decimator.v: reuse.lock.json declares blob", result.stderr)

    def test_control_only_is_not_a_passing_regression(self):
        command = [sys.executable, "-B", str(HERE / "run_tests.py"), "--capture", "512"]
        env = dict(os.environ, COCOTB_TEST_FILTER="wrapped_accumulator_is_caught")
        env.pop("DECIMATOR_CAPTURE_OUT", None)
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("test_decimator passed: 0/9", result.stdout)
        self.assertIn("test_narrow_accumulator passed: 1/1", result.stdout)
        self.assertIn("test_capture passed: 0/1", result.stdout)
        self.assertIn("regression: FAIL", result.stdout)

    def test_unknown_requested_test_fails_even_with_a_known_test(self):
        command = [sys.executable, "-B", str(HERE / "run_tests.py"), "--test",
                   "tone_gain_matches_analytic_response,does_not_exist"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("unknown test_decimator test(s): ['does_not_exist']", result.stderr)

    def test_filtered_requested_test_fails_even_when_another_passes(self):
        command = [sys.executable, "-B", str(HERE / "run_tests.py"), "--test",
                   "encoder_rounding_ties_and_saturation,tone_gain_matches_analytic_response"]
        env = dict(os.environ, COCOTB_TEST_FILTER="encoder_rounding_ties_and_saturation")
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("test_decimator passed: 1/2", result.stdout)
        self.assertIn("missing passing results ['test_decimator.tone_gain_matches_analytic_response']", result.stdout)

    def test_response_includes_first_folding_frequency(self):
        taps = response.m.load_coefs()
        stopband = response.evaluate(taps)["stopband"]
        self.assertEqual(stopband["folding_min_at_hz"], 24_000)
        self.assertAlmostEqual(stopband["folding_min_db"], -response.chain_db([24_000], taps)[0])

    def test_folded_full_coverage_and_small_orbits(self):
        self.assertEqual(folded.cases(quick=False), folded.ds.dc_cases(quick=False))
        self.assertEqual(len(folded.cases(quick=False)), 2_129)
        self.assertEqual(len(folded.cases(quick=True)), 14)
        taps = folded.fm.load_coefs()
        coef = folded.ds.exact_coef(folded.model.COEF)
        for level in (Fraction(-11, 25), Fraction(6, 13), Fraction(-1, 2)):
            with self.subTest(level=level):
                bits, _, _ = folded.ds.periodic_orbit(level, coef, 1000)
                grade = folded.grade(bits, taps)
                for direct, spectral in (("direct_v2", "spectral_v2"), ("total_direct_v2", "total_reference_v2")):
                    self.assertTrue(math.isclose(grade[direct], grade[spectral], rel_tol=1e-6, abs_tol=1e-36), grade)

    def test_content_folding_to_output_dc_is_counted_once(self):
        taps = folded.fm.load_coefs()
        coef = folded.ds.exact_coef(folded.model.COEF)
        bits, start, period = folded.ds.periodic_orbit(Fraction(9, 16), coef, 1000)
        self.assertEqual(period, 64)  # every non-DC input line is at or above 64 kHz
        grade = folded.grade(bits, taps, start)
        _, power = folded.ds.output_lines(folded.align_to_reset(bits, start), taps, oob_only=True)
        self.assertGreater(power[0], 1e-17)
        for key in ("direct_v2", "spectral_v2"):
            self.assertTrue(math.isclose(grade[key], power[0], rel_tol=1e-6), (key, grade, power[0]))
        # the wanted input DC stays excluded from the total in-band figure
        self.assertLess(grade["total_reference_v2"], 1e-6 * power[0])

    def test_orbit_start_offset_changes_the_grade(self):
        taps = folded.fm.load_coefs()
        coef = folded.ds.exact_coef(folded.model.COEF)
        bits, start, period = folded.ds.periodic_orbit(Fraction(-65, 116), coef, 16 * 116)
        self.assertEqual((start, period), (9, 1392))
        aligned = folded.grade(bits, taps, start)
        self.assertTrue(math.isclose(aligned["spectral_v2"], 3.66969e-15, rel_tol=1e-4), aligned)
        self.assertTrue(math.isclose(aligned["direct_v2"], aligned["spectral_v2"], rel_tol=1e-6), aligned)
        self.assertGreater(aligned["spectral_v2"], 5 * folded.grade(bits, taps)["spectral_v2"])


if __name__ == "__main__":
    unittest.main()
