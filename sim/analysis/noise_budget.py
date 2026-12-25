"""Analytic 125 C noise budget of the modulator (DR-0001 section 3), in V^2.

Input-referred, differential, 0-8 kHz.  These are first-order estimates and
allocations, not simulation or measurement: a transient run without noise
sources gives quantization plus distortion only, and this budget is what has
to be stated beside it.

The terms are the five non-quantization rows of the DR-0001 section 3 budget
table; quantization is left to the simulated residual.  The last row (jitter,
reference, charge injection, settling, decimator rounding and aliasing) is
taken whole.  A transistor-level transient through the decimator already
carries part of settling, charge injection and rounding/aliasing, and the
record does not split the row, so adding it to such a residual can count
those parts twice: the estimate errs low in SNDR, not high.

Standard library only.
"""

from __future__ import annotations

import math

K_BOLTZMANN = 1.380649e-23
T_HOT_K = 398.15
C_S_F = 0.9e-12  # 1 pF planning value at the ff MIM corner, the worst for noise
C_LOAD_F = 1.7e-12  # planning OTA load
A1 = 1.0 / 16
N_BAND = 256  # f_s / (2 f_B)
P_BUDGET_V2 = 2.0 / 10 ** 7.8  # DR >= 78 dB below the 2.0 V^2 full-scale sine
V_REF_V = 2.0


def terms():
    """Each noise term in V^2 with its basis."""
    kt = K_BOLTZMANN * T_HOT_K
    return {
        "ktc_first_sampler": (4 * kt / (C_S_F * N_BAND), "analytic, 4kT/(C_S N)"),
        "ota_thermal_first": ((4.0 / 3) * kt / C_LOAD_F * (1 / A1 + 2) ** 2 / N_BAND,
                              "first-order estimate, planning load"),
        "ota_flicker_first": (0.10 * P_BUDGET_V2, "allocation, not extracted"),
        "second_integrator": (0.01 * P_BUDGET_V2, "allocation ceiling, not extracted"),
        "jitter_reference_injection_settling_decimator": (
            0.15 * P_BUDGET_V2, "allocation, not extracted"),
    }


def total_v2():
    """Power sum of the independent terms (the RSS of their rms values)."""
    return sum(v for v, _ in terms().values())


def with_noise_db(signal_power, residual_power, noise_v2=None, lsb_per_vref=32768.0):
    """Estimated SNDR with the budget added to a simulated residual.

    ``signal_power`` and ``residual_power`` are mean squares in PCM codes, as
    ``spectrum.analyze`` returns for 16-bit words (DR-0003: full code scale is
    V_REF).
    """
    noise_v2 = total_v2() if noise_v2 is None else noise_v2
    if signal_power <= 0 or residual_power < 0 or noise_v2 < 0:
        raise ValueError("powers must be non-negative with a positive signal")
    noise = noise_v2 * (lsb_per_vref / V_REF_V) ** 2
    return 10 * math.log10(signal_power / (residual_power + noise))
