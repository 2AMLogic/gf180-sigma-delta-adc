# 0002: Decimator architecture and its passband, stopband and folded-noise rows

- **Status**: proposed; ratified only by the operator's approval of the pull
  request that carries it (issue #1), after its EE and market reviews.
- **Date**: 2026-12-20
- **Decided by**: Loom Builder agent, issue #1
- **Evidence**: the ideal-loop bitstream noise spectrum of behavioral record
  [`sim/behavioral/records/20261220-091110-48c07a3.md`](../../sim/behavioral/records/20261220-091110-48c07a3.md)
  and analytic filter responses. No decimator RTL exists in this repository
  yet; nothing here is simulated RTL and nothing is measured.
- **Spec lines affected**: `spec/target-spec.md` §3, rows 3.1–3.8 (all new;
  this record originates them). RTL adaptation, cocotb verification and pin
  enforcement belong to issue #2; this PR adds no RTL, no `reuse.lock.json`
  and nothing under `scripts/`.

## Context

The README and `CLAUDE.md` describe a "digital `sinc³` decimation filter".
The architecture being ported,
`2AMLogic/sky130-sigma-delta-adc` @ `6185d49a3e84e7877945826710365d2f6a8f8e50`
([`REUSE.md`](../../REUSE.md)), is not a `sinc³`: `rtl/decimator.v` is a
CIC of order 4 with `R = 16` feeding a 41-tap linear-phase FIR that
decimates by 4, designed for 5.12 MHz in and 80 kS/s out (total ratio 64,
20 kHz band). At this port's `f_s = 4.096 MHz` that ratio would give
64 kS/s, not the 16 kS/s the README specifies. The 16 kS/s output for an
8 kHz band needs a total ratio of `f_s/f_out = 256`. Issue #1's review
asked that the decimator be an explicit decision with numbers derived for
this port's rates, not the upstream's, and that it address the
transition-band constraint at 8 kHz, where the output Nyquist frequency
coincides with the signal band edge.

Two consequences of the rates drive every number below.

- **The alias bands are contiguous.** Decimating to 16 kS/s folds a
  component at `f` to `|f − k·16 kHz|`; only `f` within 8 kHz of a multiple
  of 16 kHz lands in `0–8 kHz`, and those bands tile `8 kHz … f_s/2`
  without gaps. Every frequency above 8 kHz is an alias frequency, so there
  is no "elsewhere" band to grade at a lower floor as in the upstream's
  `DR-006`; the transition band is where a practical filter cannot comply.
- **The loop's noise rises as `f⁴` to about 0.5 MHz, then flattens.** The
  record's ideal-loop spectrum at `-2 dBFS` (V²/Hz): 3.3e-16 at 2 kHz,
  6.1e-14 at 8 kHz, 6.3e-13 at 16 kHz, 1.7e-11 at 32 kHz, 1.5e-10 at
  64 kHz, 3.8e-9 at 128 kHz, 7.4e-8 at 256 kHz, 7.3e-7 at 512 kHz,
  1.8e-6 at 1–2 MHz. In-band quantization noise `P_q` is 1.862e-10 V²;
  the noise above 8 kHz is of the order of the signal power itself.

## Decision

**D1. Architecture: retarget the upstream CIC-plus-FIR chain to a total
ratio of 256: CIC order 4, `R = 32`, `M = 1`, then a linear-phase FIR
decimating by 8.** Rates: `4.096 MHz → 128 kS/s` after the CIC, `→ 16 kS/s`
after the FIR. "`sinc³`" in the README and `CLAUDE.md` is shorthand for
this chain; neither file is edited by this PR. The FIR equalizes the CIC
passband droop (−0.223 dB at 8 kHz) and supplies the stopband; its
coefficients are regenerated for the new rate.

**D2. Passband (row 3.3): `0–8 kHz`, ripple `≤ 0.1 dB` peak-to-peak, unity
DC gain.** The upstream row 8 value, kept because it is 1.2 % of amplitude
and therefore far below every noise allocation in
[DR-0001](0001-modulator-coefficients-and-ktc-budget.md).

**D3. Stopband (row 3.4): `≥ 80 dB` from `24 kHz` to `f_s/2`, whole chain.
Transition band `8–24 kHz` allowed.** Basis: the stopband's folded noise
must stay negligible against the in-band quantization noise, and an
out-of-band tone at 0 dBFS must land below the dynamic-range floor. With
the record's spectrum, an ideal-brickwall stopband at `A` dB after a
linear-dB transition to 24 kHz folds `3.5e-11 V²` at `A = 40 dB`,
`3.5e-12` at 50 dB, `3.7e-13` at 60 dB, `4.5e-14` at 70 dB and `1.1e-14`
at 80 dB. At 80 dB the stopband contributes 1.143e-14 V², or
`10·log10(1.862e-10 / 1.143e-14) = 42.1 dB` below `P_q`. A 0 dBFS
interferer attenuated by 80 dB lands below the −78 dB dynamic-range
floor. The upstream's alias-band figure was 90 dB for an 80 dB target; 80 dB
here follows the same "target plus margin" habit at this port's 74 dB SNDR
row.

**D4. Folded noise (row 3.5): total out-of-band noise folded into `0–8 kHz`
`≤ 2 %` of the dynamic-range budget, `≤ 6.34e-10 V²`, computed with the
record's spectrum.** The chosen chain (D1, D3, transition to 24 kHz) folds
**7.191e-11 V²** = 0.23 % of the budget = 0.39·`P_q`.

**D5. The transition band is where the decimator's cost is paid, and it is
bounded.** With the transition allowed to run 8 → 24 kHz, the folded noise
is 7.191e-11 V², of which 7.190e-11 comes from the transition band and
1.143e-14 from the stopband. The total lies 4.1 dB below the ideal
`-2 dBFS` in-band quantization noise. Adding it to that noise lowers
the estimated ideal SQNR from 98.37 to 97.0 dB. A transition ending at
8.5 kHz gives 1.416e-12 V² folded power and a 0.03 dB SQNR penalty.
Both analytic envelopes fit the allocation. Issue #2 grades its actual
quantized response under row 3.5.

**D6. 1-bit encoding and full scale (rows 2.11, 3.6).** `din = 1` ⇔
`y = +1` ⇔ the modulator comparator decides the second integrator's
differential output is `≥ 0`; `din = 0` ⇔ `y = -1`. With `y = +1` the DAC
feeds back `-V_REF` (`V_REFN` on the p side, `V_REFP` on the n side) in the
following integrate phase. Output code `= round(value × 32768)` in 16-bit
two's complement, saturating: `+1.0 → +32767`, `-1.0 → -32768`. The
behavioral check emits the bipolar decisions used by #2's RTL and model.
The unipolar CIC has DC gain `32⁴ = 2²⁰`. After subtracting midscale, a
steady normalized input `v` gives `x = v·2¹⁹`. With integer coefficients
summing to `2¹⁸`, the settled MAC is `v·2³⁷`. Keep full precision through
the last product, then round once, with ties toward positive infinity:

```
code = clamp((mac + 2²¹) >>> 22, −32768, +32767)
```

Here `>>>` is a signed arithmetic shift. The 22 bits comprise 18 FIR
fractional bits and four bits for the CIC-to-PCM gain. Size the signed
MAC for `2¹⁹·Σ abs(h[k])` and sign-extend it by one bit before adding
the rounding bias. In #2, repeat a 16-clock pattern of nine ones and
seven zeros. Its non-DC harmonics fall at CIC nulls, leaving a settled
mean of +0.125, centered CIC output +65536 and PCM **+4096**. Its
complement must produce **−4096**. Test both alongside the two endpoints.

**D7. Clock, strobe, reset, start-up (rows 3.2, 3.7).** The decimator clock
is the modulator clock `f_s`. `dout_valid` is a one-clock strobe once per
output word, every 256 clocks. Reset is synchronous and active high and
clears every register: the CIC then holds an all-zeros input history (a
`-1.0` stream), the FIR memory 0.0, `dout = 0`, `dout_valid = 0`, the frame
counter restarted. Number the first rising edge with reset low as edge 0.
Within each 256-clock frame, use the pre-edge counter `fc = 0…255`. At
`fc = k` for `0 ≤ k < N_taps`, accumulate tap `k`, starting from zero
at tap 0. At `fc = N_taps − 1`, register the rounded and saturated
**sum including that edge’s product** and assert `dout_valid` for one
clock. This gives the first strobe at edge 255 for 256 taps (127 for
128 taps) and subsequent strobes exactly 256 edges apart.

Tap `k` addresses the CIC history at `k + floor(k/32)`, using the
pre-edge memory even on a CIC shift. Allocate `N_taps + floor((N_taps−1)/32)`
entries. For 256 taps, zero-extend the counter to 9 bits before the
address addition. Tap 249 reads entry 256 and tap 255 reads entry 262
of 263. The coefficient ROM still uses an 8-bit tap address.

Discard the first `ceil(N_taps/8) + 1` strobed words after each reset.
This conservative allowance covers the FIR history at eight CIC samples
per frame and the four-stage CIC settling transient. At 256 taps, discard
words 1–33 and grade word 34 onward. At 128 taps, discard 1–17 and grade
from word 18. Check strobe phase and spacing even during discard. The
filter group delay is `62 + 16·(N_taps − 1)` input clocks (2094 clocks,
0.51 ms, at 128 taps), separate from serial readout latency.

## 1. What the port keeps and what it changes

| Item | Upstream (`6185d49a`) | This port | Why |
|---|---|---|---|
| Structure | CIC order 4, `R = 16` → 320 kS/s; FIR 41 taps ÷ 4 → 80 kS/s | CIC order 4, `R = 32` → 128 kS/s; FIR ÷ 8 → 16 kS/s | total ratio 64 → 256 (`CIC_LOG2R` 4 → 5, `FIR_LOG2D` 2 → 3) |
| Serial MAC | one tap per clock, `N_TAPS ≤ FRAME = 64` | timing supports `1 ≤ N_TAPS ≤ 256`, output on the last MAC edge | the 256th tap and output share edge 255 (D7) |
| CIC register width | `N·log2R + 1 = 17` bits | 21 bits; CIC DC gain `2^20`, offset-removed FIR sample `±2^19` in 21-bit signed | `CIC_W = CIC_N·CIC_LOG2R + 1` carries over as a formula |
| Coefficient ROM | 41 entries, 6-bit address `k`, 17-bit signed, scale `2⁻¹⁸`, sum exactly `2¹⁸` | up to 256 entries, 8-bit address; width, scale and exact-sum rule carried over | the address width is hard-coded as `6'd` upstream and must be widened |
| Accumulator | `ACC_W = 35`, checked as `32768·Σ abs(h[k])` no-overflow | sized for `2¹⁹·Σ abs(h[k])`, with an extra bit for the rounding addition | larger CIC output |
| FIR design | minimax LP (scipy/HiGHS), stopband 60–160 kHz at 320 kS/s, whole-chain passband held within ±0.02 dB, CIC droop compensated | same method; passband 0–8 kHz, transition 8–24 kHz, stopband 24–64 kHz at 128 kS/s, `A = 80 dB` | same transition-width ratio (0.125 of the FIR input rate) as the upstream design |
| Response check | `response.py`: passband ripple and alias-band / gap attenuation from the quantized integers in `decimator_coef.v` | same tool, rows 3.3–3.5 of this spec (no gap band: the alias bands are contiguous) | `DR-006`'s two-band reading has no counterpart here |
| Bit-exact model | `model.py` `Decimator`, `VALID_EDGE = N_TAPS` | update constants, history index, final-sum rounding and `VALID_EDGE = N_TAPS − 1` | match the last-tap strobe in D7 |
| Encoding, rounding, saturation, reset | `din = 1` ⇔ `+1`; add `2¹⁷`, shift 18 (round half up); saturate, never wrap; synchronous reset | add `2²¹`, shift 22 on the full MAC, then saturate (D6) | four additional bits of CIC gain at `R = 32` |

## 2. Alternatives considered

- **(b) A true `sinc³` at ratio 256.** Rejected on the passband: its response
  at 8 kHz is `(2/π)³ = 0.258`, a droop of 11.8 dB that row 3.3 forbids,
  and its first sidelobe is −40 dB, so a compensating FIR is needed anyway,
  which is the CIC-plus-FIR chain. Its folded noise is not the problem:
  the record computes 1.1e-11 V² (0.03 % of the budget) for it, because its
  droop also attenuates the noise just above 8 kHz.
- **(c) CIC order 4, `R = 64`, FIR ÷ 4.** Admissible: folded noise 5.85e-11 V²
  with the 8–24 kHz transition (0.18 % of the budget), and a 64 kS/s FIR
  input whose Nyquist is 32 kHz leaves only 8 kHz of transition room before
  the stopband must start at 24 kHz. Not chosen: the CIC droop to equalize
  is −0.895 dB at 8 kHz, four times `R = 32`'s, and the stopband edge sits
  8 kHz from the FIR's Nyquist instead of 40 kHz.
- **(c′) CIC order 3.** The README's "`sinc³`" read literally. The FIR's
  response repeats every 128 kS/s, so within 8 kHz of each multiple of
  128 kHz it is back in its passband and the CIC stands alone there: order 4
  gives −87 dB at 8 kHz either side of a multiple, order 3 gives −65 dB,
  under row 3.4. Order 4 is the upstream's verified choice and is kept.
- **(a) with a wider transition or a lower stopband.** Not needed for row
  3.5 (even 40 dB folds only 0.75 % of the budget) and rejected for the
  interferer argument of D3.
- **A longer CIC (`R = 128`) with a half-band FIR.** Rejected: droop
  −3.64 dB at 8 kHz to equalize and no benefit in folded noise.

## 3. Folded-noise arithmetic

For each decimator model `H(f)` the record sums, over every FFT bin above
8 kHz of the `-2 dBFS` run (3.906 Hz bins), the bin's power times
`|H(f)|²`, because every such bin folds into `0–8 kHz`. Models: the `sinc³`
of D2's alternative; CIC order 4 (`|sin(πRf/f_s)/(R·sin(πf/f_s))|⁴`) times an
FIR that is unity to 8 kHz, falls linearly in dB to `A` at `f_stop` and
holds `A` to the CIC output rate's Nyquist, repeating every CIC output rate.

| Chain model | Transition band (V²) | Stopband (V²) | Total folded (V²) | vs `P_q` | % of DR budget |
|---|---|---|---|---|---|
| `sinc³`, ratio 256 | — | 1.053e-11 | 1.053e-11 | −12.5 dB | 0.03 % |
| **CIC4 `R = 32`, FIR ÷ 8, 80 dB, transition to 24 kHz (rows 3.1–3.4)** | 7.190e-11 | 1.143e-14 | **7.191e-11** | −4.1 dB | **0.23 %** |
| CIC4 `R = 32`, FIR ÷ 8, 80 dB, transition to 8.5 kHz | 1.410e-12 | 5.855e-15 | 1.416e-12 | −21.2 dB | 0.00 % |
| CIC4 `R = 64`, FIR ÷ 4, 80 dB, transition to 24 kHz | 5.841e-11 | 8.039e-14 | 5.849e-11 | −5.0 dB | 0.18 % |
| CIC4 `R = 32`, FIR ÷ 8, 40 dB, transition to 24 kHz | 2.017e-10 | 3.527e-11 | 2.369e-10 | +1.0 dB | 0.75 % |
| CIC4 `R = 32`, FIR ÷ 8, 60 dB, transition to 24 kHz | 1.082e-10 | 3.665e-13 | 1.085e-10 | −2.3 dB | 0.34 % |

Row 3.5's bound is 6.34e-10 V². With the wide-transition envelope, a
uniform rise in out-of-band PSD of 10 dB gives 7.191e-10 V² and fails.
The uniform-rise margin is only `10·log10(6.34e-10/7.191e-11) = 9.45 dB`.
For spectra of different shapes, integrate the bin powers as above.

Using the same full-run spectrum and 8–24 kHz transition, evaluating
`folded_noise` at 30 and 31 dB gives totals of 6.848e-10 and 5.931e-10 V²,
respectively. Thus 31 dB is the minimum whole-dB attenuation for this
idealized response to meet row 3.5. Row 3.4 also protects the converter
from full-scale interferers, which sets the higher 80 dB requirement.

## 4. What issue #2 inherits

- Retarget `rtl/decimator.v` (`CIC_LOG2R = 5`, `FIR_LOG2D = 3`, up to 256
  taps, 8-bit coefficient address, 9-bit history address at maximum taps,
  last-tap strobe and 22-bit output shift as in D6–D7), regenerate
  `decimator_coef.v` through a retargeted `design_fir.py` (`FS = 4.096 MHz`,
  `BW = 8 kHz`, `FOUT = 16 kS/s`, passband / transition / stopband as rows
  3.3–3.4), and judge the quantized integers with a retargeted `response.py`
  against rows 3.3, 3.4 and 3.5 (the last by the sum of §3).
- Verify the RTL against the bit-exact `Decimator` model with the
  behavioral bitstream and D6's known DC codes. At 256 taps compare every
  MAC input against the frame's starting sample history, including taps
  249 and 255. Check the last product participates, every strobe from
  reset matches D7, and a second reset restarts the same discard count.
  Enforce the pins in `reuse.lock.json`.
- Keep the decimator's 16-bit output rounding (3.10e-10 V², 0.98 % of the
  budget) inside the "other" line of [DR-0001](0001-modulator-coefficients-and-ktc-budget.md).

## 5. What this record does not decide

The FIR tap count, coefficient width and scale (beyond the rules carried
over in §1), whether the transition band is wide or steep (D5), the
synthesis and place-and-route results, and any measured value.

Issue #2 grades row 3.5 with the ideal-loop spectrum through the actual
quantized chain response, then repeats the complete sum with each available
non-ideal spectrum from #3, including all transition-band bins. Report the
spectrum and response used, the two contributions and their sum against
6.34e-10 V². Until a non-ideal spectrum is available, that check is pending.
