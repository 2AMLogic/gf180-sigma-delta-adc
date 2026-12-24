"""Synthetic PCM regressions for the DR-0001 spectral qualification protocol."""
import math
import random
import unittest

from modulator_check import rfft_mag2


SHORT_WORDS = 2048
LONG_WORDS = 131072
F_OUT_HZ = 32000
BAND_HZ = 8000
F_TONE_HZ = 1000
SNDR_TARGET_DB = 74
SFDR_TARGET_DB = 80


def pcm_spectrum(samples):
    n = len(samples)
    phases = [2 * math.pi * i / n for i in range(n)]
    window = [0.35875 - 0.48829 * math.cos(p) + 0.14128 * math.cos(2 * p)
              - 0.01168 * math.cos(3 * p) for p in phases]
    power = rfft_mag2([x * w for x, w in zip(samples, window)])
    power[0] *= 0.5
    power[-1] *= 0.5
    norm = 2 / (n * sum(w * w for w in window))
    return [p * norm for p in power]


def signal_and_residual(power):
    n = 2 * (len(power) - 1)
    k0 = F_TONE_HZ * n // F_OUT_HZ
    signal = sum(power[k0 - 4:k0 + 5])
    residual = {k: power[k] for k in range(5, BAND_HZ * n // F_OUT_HZ + 1)
                if abs(k - k0) > 4}
    return signal, residual


def sndr_db(signal, residual):
    return 10 * math.log10(signal / sum(residual.values()))


def largest_spur_power(residual):
    return max(sum(residual.get(j, 0.0) for j in range(k - 4, k + 5))
               for k in residual)


def sfdr_db(signal, residual):
    return 10 * math.log10(signal / largest_spur_power(residual))


def required_coverage(short_words, long_words):
    """Long residual bins covered by the short masks and their lobe guards."""
    guard = 8 * long_words // short_words
    k0 = F_TONE_HZ * long_words // F_OUT_HZ
    return {k for k in range(5, BAND_HZ * long_words // F_OUT_HZ + 1)
            if abs(k - k0) > 4 and (k <= guard or abs(k - k0) <= guard)}


def valid_power_bound(value):
    """A measured power bound must be finite and nonnegative."""
    if isinstance(value, bool):
        return False
    try:
        return math.isfinite(value) and value >= 0
    except (TypeError, OverflowError):
        return False


def coverage_metrics(signal_lower, residual, required, bounds, *,
                     remaining_total_error=None, remaining_spur_error=None):
    """Apply circuit bounds across the entire long residual spectrum."""
    if not valid_power_bound(signal_lower) or signal_lower == 0:
        return None
    if not required.issubset(bounds):
        return None
    # Short-record agreement does not supply either remaining-band bound.
    for error in (remaining_total_error, remaining_spur_error):
        if not valid_power_bound(error):
            return None
    conservative = residual.copy()
    # Bounds may also cover leakage outside the minimum required intervals.
    for k, bound in bounds.items():
        if not valid_power_bound(bound):
            return None
        conservative[k] = max(residual[k], bound)
    total_upper = sum(conservative.values()) + remaining_total_error
    spur_upper = largest_spur_power(conservative) + remaining_spur_error
    return (10 * math.log10(signal_lower / total_upper),
            10 * math.log10(signal_lower / spur_upper))


def synthetic_remaining_errors(model, comparison, bounds):
    """Exact excess powers from synthetic long spectra, for regression only."""
    difference = {k: comparison[k] - model[k] for k in model if k not in bounds}
    total_error = max(0.0, sum(difference.values()))
    # Include windows centered on covered bins that straddle the boundary.
    spur_error = max(0.0, max(sum(difference.get(j, 0.0) for j in range(k - 4, k + 5))
                              for k in model))
    return dict(remaining_total_error=total_error, remaining_spur_error=spur_error)


def noisy_tone(noise_dbfs=-82):
    rng = random.Random(5)
    amplitude = 10 ** (-3 / 20)
    # noise_dbfs sets the noise in 0-8 kHz, half of the 16 kHz Nyquist span.
    noise_rms = 10 ** (noise_dbfs / 20)
    return [amplitude * math.sin(2 * math.pi * F_TONE_HZ * i / F_OUT_HZ)
            + rng.gauss(0, noise_rms) for i in range(LONG_WORDS)]


def rounded_pcm(samples, spur_hz=0, spur_dbfs=-75):
    spur_amplitude = 10 ** (spur_dbfs / 20)
    pcm = []
    for i, x in enumerate(samples):
        spur = spur_amplitude * math.sin(2 * math.pi * spur_hz * i / F_OUT_HZ)
        code = math.floor(32768 * (x + spur) + 0.5)
        pcm.append(min(32767, max(-32768, code)) / 32768)
    return pcm


class SpectralQualification(unittest.TestCase):
    def test_mask_boundaries(self):
        for n, k0 in ((SHORT_WORDS, 64), (LONG_WORDS, 4096)):
            with self.subTest(words=n):
                _, residual = signal_and_residual([1.0] * (n // 2 + 1))
                self.assertEqual(set(residual),
                                 set(range(5, k0 - 4)) | set(range(k0 + 5, n // 4 + 1)))
        self.assertEqual(required_coverage(SHORT_WORDS, LONG_WORDS),
                         set(range(5, 513)) | set(range(3584, 4092)) | set(range(4101, 4609)))
        self.assertEqual(required_coverage(4096, LONG_WORDS),
                         set(range(5, 257)) | set(range(3840, 4092)) | set(range(4101, 4353)))

    def test_content_above_the_band_does_not_enter_the_grade(self):
        clean = rounded_pcm(noisy_tone())
        blocked = rounded_pcm(noisy_tone(), 12000, -40)
        graded = [signal_and_residual(pcm_spectrum(x[:SHORT_WORDS])) for x in (clean, blocked)]
        # The line changes the rounding errors, so allow a small difference.
        self.assertAlmostEqual(sndr_db(*graded[0]), sndr_db(*graded[1]), delta=0.5)
        self.assertGreater(sfdr_db(*graded[1]), SFDR_TARGET_DB)
        # Summing through the 16 kHz output Nyquist would count the line.
        power = pcm_spectrum(blocked[:SHORT_WORDS])
        signal, residual = signal_and_residual(power)
        unrestricted = {k: power[k] for k in range(min(residual), len(power))
                        if k in residual or k > max(residual)}
        self.assertLess(sndr_db(signal, unrestricted), SNDR_TARGET_DB)

    def test_short_agreement_cannot_qualify_hidden_spurs(self):
        samples = noisy_tone()
        model = rounded_pcm(samples)
        short_signal, short_residual = signal_and_residual(pcm_spectrum(model[:SHORT_WORDS]))
        model_short = sndr_db(short_signal, short_residual)
        model_short_sfdr = sfdr_db(short_signal, short_residual)
        model_signal, model_residual = signal_and_residual(pcm_spectrum(model))
        model_long = sndr_db(model_signal, model_residual)
        self.assertAlmostEqual(model_short, 80.111, places=3)
        self.assertAlmostEqual(model_long, 79.040, places=3)
        self.assertGreater(model_long, SNDR_TARGET_DB)
        self.assertGreater(sfdr_db(model_signal, model_residual), SFDR_TARGET_DB)
        required = required_coverage(SHORT_WORDS, LONG_WORDS)

        for spur_hz, expected_short, expected_long in (
                (15.625, 80.035, 71.196),
                (984.375, 79.986, 71.223),
                (1015.625, 80.033, 71.216)):
            with self.subTest(spur_hz=spur_hz):
                comparison = rounded_pcm(samples, spur_hz)
                short_signal, short_residual = signal_and_residual(
                    pcm_spectrum(comparison[:SHORT_WORDS]))
                short = sndr_db(short_signal, short_residual)
                short_sfdr = sfdr_db(short_signal, short_residual)
                signal, residual = signal_and_residual(pcm_spectrum(comparison))
                self.assertAlmostEqual(short, expected_short, places=3)
                self.assertLess(abs(model_short - short), 3)
                self.assertLess(abs(model_short_sfdr - short_sfdr), 3)
                self.assertAlmostEqual(sndr_db(signal, residual), expected_long, places=3)
                self.assertLess(sndr_db(signal, residual), SNDR_TARGET_DB)
                self.assertLess(sfdr_db(signal, residual), SFDR_TARGET_DB)

                # Synthetic long comparison powers stand in for independent
                # per-bin circuit bounds in this procedure regression.
                bounds = {k: residual[k] for k in required}
                signal_lower = min(signal, model_signal)
                errors = synthetic_remaining_errors(model_residual, residual, bounds)
                self.assertIsNone(coverage_metrics(
                    signal_lower, model_residual, required, {}, **errors))
                incomplete = bounds.copy()
                del incomplete[min(required)]
                self.assertIsNone(coverage_metrics(
                    signal_lower, model_residual, required, incomplete, **errors))
                spur_bin = round(spur_hz * LONG_WORDS / F_OUT_HZ)
                invalid_bounds = (None, math.nan, math.inf, -math.inf, -1.0, "missing", True)
                for invalid in invalid_bounds:
                    with self.subTest(bin_bound=invalid):
                        bad_bounds = bounds.copy()
                        for k in range(spur_bin - 4, spur_bin + 5):
                            bad_bounds[k] = invalid
                        self.assertIsNone(coverage_metrics(
                            signal_lower, model_residual, required, bad_bounds, **errors))
                for invalid in (*invalid_bounds, 0.0):
                    with self.subTest(tone_bound=invalid):
                        self.assertIsNone(coverage_metrics(
                            invalid, model_residual, required, bounds, **errors))
                bounded_sndr, bounded_sfdr = coverage_metrics(
                    signal_lower, model_residual, required, bounds, **errors)
                self.assertLess(bounded_sndr, SNDR_TARGET_DB)
                self.assertLess(bounded_sfdr, SFDR_TARGET_DB)

        # Complete coverage of the comparison without an extra spur can pass.
        bounds = {k: model_residual[k] for k in required}
        errors = synthetic_remaining_errors(model_residual, model_residual, bounds)
        self.assertIsNone(coverage_metrics(model_signal, model_residual, required, bounds))
        self.assertIsNone(coverage_metrics(model_signal, model_residual, required, bounds,
                                           remaining_total_error=0))
        self.assertIsNone(coverage_metrics(model_signal, model_residual, required, bounds,
                                           remaining_spur_error=0))
        bounded_sndr, bounded_sfdr = coverage_metrics(
            model_signal, model_residual, required, bounds, **errors)
        self.assertAlmostEqual(bounded_sndr, model_long)
        self.assertGreater(bounded_sndr, SNDR_TARGET_DB)
        self.assertGreater(bounded_sfdr, SFDR_TARGET_DB)

        # An optional leakage bin follows the same power-bound rule.
        extra_bin = max(required) + 1
        bounds[extra_bin] = 0.0
        self.assertEqual(coverage_metrics(model_signal, model_residual, required, bounds, **errors),
                         (bounded_sndr, bounded_sfdr))
        bounds[extra_bin] = math.nan
        self.assertIsNone(coverage_metrics(model_signal, model_residual, required, bounds, **errors))

    def test_remaining_band_requires_model_error_bounds(self):
        # Both short comparisons agree within 3 dB, and the long model
        # passes the targets, but the long comparison fails a spectral row.
        cases = (
            ("broadband", rounded_pcm(noisy_tone(-78.5)),
             rounded_pcm(noisy_tone(-76.5)), 0, SNDR_TARGET_DB, 73.58),
            ("harmonic", rounded_pcm(noisy_tone(), 3000, -84.5),
             rounded_pcm(noisy_tone(), 3000, -82.5), 1, SFDR_TARGET_DB, 79.47),
        )
        for name, model, comparison, metric, target, expected in cases:
            with self.subTest(case=name):
                short_m = signal_and_residual(pcm_spectrum(model[:SHORT_WORDS]))
                short_c = signal_and_residual(pcm_spectrum(comparison[:SHORT_WORDS]))
                self.assertLess(abs(sndr_db(*short_m) - sndr_db(*short_c)), 3)
                self.assertLess(abs(sfdr_db(*short_m) - sfdr_db(*short_c)), 3)
                model_signal, model_residual = signal_and_residual(pcm_spectrum(model))
                signal, residual = signal_and_residual(pcm_spectrum(comparison))
                direct = (sndr_db(signal, residual), sfdr_db(signal, residual))
                self.assertAlmostEqual(direct[metric], expected, places=2)
                self.assertLess(direct[metric], target)
                self.assertGreater(sndr_db(model_signal, model_residual), SNDR_TARGET_DB)
                self.assertGreater(sfdr_db(model_signal, model_residual), SFDR_TARGET_DB)
                required = required_coverage(SHORT_WORDS, LONG_WORDS)
                bounds = {k: residual[k] for k in required}
                signal_lower = min(signal, model_signal)
                self.assertIsNone(coverage_metrics(
                    signal_lower, model_residual, required, bounds))
                # The previous procedure assumed zero error elsewhere and
                # incorrectly passed even with exact covered-bin powers.
                unadjusted = coverage_metrics(
                    signal_lower, model_residual, required, bounds,
                    remaining_total_error=0, remaining_spur_error=0)
                self.assertGreater(unadjusted[metric], target)
                errors = synthetic_remaining_errors(model_residual, residual, bounds)
                bounded = coverage_metrics(
                    signal_lower, model_residual, required, bounds, **errors)
                self.assertLess(bounded[metric], target)
                for conservative_metric, direct_metric in zip(bounded, direct):
                    self.assertLessEqual(conservative_metric, direct_metric + 1e-10)

    def test_remaining_spur_window_straddles_covered_bin(self):
        model = {k: 1.0 for k in range(10, 21)}
        comparison = model.copy()
        comparison[11] += 1.0
        comparison[19] += 1.0
        # Only the window centered at covered bin 15 contains both errors.
        bounds = {15: comparison[15]}
        errors = synthetic_remaining_errors(model, comparison, bounds)
        self.assertEqual(errors["remaining_total_error"], 2.0)
        self.assertEqual(errors["remaining_spur_error"], 2.0)
        bounded = coverage_metrics(100.0, model, {15}, bounds, **errors)
        self.assertEqual(bounded, (sndr_db(100.0, comparison), sfdr_db(100.0, comparison)))


if __name__ == "__main__":
    unittest.main()
