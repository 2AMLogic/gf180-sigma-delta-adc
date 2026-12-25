"""Coherent SNDR / ENOB / SFDR of a PCM record, per DR-0001 section 4.

Periodic four-term Blackman-Harris window; DC bins 0-4 and tone bins
``k0 +/- 4`` excluded; every other bin up to and including ``band_hz`` is noise
plus distortion.  SFDR uses the largest nine-bin window of residual power.
"""

from __future__ import annotations

import numpy as np

HALF_WIDTH = 4


def analyze(samples, fs_hz=32000.0, f_tone_hz=1000.0, band_hz=8000.0):
    x = np.asarray(samples, dtype=float)
    n = x.size
    if x.ndim != 1 or n < 64 or n & (n - 1):
        raise ValueError("record length must be a power of two >= 64")
    if not np.all(np.isfinite(x)):
        raise ValueError("record has non-finite samples")
    k_exact = f_tone_hz * n / fs_hz
    k0 = int(round(k_exact))
    if abs(k_exact - k0) > 1e-9:
        raise ValueError(f"tone is not coherent: {k_exact} cycles in the record")
    band = int(np.floor(band_hz * n / fs_hz + 1e-9))
    if not (2 * HALF_WIDTH < k0 < band - HALF_WIDTH and band <= n // 2):
        raise ValueError("tone or band outside the gradable range")
    p = 2 * np.pi * np.arange(n) / n
    w = (0.35875 - 0.48829 * np.cos(p) + 0.14128 * np.cos(2 * p)
         - 0.01168 * np.cos(3 * p))
    power = np.abs(np.fft.rfft(w * x)) ** 2 / (n * np.sum(w * w))
    power[1:] *= 2
    if n % 2 == 0:
        power[-1] /= 2
    tone = slice(k0 - HALF_WIDTH, k0 + HALF_WIDTH + 1)
    signal = float(power[tone].sum())
    residual = power[: band + 1].copy()
    residual[: HALF_WIDTH + 1] = 0
    residual[tone] = 0
    noise = float(residual.sum())
    # nine-bin sums centred on each retained bin, clipped at DC and band edge
    windows = np.convolve(residual, np.ones(2 * HALF_WIDTH + 1))[
        HALF_WIDTH : HALF_WIDTH + band + 1
    ]
    windows[residual == 0] = 0
    spur_bin = int(np.argmax(windows))
    spur = float(windows[spur_bin])
    if signal <= 0 or noise <= 0:
        raise ValueError("record carries no signal or no residual")
    sndr = 10 * np.log10(signal / noise)
    return {
        "sndr_db": float(sndr),
        "enob_bits": float((sndr - 1.76) / 6.02),
        "sfdr_db": float(10 * np.log10(signal / spur)),
        "signal_power": signal,
        "residual_power": noise,
        "spur_hz": spur_bin * fs_hz / n,
        "tone_bin": k0,
        "record_length": n,
    }
