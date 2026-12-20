# 0001: Modulator coefficients, integrator swing and kT/C noise budget

- **Status**: proposed; ratified only by the operator's approval of the pull
  request that carries it (issue #1), after its EE and market reviews.
- **Date**: 2026-12-20
- **Decided by**: Loom Builder agent, issue #1
- **Evidence**: behavioral model B only, record
  [`sim/behavioral/records/20261220-091110-48c07a3.md`](../../sim/behavioral/records/20261220-091110-48c07a3.md),
  script [`sim/behavioral/modulator_check.py`](../../sim/behavioral/modulator_check.py)
  (sha256 `0231109b…b82854`, printed in the record). Nothing here is
  transistor-level or measured.
- **Spec lines affected**: `spec/target-spec.md` rows 2.4, 2.5, 2.7, 2.9
  (all new; this record originates them).

## Context

`README.md` fixes the converter's surface: `f_s = 4.096 MHz`, 8 kHz band,
`V_REFP − V_REFN = 2.0 V` around `VCM = 1.65 V`, input `±1.60 V`
differential (`-2 dBFS`), 3.3 V supply, `SNDR ≥ 74 dB`, `DR ≥ 78 dB`. The
architecture is the one `2AMLogic/sky130-sigma-delta-adc` verified on sky130
at 1.8 V with a 1.2 V reference and a `0.5·V_REF` (`-6 dBFS`) input limit:
a second-order single-bit switched-capacitor loop of two delaying
integrators with the DAC fed back into both. Porting it means choosing its
coefficients for a reference 1.67× larger, a supply only 1.83× larger and
an input allowed 4 dB closer to full scale, and sizing its first sampling
capacitor against `kT/C` at `125 °C` on the gf180mcu MIM capacitor.
`CLAUDE.md` adds the rule this record implements: coefficients that keep
each integrator at `≤ 70 %` of the OTA output swing up to `-2 dBFS`, so
neither integrator saturates across PVT.

## Decision

**D1. Loop and coefficient convention.** With `u`, `x1`, `x2` in units of
the differential DAC reference `V_REF = V_REFP − V_REFN = 2.0 V` and
`y ∈ {+1, −1}`:

```
x1[n+1] = x1[n] + b1·u[n] − a1·y[n]
x2[n+1] = x2[n] + c1·x1[n] − a2·y[n]
y[n]    = +1 if x2[n] ≥ 0, else −1
```

`b1` is the input capacitor ratio into the first integrator
(`C_S,in/C_I1`), `a1` its DAC capacitor ratio (`C_S,dac1/C_I1`), `c1` the
ratio the second integrator applies to the first integrator's output
(`C_S,x1/C_I2`) and `a2` its DAC ratio (`C_S,dac2/C_I2`). `y = +1` is the
decimator input `din = 1` ([DR-0002](0002-decimator-architecture.md) §4).
The first integrator samples the input and the DAC on equal capacitors,
`b1 = a1`, so the signal gain from input to bitstream mean is `b1/a1 = 1`
and the decimator's full scale `±1.0` is `±V_REF`.

**D2. Coefficients `b1 = a1 = a2 = 1/8`, `c1 = 3/8`.** Capacitor ratios:
first integrator `C_S,in = C_S,dac1 = C_S`, `C_I1 = 8·C_S`; second
integrator `C_S,x1 : C_S,dac2 : C_I2 = 3 : 1 : 8`. At the specified unity input gain, the loop's decisions
depend only on the ratio `r = a1·c1/a2` (§1); `a1` and `a2` then set the
physical size of the two states. `r = 3/8` sits inside the admissible band
with the lowest swing of the family: towards larger `r` the second
integrator's swing climbs steeply (58 % of rail at `r = 1/2`, 81 % at
`r = 11/20`), towards smaller `r` the first integrator's climbs (55 % at
`1/3`, 66 % at `1/4`), and the ±10 % coefficient band of `3/8`
(`0.3375–0.4125`) stays clear of both ends (§2).

**D3. Swing rule.** Grade two peak-to-peak envelopes for each integrator
at the `-2 dBFS` tone, in each ±10 % single-coefficient corner, and at
each steady-state DC level in `±0.8·V_REF`. With balanced outputs about
`VCM`, the differential envelope is `2·max|x|·V_REF` and each output
node requires half that voltage. The limits are 70 % of VDD for the
differential envelope and 70 % of the available linear range about VCM
for the per-node envelope. The behavioral model assumes 1.40 Vpp of
linear range per node for both OTAs (§4).

| Case | Integrator 1 / 2, % of 3.3 V rail | Integrator 1 / 2, % of 1.40 Vpp per node |
|---|---|---|
| `-2 dBFS`, 1 kHz | 52.4 / 35.7 | 61.8 / 42.0 |
| Worst of eight coefficient corners, per integrator | 55.3 / 44.5 | 65.2 / 52.4 |
| Worst of 129 DC levels, per integrator | 49.6 / 29.5 | 58.5 / 34.8 |

At `VDD,min = 2.97 V` the nominal tone uses 58.2 % / 39.6 % of the rail.

**D4. Ideal quantization floor.** Brick-wall in-band, quantization-only
SQNR over `0–8 kHz`, coherent 1 kHz tone, Hann window, `2^20` clocks:
**98.37 dB at `-2 dBFS`** and **100.71 dB at `-3 dBFS`** (in-band noise
`1.862e-10 V²` and `8.519e-11 V²` against signal power `1.280 V²` and
`1.002 V²`). Peak over the amplitude sweep 101.12 dB at `-4.4 dBFS`. These
are not SNDR: no thermal noise, no non-ideality.

**D5. First sampling capacitor `C_S = 1 pF` (planning value), floor
0.054 pF.** `kT/C` is 103.7 dB below the 0 dBFS sine at `125 °C` with the
typical MIM corner (103.2 dB at the `ff` corner, −10 % capacitance).

**D6. Noise budget** as tabled in §3: 66 % of the `DR ≥ 78 dB` budget is
allocated, 34 % held in reserve; the planning values use 32 %.

## 1. Why only `r` matters, and what the coefficients scale

For zero initial states and positive scale factors, dividing both
second-stage coefficients (`c1`, `a2`) by `k` divides every `x2` by `k`.
Its sign is preserved, so `y` and `x1` are unchanged. Dividing both
first-stage coefficients (`b1`, `a1`) by `m` divides `x1` by `m`.
Multiplying `c1` by `m` then preserves the product `c1·x1`, hence also
`x2` and `y`. At fixed input gain `b1/a1 = 1` the bitstream therefore
depends only on `r = a1·c1/a2`, with `x1 ∝ a1` and `x2 ∝ a2`. The check compares
the bitstreams and reports the state ratios. The upstream `(0.5, 0.5, 0.5, 0.5)` and `(1/8, 1/8, 1/2, 1/8)`,
both `r = 1/2`, produce bit-for-bit identical bitstreams over 2^14 clocks at
the same input, with states in the ratio 4.000 : 4.000.

For reference only, a linear quantizer of gain `k` gives
`NTF = (1−z⁻¹)² / (1 + (k·a2 − 2)z⁻¹ + (1 − k·a2 + k·a1·c1)z⁻²)` and
`STF = k·b1·c1·z⁻²` over the same denominator. A 1-bit quantizer has no fixed
gain, so the record's numbers come from the nonlinear simulation, not from
this formula; the upstream record `DR-007` measured the linear estimate
3 dB optimistic for the same loop.

## 2. Why the upstream coefficients do not carry over

The upstream loop is `r = 1/2` at `a1 = a2 = 0.5`. Its states are four
times the scaled `r = 1/2` comparison case in §1. At the upstream input limit (`-6 dBFS`) that fitted a 1.8 V
supply with a 1.2 V reference; at this port's `-2 dBFS` with a 2.0 V
reference it does not fit any 3.3 V supply. Record, alternatives table at
`-2 dBFS`, in % of the 3.3 V rail (alternative rows: `2^18`-clock tone,
same DC scan as the gates):

| `b1 / a1 / c1 / a2` | tone, integrator 1 / 2 | worst DC level | SQNR |
|---|---|---|---|
| `0.5 / 0.5 / 0.5 / 0.5` (upstream, `r = 1/2`) | 198.7 / 232.8 | 197.0 / 212.1 | 96.83 dB |
| `1/8 / 1/8 / 1/4 / 1/8` (`r = 1/4`) | 65.7 / 26.4 | 64.6 / 25.5 | 97.08 dB |
| `1/8 / 1/8 / 1/3 / 1/8` (`r = 1/3`) | 54.7 / 30.0 | 54.5 / 30.3 | 97.27 dB |
| `1/8 / 1/8 / 3/8 / 1/8` (**chosen**) | 52.4 / 35.7 | 49.6 / 29.5 | 98.37 dB |
| `1/8 / 1/8 / 7/16 / 1/8` (`r = 7/16`) | 48.9 / 42.3 | 47.7 / 38.2 | 98.38 dB |
| `1/8 / 1/8 / 1/2 / 1/8` (`r = 1/2`) | 49.7 / 58.2 | 49.2 / 53.0 | 96.83 dB |
| `1/8 / 1/8 / 11/20 / 1/8` (`r = 11/20`) | 50.3 / 81.1 | 49.1 / 68.0 | 95.20 dB |

SQNR is within 1.4 dB across `r = 1/4 … 7/16`, so the swing decides. The
admissible band under the 70 % rule with margin is roughly
`r ∈ [1/3, 0.48]`: below it the first integrator grows (`r = 1/4` leaves
only 4 points of margin, and its −10 % corner less), above it the second
integrator grows (`r = 11/20` fails outright). `3/8` has the lowest combined
swing of the band, integer capacitor ratios (`3 : 1 : 8`), and a ±10 %
band from `0.3375` to `0.4125` that stays inside it; `7/16` is admissible
and is the fallback if #3 finds a reason to prefer it.

The second integrator therefore uses two different sampling capacitors
(`c1 ≠ a2`). With equal capacitors (`c1 = a2`, the upstream integrator
cell) `r = a1` and `x1 = a1·f1(r)`, about `1.4–1.6·V_REF` at `-2 dBFS` for
every `r` in `[0.35, 0.5]`; no coefficient choice inside that family brings
the first integrator under the rail.

## 3. kT/C floor and noise budget

**Sampled noise of the first integrator.** In one clock the first
integrator samples four capacitors of `C_S` each: input and DAC, p side and
n side. Each contributes `kT/C_S` of noise charge variance. All four
transfer to the integrating capacitors in the same phase, the p-side pair
to one output and the n-side pair to the other, so the differential output
step carries `4·kT·C_S/C_I1²` of noise variance. Divided by the input gain
squared, `(C_S/C_I1)²`, the input-referred differential noise sampled every
clock is

```
4·kT / C_S
```

spread white over `0 … f_s/2`. The loop passes input-referred noise at the
first integrator's input to the bitstream unshaped, so the part in `0–8 kHz`
is that times the bandwidth fraction `f_B/(f_s/2) = 1/N`:

```
P_kT/C = 4·kT / (C_S · N),   N = f_s/(2·f_B) = 256
```

With `kT = 5.4971e-21 J` at `398.15 K` and `C_S = 1 pF`: `2.199e-8 V²` per
clock band (148.3 µV rms), `8.589e-11 V²` in band (9.27 µV rms), 103.7 dB
below the 0 dBFS sine power `2.0 V²`. The README's `OSR = 128` is not the
`N` of this formula ([target-spec](../target-spec.md), "Oversampling
ratio").

**Floor.** Allowing `kT/C` 5 % of the dynamic-range budget gives
`C_S ≥ 4·kT / (N · 0.05 · P_N)` = **0.0542 pF**. Above the floor the
choice is not set by `kT/C`: the first OTA's own sampled noise and the
second integrator's noise scale with the same capacitors, and practical
limits (switch charge injection, summing-node parasitics, matching) sit
well above 0.054 pF. `C_S = 1 pF` is 18.5× the floor, costs about
0.013 mm² of MIM area for the whole modulator at the planning sizes of §4,
and leaves the OTA noise planning value at 5.3 % of the budget.

**The capacitor.** `cap_mim_2f0fF` of `gf180mcuD` at open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`
(`libs.tech/ngspice/sm141064_mim.spice`, section `cap_mim_new`, model
`cap_mim_2f0_m2m3_noshield`): per square of side `s`,
`C = 1.99 fF/µm² · s² + 0.2383 fF/µm · 4s`, times the `mimcap` corner
(`typical` 1.0, `ss` 1.1, `ff` 0.9); usable to 6 V. Temperature
coefficient `tc1 = 1.46e-5 /°C`, `tc2 = −5.55e-8 /°C²`: +0.09 % at
`125 °C` relative to 25 °C, so the hot corner does not reduce the
capacitance; the model's voltage-dependence line is commented out and is
not available to a simulation. A 1 pF capacitor is 22.3 µm square, about
497 µm², at the typical corner and 25 °C; at the `ff` corner the same
geometry gives 0.9 pF and `P_kT/C = 9.54e-11 V²` (103.2 dB), the worst
case for row 2.5.

**Budget.** `P_0dBFS = 2.0 V²`; `DR ≥ 78 dB` allows `P_N = 3.170e-8 V²`
(178.0 µV rms) of input-referred in-band noise. Allocations are ceilings a
later record may re-cut, not measurements; planning values are the
ideal-loop quantization noise measured above and first-order estimates for
the rest.

| Term | Allocation | Planning value | Basis of the planning value |
|---|---|---|---|
| Quantization, ideal loop at `-2 dBFS` | 10 % = 3.17e-9 V² | 1.862e-10 V² (0.59 %) | measured, record |
| `kT/C`, first-integrator sampling (`4kT/C_S`) | 5 % = 1.585e-9 V² | 8.589e-11 V² (0.27 %) | §3, `C_S = 1 pF` |
| OTA thermal noise, first integrator | 25 % = 7.92e-9 V² | 1.684e-9 V² (5.31 %) | `(4/3)·kT/C_L,eff·(1/a1 + 2)²/N` with `C_L,eff = 1.7 pF`: a single-pole OTA settled to 9.2 time constants in half a clock has noise bandwidth `1/(4τ)` and `g_m·τ = C_L,eff`, input noise `16kT/(3g_m)`; `1/a1 + 2` is the ratio of total integrating-node capacitance to `C_S` |
| OTA flicker noise, first integrator | 10 % = 3.17e-9 V² | allocation taken as the value | unshaped; needs the OTA's device sizes (#3) |
| Second-integrator sampling and OTA noise | 1 % = 3.17e-10 V² | allocation taken as the value | shaped by one differentiator at the bitstream, `π²/(3N²) = 5.0e-5` (−43 dB) of the same power unshaped |
| Jitter, reference, charge injection, settling, decimator rounding and aliasing | 15 % = 4.75e-9 V² | allocation taken as the value | 16-bit rounding alone is 3.10e-10 V² (0.98 %); decimator folding 7.2e-11 V² ([DR-0002](0002-decimator-architecture.md)); 50 ps rms jitter at 8 kHz is −112 dB |
| **Total** | **66 %** | **1.020e-8 V² (32.2 %)** | planning `DR ≈ 82.9 dB`, `SNDR ≈ 81.0 dB` at `-2 dBFS` before distortion |

The 10 % quantization ceiling corresponds to `SQNR ≥ 86.1 dB` at `-2 dBFS`;
the ideal loop has 12 dB of margin on it, which is the margin the circuit
non-idealities of #3 have to live on against the 74 dB row.

## 4. Consequences for the modulator design (issue #3)

- **OTA output range.** At the nominal tone the integrators require 0.865
  and 0.588 Vpp per node. The largest requirement in the coefficient
  sweep is 0.9122 Vpp, which requires at least `0.9122/0.70 ≈ 1.303 Vpp`
  of symmetric linear range. This proposal budgets **1.40 Vpp per node**
  (VCM ±0.70 V). A 1.20 Vpp range would use 72.1 % at the nominal first
  integrator and fail. The sibling `gf180-opamp` target of 2.3 Vpp is a
  feasibility reference. Issue #3 must characterize each loaded OTA at
  all 45 PVT points. At each point use twice the smaller linear
  excursion from VCM as the available per-node range and verify both
  70 % limits with the observed swing.
- **Planning capacitor sizes** (ratios are the decision; values are a
  starting point): `C_S = 1 pF`, `C_I1 = 8 pF`; second integrator unit
  `u = 0.25 pF`: `C_S,dac2 = 0.25 pF`, `C_S,x1 = 0.75 pF`, `C_I2 = 2 pF`.
  Total MIM area about 0.013 mm², 3.3 % of the 0.40 mm² row. The first OTA
  drives `C_L,eff ≈ 1.7 pF` alone and up to 3.5 pF with the second
  integrator's sampling capacitors on its output; the noise line above uses
  the smaller, noisier figure.
- **Comparator.** The quantizer input is the second integrator's output,
  which swings about ±0.29·V_REF = ±0.59 V differential at `-2 dBFS`;
  comparator offset and hysteresis are referred to that and shaped by one
  differentiator.
- **Noise, settling, charge injection and finite gain** are verified at the
  45 PVT points in T and compared against the behavioral loop extended with
  the upstream model's non-ideality parameters (finite gain as a leaky pole,
  settling error, charge-injection offset and gain error, `kT/C` variance,
  comparator offset and hysteresis, jitter).

## 5. Behavior at and beyond the input range

- **DC inputs inside `±0.8·V_REF`:** steady-state swing stays under the
  70 % rule at all 129 levels scanned (worst 49.6 % / 29.5 %). The check
  measures the second half of a 2^14-clock record per level, so the
  switch-on step response is excluded; a step from zero to a full-scale DC
  level does overshoot, as any second-order loop does, and the decimator
  discards the start-up words anyway
  ([DR-0002](0002-decimator-architecture.md) §5).
- **DC inputs beyond the range (reported, not graded):** `u = 0.9` reads
  56.1 % / 58.1 %, still under the rule; at `u = 0.95` the second
  integrator reaches 82.1 %; at `u = 1.0` the bitstream is a constant `+1`
  and the second integrator ramps without bound, as it must for any 1-bit
  loop at exactly full-scale DC. Row 2.7's linear range stops at
  `0.8·V_REF`.
- **Tones beyond the range:** the amplitude sweep keeps SQNR above 90 dB to
  `-0.92 dBFS`; the ideal loop does not overload below `-1 dBFS`.
- **Coefficient sensitivity:** all eight ±10 % corners keep both
  integrators under 56 % of rail and SQNR between 91.5 and 100.9 dB.

## 6. Alternatives considered

- **(a) Keep the upstream `0.5 / 0.5 / 0.5 / 0.5`.** Rejected: 199 % and
  233 % of the rail at `-2 dBFS` (§2).
- **(b) Reduce the input range to the upstream's `-6 dBFS` instead.**
  Rejected: the README fixes `±1.60 V`; changing a target is not this
  record's to do, and `0.5·V_REF` would cost the SNR row 4 dB of signal.
- **(c) `r = 7/16`, `1/3` or `1/4`.** Admissible except `1/4`, which leaves
  too little margin on the first integrator; `7/16` trades a lower first
  integrator swing for a higher second; `1/3` is higher on the first and
  lower on the second. `3/8` has the lowest combined swing (§2).
- **(d) `r = 1/2` or above.** Rejected: second-integrator swing 58 % to
  81 % of rail at `-2 dBFS`, SQNR falling.
- **(e) A larger `C_S` than 1 pF.** `kT/C` is already 0.27 % of the budget;
  more capacitance buys nothing the budget needs and costs OTA drive.
- **(f) A single-coefficient second integrator.** Cannot scale `x1` and
  `x2` independently (§2).

## 7. What this record does not decide

Capacitor values beyond the planning sizes, OTA and comparator design,
switch sizing, clock generation and jitter, the SC cell's internal
polarity (the logical mapping of D1 and row 3.6 is fixed; the cell that
implements it is #3's), and any measured value. If the T evidence of #3
shows a budget line exceeding its allocation, that goes through a new
decision record, never through an edit of this one.
