#!/usr/bin/env python3
"""Numerical lower bound on row 3.5 for symmetric FIRs of up to 512 taps.

Optional design study (NumPy and SciPy); the behavioral graders themselves
remain standard-library only. The LP relaxes coefficient quantization and
enforces only sampled response constraints, so its feasible set contains
every candidate satisfying the proposed continuous response requirements.

Shorter even and odd symmetric filters embed in lengths 512 and 511 by
adding symmetric zero pairs. The added delay is a multiple of 32 input
clocks. For the 508-clock cycle, gcd(508, 256)=4 divides this delay,
so the complete decimated period is merely rotated and its power is
unchanged. Both maximum-length classes must therefore be considered.
"""
import hashlib
from fractions import Fraction
import math
from pathlib import Path

import dc_alias_check as dc_check
import numpy as np
from scipy.optimize import linprog
import scipy

import modulator_check as model
import proposal_check as proposal


def lower_bound(size):
    dc = Fraction(90, 127)
    prefix, bits = dc_check.settled_dc_cycle(dc)
    period = len(bits)
    words = period // math.gcd(period, model.DECIM)
    cic = np.array(dc_check.circular_cic(bits)) / proposal.CIC_R**4
    edges = (np.arange(words) * model.DECIM - 1
             - proposal.CIC_REGISTER_DELAY - len(prefix))
    indices = np.arange((size + 1) // 2)
    weights = np.full(len(indices), 2.0)
    if size % 2:
        weights[-1] = 1.0

    # Each column is the output voltage residual contributed by one
    # independent normalized coefficient, assuming exact unity DC gain.
    first = cic[(edges[:, None] - proposal.CIC_R * indices) % period]
    second = cic[(edges[:, None] - proposal.CIC_R * (size - 1 - indices)) % period]
    samples = (first + second - 2 * float(dc)) * model.V_REF_V
    if size % 2:
        samples[:, -1] /= 2

    # Project the residual onto a unit-RMS real sinusoid at the first idle
    # line's folded frequency. Any unit-RMS direction gives a lower bound
    # on output RMS by Cauchy-Schwarz, including all coherent aliases.
    omega = math.tau / period
    line = sum(bit * np.exp(-1j * omega * i) for i, bit in enumerate(bits)) / period
    delay = 2 * (proposal.CIC_R - 1) + proposal.CIC_R * (size - 1) / 2
    direction = np.cos(np.angle(line) + omega * (edges - delay))
    direction /= np.sqrt(np.mean(direction**2))
    objective = np.r_[direction @ samples / words, 0.0]

    # The auxiliary variable m is the minimum passband amplitude. The
    # amplitude is positive there: unity DC and nonzero continuous
    # passband magnitude exclude a zero crossing of the zero-phase FIR.
    # m <= H <= m*10^(0.1/20). In the stop/transition band use +/- mask.
    frequencies = np.unique(np.r_[np.arange(0, proposal.FIR_RATE / 2 + 1, 20),
                                  model.FS_HZ / period])
    cic_gain = np.array([proposal.cic_gain(f) for f in frequencies])
    response = (np.cos(math.tau * frequencies[:, None] / proposal.FIR_RATE
                       * ((size - 1) / 2 - indices)) * weights * cic_gain[:, None])
    passband = frequencies <= model.BW_HZ
    pb = response[passband]
    sb = response[~passband]
    ripple = 10**(0.1 / 20)
    mask = np.array([10**(-proposal.mask_db(f) / 20) for f in frequencies[~passband]])
    constraints = np.vstack([
        np.c_[pb, -np.full(len(pb), ripple)],
        np.c_[-pb, np.ones(len(pb))],
        np.c_[sb, np.zeros(len(sb))],
        np.c_[-sb, np.zeros(len(sb))],
    ])
    rhs = np.r_[np.zeros(2 * len(pb)), mask, mask]
    unity = np.r_[weights, 0.0]
    # Relax the signed 17-bit Q18 integer coefficients to real values.
    bounds = [(-0.25, 0.25)] * len(indices) + [(1 / ripple, 1)]
    result = linprog(objective, A_ub=constraints, b_ub=rhs,
                     A_eq=[unity], b_eq=[1], bounds=bounds, method="highs",
                     options={"primal_feasibility_tolerance": 1e-9,
                              "dual_feasibility_tolerance": 1e-9})
    if not result.success:
        raise RuntimeError(result.message)

    # Independently evaluate a dual lower bound. For Ax<=b, each dual
    # multiplier must be nonpositive. Any stationarity residual is
    # bounded using the finite variable boxes, so the calculation does
    # not rely on an exact optimizer solution or a vanishing residual.
    dual = np.minimum(result.ineqlin.marginals, 0)
    equality_dual = result.eqlin.marginals[0]
    residual = objective - constraints.T @ dual - unity * equality_dual
    correction = sum(min(value * low, value * high)
                     for value, (low, high) in zip(residual, bounds))
    dual_lower = rhs @ dual + equality_dual + correction
    # Allow 10 nV for the floating point response and dual arithmetic.
    # This is much larger than the computed stationarity correction;
    # the result is a numerical feasibility study, not a formal proof.
    conservative_rms = max(0.0, dual_lower - 1e-8)
    return result.fun, dual_lower, correction, conservative_rms**2


def main():
    print(f'NumPy {np.__version__}; SciPy {scipy.__version__}')
    for path in (Path(__file__), Path(dc_check.__file__), Path(model.__file__),
                 Path(proposal.__file__)):
        print(f'SHA-256 `{path.name}`: `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
    print('DC = +90/127 V_REF; nominal loop; fixed registered CIC phase')
    print(f'Row 3.5 allowance: {proposal.FOLD_LIMIT:.9e} V²')
    incompatible = True
    for size in (512, 511):
        optimum, dual, correction, power = lower_bound(size)
        exceeds = power > proposal.FOLD_LIMIT
        incompatible &= exceeds
        print(f'{size} taps: LP minimum projection {optimum:.9e} V, '
              f'dual bound {dual:.9e} V, box correction {correction:.3e} V; '
              f'conservative projected power >= {power:.9e} V² '
              f'({power / proposal.FOLD_LIMIT:.3f} times allocation).', flush=True)
    print('Feasibility conflict confirmed.' if incompatible else 'Bound inconclusive.')
    return 0 if incompatible else 1


if __name__ == '__main__':
    raise SystemExit(main())
