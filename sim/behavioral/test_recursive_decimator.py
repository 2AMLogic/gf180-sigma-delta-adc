"""Regression coverage for the recursive decimator candidate (DR-0002)."""

import io
import unittest
from contextlib import redirect_stdout
from fractions import Fraction

import check_recursive_decimator as check
import numpy as np
import original_tone_bound as tones
import recursive_decimator as filt
from scipy.signal import lfilter


class RecursiveDecimatorTests(unittest.TestCase):
    def test_response_mask_and_ripple(self):
        check.check_response()

    def test_ee_near_edge_dc_control(self):
        check.check_near_edge_control()

    def test_review_dc_orbits_reject_the_candidate(self):
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(AssertionError, "Row 3.5"):
            check.check_dc()
        failures = [
            line.split()[2] for line in output.getvalue().splitlines() if line.startswith("FAIL DC ")
        ]
        self.assertCountEqual(
            failures,
            ["-3/1535", "3/1535", "-4/2047", "4/2047", "-3/3071", "3/3071", "-6/3071", "6/3071"],
        )

    def test_review_dc_edge_line_rejects_the_candidate(self):
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as failed:
            check.check_dc_edge()
        self.assertEqual(failed.exception.code, 1)
        self.assertIn("FAIL DC 511/261631", output.getvalue())
        self.assertIn("8000.030577416 Hz", output.getvalue())

    def test_capture_ends_at_last_requested_strobe(self):
        blanking = 3
        retained = 2
        clocks = filt.capture_clocks(retained, blanking)
        strobes = list(filt.strobes(np.ones(clocks, dtype=np.int8), settle_frames=blanking))
        self.assertEqual(len(strobes), blanking + filt.DISCARD + retained)
        self.assertEqual(strobes[-1], (clocks - 1, 32767))

    def test_cic_matches_direct_boxcars(self):
        probes = np.random.default_rng(5).choice((-1, 1), size=4096)
        direct = probes
        for _ in range(filt.ORDER):
            direct = np.convolve(direct, np.ones(filt.R, dtype=np.int64))
        edges = np.arange(filt.R - 1, len(probes), filt.R)
        self.assertTrue(np.array_equal(filt.cic_samples(probes), direct[edges - filt.ORDER]))

    def test_phase_intervals_enclose_free_running_reset_trajectory(self):
        # This exact rational drive crosses the circle origin and encounters
        # comparator ties. Integrate x1 and x2 directly as an independent oracle.
        drive = [Fraction(n, 8) for n in (1, 2, -1, -2)]
        ratio = Fraction(3, 8)
        v = u = 0
        table = []
        for sample in drive:
            table.append((int(v * tones.UNIT),) * 2)
            v += u
            u += sample
        moment = (int(v * tones.UNIT),) * 2
        states = [(0, 0, 0, 0)]
        x1 = x2 = t = 0

        def verify(j, spans, v_lo):
            nonlocal x1, x2
            first_sum = sum(drive[:j])
            y = first_sum - x1
            w = Fraction(v_lo, tones.UNIT) + t - (x2 + y) / ratio
            self.assertTrue(
                any((a, b) == (y, w) and lo <= tones.UNIT * t <= hi for a, b, lo, hi in spans)
            )
            bit = 1 if x2 >= 0 else -1
            x2 += ratio * x1 - bit
            x1 += drive[j] - bit

        for _ in range(10):
            states = tones.period(states, table, moment, ratio, verify)
            t = (t + v) % 2

    def test_original_bound_requires_every_case_within_allocation(self):
        rows = [(0.0, name, g, r) for name, _, g, ratios in tones.tone_cases() for r in ratios]
        self.assertEqual(tones.worst_qualified(rows)[0], 0.0)
        with self.assertRaisesRegex(ValueError, "102 distinct"):
            tones.worst_qualified([*rows[:-1], rows[0]])
        for invalid in (float("nan"), 1.01 * tones.proposal.FOLD_LIMIT):
            with self.assertRaisesRegex(ValueError, "insufficient bound"):
                tones.worst_qualified([*rows[:-1], (invalid, *rows[-1][1:])])

    def test_lifted_aliases_against_complete_unrotated_period(self):
        # These lines lie on both sides of 8 kHz and some share an output bin.
        # Synthesize a periodic state, recover decisions by the loop difference
        # equation in time, then use the independent signed DFT of a whole period.
        rotations = 256
        frac = 1 / rotations
        ratio = 0.375
        j = np.arange(tones.P)
        state = sum(
            amp * np.exp(2j * np.pi * (k + frac) * j / tones.P)
            for k, amp in ((8, 0.4j), (-8, 2), (24, 1j), (-56, -1 + 2j))
        )
        real_state = np.concatenate(
            [(2 * state * np.exp(2j * np.pi * n * frac)).real for n in range(rotations)]
        )
        difference = -(np.roll(real_state, -2) - 2 * np.roll(real_state, -1) + real_state)
        forcing = np.roll(difference, 1)
        bits = lfilter([1], [1, ratio - 1], np.tile(forcing, 2))[len(forcing) :]
        reference = check.fold(bits, 0, 1)[-1]
        out, _ = tones.folded_mode(state, frac, ratio, 1, ())
        self.assertGreater(reference, 1e-9)
        self.assertAlmostEqual(2 * np.vdot(out, out).real / reference, 1.0, places=9)

    def test_pcm_rounding_ties_and_rails(self):
        half = 1 << (filt.PCM_SHIFT - 1)
        for value, want in ((-half - 1, -1), (-half, 0), (half - 1, 0), (half, 1)):
            self.assertEqual(filt.pcm16(value), want)
        for ones, want in ((16, 32767), (0, -32768)):
            clocks = filt.capture_clocks(3)
            stream = np.resize([1] * ones + [-1] * (16 - ones), clocks)
            words = list(filt.pcm_counts(stream))
            self.assertEqual([filt.pcm16(x) for x in words[-3:]], [want] * 3)


if __name__ == "__main__":
    unittest.main()
