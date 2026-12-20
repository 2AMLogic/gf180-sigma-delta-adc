"""Synthetic PCM regressions for the DR-0001 spectral qualification protocol."""
import math
import random
import unittest

from modulator_check import rfft_mag2


SHORT_WORDS = 1024
LONG_WORDS = 65536
F_OUT_HZ = 16000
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
    residual = {k: power[k] for k in range(5, len(power))
                if abs(k - k0) > 4}
    return signal, residual


def sndr_db(signal, residual):
    return 10 * math.log10(signal / sum(residual.values()))


def sfdr_db(signal, residual):
    spur = max(sum(residual.get(j, 0.0) for j in range(k - 4, k + 5))
               for k in residual)
    return 10 * math.log10(signal / spur)


def required_coverage(short_words, long_words):
    """Long residual bins covered by the short masks and their lobe guards."""
    guard = 8 * long_words // short_words
    k0 = F_TONE_HZ * long_words // F_OUT_HZ
    return {k for k in range(5, long_words // 2 + 1)
            if abs(k - k0) > 4 and (k <= guard or abs(k - k0) <= guard)}


def coverage_metrics(signal_lower, residual, required, bounds):
    """Apply per-bin bounds to the long model, or return pending (None)."""
    if signal_lower is None or not required.issubset(bounds):
        return None
    conservative = residual.copy()
    # Bounds may also cover leakage outside the minimum required intervals.
    for k, bound in bounds.items():
        conservative[k] = max(residual[k], bound)
    return sndr_db(signal_lower, conservative), sfdr_db(signal_lower, conservative)


def noisy_tone():
    rng = random.Random(5)
    amplitude = 10 ** (-3 / 20)
    noise_rms = 10 ** (-82 / 20) / math.sqrt(2)
    return [amplitude * math.sin(2 * math.pi * F_TONE_HZ * i / F_OUT_HZ)
            + rng.gauss(0, noise_rms) for i in range(LONG_WORDS)]


def rounded_pcm(samples, spur_hz=0):
    spur_amplitude = 10 ** (-75 / 20)
    pcm = []
    for i, x in enumerate(samples):
        spur = spur_amplitude * math.sin(2 * math.pi * spur_hz * i / F_OUT_HZ)
        code = math.floor(32768 * (x + spur) + 0.5)
        pcm.append(min(32767, max(-32768, code)) / 32768)
    return pcm


class ExcludedBandCoverage(unittest.TestCase):
    def test_mask_boundaries(self):
        for n, k0 in ((SHORT_WORDS, 64), (LONG_WORDS, 4096)):
            with self.subTest(words=n):
                _, residual = signal_and_residual([1.0] * (n // 2 + 1))
                self.assertEqual(set(residual),
                                 set(range(5, k0 - 4)) | set(range(k0 + 5, n // 2 + 1)))
        self.assertEqual(required_coverage(SHORT_WORDS, LONG_WORDS),
                         set(range(5, 513)) | set(range(3584, 4092)) | set(range(4101, 4609)))
        self.assertEqual(required_coverage(2048, LONG_WORDS),
                         set(range(5, 257)) | set(range(3840, 4092)) | set(range(4101, 4353)))

    def test_short_agreement_cannot_qualify_hidden_spurs(self):
        samples = noisy_tone()
        model = rounded_pcm(samples)
        short_signal, short_residual = signal_and_residual(pcm_spectrum(model[:SHORT_WORDS]))
        model_short = sndr_db(short_signal, short_residual)
        model_short_sfdr = sfdr_db(short_signal, short_residual)
        model_signal, model_residual = signal_and_residual(pcm_spectrum(model))
        model_long = sndr_db(model_signal, model_residual)
        self.assertAlmostEqual(model_short, 79.865, places=3)
        self.assertAlmostEqual(model_long, 78.863, places=3)
        self.assertGreater(model_long, SNDR_TARGET_DB)
        self.assertGreater(sfdr_db(model_signal, model_residual), SFDR_TARGET_DB)
        required = required_coverage(SHORT_WORDS, LONG_WORDS)

        for spur_hz, expected_short, expected_long in (
                (15.625, 79.571, 71.180),
                (984.375, 79.723, 71.171),
                (1015.625, 79.775, 71.182)):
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
                self.assertIsNone(coverage_metrics(signal_lower, model_residual, required, {}))
                incomplete = bounds.copy()
                del incomplete[min(required)]
                self.assertIsNone(coverage_metrics(signal_lower, model_residual, required, incomplete))
                self.assertIsNone(coverage_metrics(None, model_residual, required, bounds))
                bounded_sndr, bounded_sfdr = coverage_metrics(
                    signal_lower, model_residual, required, bounds)
                self.assertLess(bounded_sndr, SNDR_TARGET_DB)
                self.assertLess(bounded_sfdr, SFDR_TARGET_DB)

        # Complete coverage of the comparison without an extra spur can pass.
        bounds = {k: model_residual[k] for k in required}
        bounded_sndr, bounded_sfdr = coverage_metrics(model_signal, model_residual, required, bounds)
        self.assertAlmostEqual(bounded_sndr, model_long)
        self.assertGreater(bounded_sndr, SNDR_TARGET_DB)
        self.assertGreater(bounded_sfdr, SFDR_TARGET_DB)


if __name__ == "__main__":
    unittest.main()
