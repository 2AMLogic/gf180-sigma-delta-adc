import math
import unittest

import deadtime
import noise_budget
import pcm_eval


def sigma_delta(u_amp, clocks, cycles_per_clock):
    """Ideal DR-0001 loop, bits as 0/1."""
    x1 = x2 = 0.0
    bits = []
    for n in range(clocks):
        u = u_amp * math.sin(2 * math.pi * cycles_per_clock * n)
        y = 1 if x2 >= 0 else -1
        x1, x2 = x1 + (u - y) / 16, x2 + 3 * x1 / 32 - y / 64
        bits.append(1 if y > 0 else 0)
    return bits


class NoiseBudgetTest(unittest.TestCase):
    def test_terms_match_dr_0001(self):
        t = noise_budget.terms()
        self.assertAlmostEqual(t["ktc_first_sampler"][0] / 9.54e-11, 1, places=2)
        self.assertAlmostEqual(t["ota_thermal_first"][0] / 5.457e-9, 1, places=3)

    def test_total_is_dr_0001_planning_total_less_quantization(self):
        # 1.397e-8 less 1.861e-10; kT/C here is at the ff corner, +1e-11
        self.assertEqual(len(noise_budget.terms()), 5)
        self.assertAlmostEqual(noise_budget.total_v2() / 1.3794e-8, 1, places=3)

    def test_noise_lowers_sndr(self):
        signal = 1e8
        clean = 10 * math.log10(signal / 1.0)
        self.assertLess(noise_budget.with_noise_db(signal, 1.0), clean - 3)

    def test_no_signal_is_an_error(self):
        with self.assertRaises(ValueError):
            noise_budget.with_noise_db(0.0, 1.0)


class PcmTest(unittest.TestCase):
    # 1 kHz at 4.096 MHz: one cycle per 4096 clocks
    def test_ideal_loop_grades_and_noise_budget_lowers_it(self):
        bits = sigma_delta(0.7, 128 * (512 + 32), 1 / 4096)
        m = pcm_eval.figures(bits, 512)
        self.assertGreater(m["qd_sndr_db"], 70)
        self.assertLess(m["sndr_with_noise_budget_db"], m["qd_sndr_db"])

    def test_corrupted_bitstream_grades_worse(self):
        bits = sigma_delta(0.7, 128 * (512 + 32), 1 / 4096)
        for i in range(0, len(bits), 997):
            bits[i] ^= 1
        self.assertLess(pcm_eval.figures(bits, 512)["qd_sndr_db"], 60)

    def test_short_bitstream_is_an_error(self):
        with self.assertRaises(ValueError):
            pcm_eval.figures(sigma_delta(0.7, 2 ** 14, 1 / 4096), 512)

    def test_bits_are_read_after_the_reset_release(self):
        names = ["time", "v(q)", "v(p2)"]
        points = []
        for k, q in enumerate((3.3, 3.3, 0.0, 3.3)):
            t = k * 100e-9
            points += [[t, q, 0.0], [t + 40e-9, q, 0.0], [t + 41e-9, q, 3.3],
                       [t + 80e-9, q, 3.3], [t + 81e-9, q, 0.0]]
        wf = {"variables": [{"name": n} for n in names], "points": points}
        self.assertEqual(pcm_eval.bitstream(wf, 3.3, 100e-9), [1, 0, 1])

    def test_start_before_the_record_is_an_error(self):
        names = ["time", "v(q)", "v(p2)"]
        points = [[1e-9, 0.0, 0.0], [1.5e-9, 0.0, 3.3], [2e-9, 0.0, 3.3]]
        wf = {"variables": [{"name": n} for n in names], "points": points}
        with self.assertRaises(ValueError):
            pcm_eval.bitstream(wf, 3.3, 0.0)

    def test_repeated_timestamp_does_not_divide_by_zero(self):
        self.assertEqual(deadtime.interpolate([0, 1, 1, 2], [0, 1, 3, 3], 1), 3)


if __name__ == "__main__":
    unittest.main()
