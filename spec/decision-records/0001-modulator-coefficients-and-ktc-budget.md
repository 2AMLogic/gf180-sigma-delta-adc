# 0001: Modulator coefficients, integrator swing and kT/C noise budget

- **Status**: proposed; ratified only by the operator's approval of the pull
  request that carries it (issue #1), after its EE and market reviews.
- **Date**: 2026-12-20
- **Decided by**: Loom Builder agent, issue #1
- **Evidence**: behavioral model B only, record
  [`sim/behavioral/records/20261220-125601-4a2fbfd.md`](../../sim/behavioral/records/20261220-125601-4a2fbfd.md),
  script [`sim/behavioral/modulator_check.py`](../../sim/behavioral/modulator_check.py)
  (sha256 `447abb40…1f8974`, printed in the record). The supplemental
  [matching and quantized-filter feasibility record](../../sim/behavioral/records/20261220-162357-7df4599.md)
  uses the same ideal loop and adds a spectral matching study. Circuit and
  silicon evidence is pending.
- **Spec lines affected**: `spec/target-spec.md` rows 2.4–2.7, 2.9
  (all new; this record originates them).
- **Amended**: 2026-12-26, issue #17 (operator ruling). The simulation
  runner this record named, the scaffolded `sim/harness` package, was never
  run by a bench and is removed; `klt sim` requests are the runner. No
  decision, bound or protocol step changes. The "Simulation runner" note in
  §4 keeps each requirement the earlier text placed on that package and
  states what meets it today.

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
At nominal ratios the first integrator samples the input and the DAC on equal capacitors,
`b1 = a1`, so the signal gain from input to bitstream mean is `b1/a1 = 1`
and the decimator's full scale `±1.0` is `±V_REF`.

**D2. Coefficients `b1 = a1 = 1/16`, `c1 = 3/32`, `a2 = 1/64`.**
Use first-stage capacitor ratios `C_S,in : C_S,dac1 : C_I1 = 1 : 1 : 16`
and second-stage ratios `C_S,x1 : C_S,dac2 : C_I2 = 6 : 1 : 64`.
Doubling the second integrating capacitor from 4 to 8 pF halves both
second-stage coefficients and the excursion of `x2` on every clock.
The sign of `x2`, the ideal bitstream and the first-stage trajectory
are preserved for the same input and ratio multipliers (§1). The
nominal input gain is one and `r = a1·c1/a2 = 3/8`.

**D3. Swing rule and ratio variations.** A common MIM density scale
cancels within each ratio. A change in a shared integrating capacitor
moves that stage's two ratios together. The two sampling capacitors are
distinct: their local mismatch can move their ratios in opposite directions.
Equal nominal input and DAC capacitors therefore do not enforce `b1 = a1`
on silicon. As a deterministic stress test, vary each **effective ratio**
by ±10%. With the denominators held nominal, separate numerator changes
can realize each of the 16 joint sign combinations. The 10% is an
engineering tolerance on ratios, independent of the absolute MIM process
corner. The record also retains the eight one-at-a-time changes.
Estimating local mismatch correlations and yield requires a local
pair-mismatch model under the acceptance rule in §5.
The wide ±10% ratio sweep establishes the headroom stress cases. For
converter spectral performance the design also needs matched input and DAC
sampling ratios; §5 derives an additional matching requirement from the
noise allocation and the observed spectral failure.

At nominal and each of the 24 variations, start both integrators at zero.
Apply a 1 kHz, 0.8-reference tone starting at a rising zero crossing, a
positive peak or a negative peak. Also start a separate run at each of
129 constant inputs from −0.8 to +0.8. Grade every state update from
post-reset edge 0, including the clocks that produce discarded PCM words.
With balanced outputs about VCM, the differential envelope is
`2·max|x|·V_REF` and the per-node envelope is `max|x|·V_REF`.
The 70% limit applies to both columns. Each entry gives the separate
maximum for each integrator, which can occur at different corners.

| Case | Integrator 1 / 2, % of 3.3 V rail | Integrator 1 / 2, % of 1.40 Vpp per node |
|---|---|---|
| Zero-crossing tone, nominal | 26.2 / 4.5 | 30.9 / 5.3 |
| Zero-crossing tone, worst ratio variations | 31.8 / 20.2 | 37.5 / 23.8 |
| Positive-peak tone, all tested ratios | 33.9 / 38.2 | 39.9 / 45.0 |
| Negative-peak tone, all tested ratios | 34.4 / 34.0 | 40.5 / 40.0 |
| DC, nominal ratios | 25.8 / 4.1 | 30.4 / 4.9 |
| DC, worst ratio variations and levels | 34.5 / 39.6 | 40.7 / 46.7 |

The largest required per-node envelope is 0.6538 Vpp on integrator 2
at DC +0.8. At `VDD,min = 2.97 V`, its differential envelope
uses 44.0% of the rail. The loaded OTA range still needs circuit
characterization (§4).

**D4. Ideal quantization floor.** Brick-wall in-band, quantization-only
SQNR over `0–8 kHz`, coherent 1 kHz tone, Hann window, `2^20` clocks:
**98.37 dB at `-2 dBFS`** and **100.69 dB at `-3 dBFS`** (in-band noise
`1.861e-10 V²` and `8.546e-11 V²` against signal power `1.280 V²` and
`1.002 V²`). Peak over the amplitude sweep 101.08 dB at `-4.4 dBFS`. These
are not SNDR: no thermal noise, no non-ideality.

**D5. First sampling capacitor `C_S = 1 pF` (planning value), floor
0.054 pF.** `kT/C` is 103.7 dB below the 0 dBFS sine at `125 °C` with the
typical MIM corner (103.2 dB at the `ff` corner, −10 % capacitance).

**D6. Noise budget** as tabled in §3: 66 % of the `DR ≥ 78 dB` budget is
allocated, 34 % held in reserve; the planning values use 44 %.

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
| `0.5 / 0.5 / 0.5 / 0.5` (upstream, `r = 1/2`) | 198.7 / 232.8 | 206.1 / 272.7 | 96.84 dB |
| `1/8 / 1/8 / 1/4 / 1/8` (`r = 1/4`) | 65.7 / 26.4 | 64.6 / 25.5 | 97.11 dB |
| `1/8 / 1/8 / 1/3 / 1/8` (`r = 1/3`) | 54.7 / 30.0 | 54.5 / 30.3 | 97.25 dB |
| `1/8 / 1/8 / 3/8 / 1/8` (previous proposal) | 50.9 / 32.8 | 51.5 / 33.0 | 98.28 dB |
| `1/16 / 1/16 / 3/32 / 1/64` (**chosen**, 2²⁰-clock tone) | 26.2 / 4.5 | 25.8 / 4.1 | 98.37 dB |
| `1/8 / 1/8 / 7/16 / 1/8` (`r = 7/16`) | 48.9 / 42.3 | 51.5 / 48.9 | 98.44 dB |
| `1/8 / 1/8 / 1/2 / 1/8` (`r = 1/2`) | 49.7 / 58.2 | 51.5 / 68.2 | 96.84 dB |
| `1/8 / 1/8 / 11/20 / 1/8` (`r = 11/20`) | 50.3 / 81.1 | 51.5 / 85.6 | 95.22 dB |

The original 1/8-scale proposal passed the eight single-ratio tests. At the joint
multipliers `(1.1, 0.9, 1.1, 0.9)` in `(b1,a1,c1,a2)` order, however,
it needs 187.1% of the assumed second OTA range on the 2¹⁸-clock tone.
Across the joint endpoints, `r` spans 0.2761–0.5042 and the input-to-DAC
gain `b1/a1` spans 0.8182–1.2222. A ±10% sweep of `r` alone misses these
cases. D2 changes the two state scales while retaining the feedback
dynamics at every corresponding endpoint. With the new ratios the same
zero-crossing tone at the cited endpoint needs 23.4% of the second OTA range.

The second integrator therefore uses two different sampling capacitors
(`c1 ≠ a2`). With equal capacitors (`c1 = a2`, the upstream integrator
cell) `r = a1` and `x1 = a1·f1(r)`, about `1.4–1.6·V_REF` at `-2 dBFS` for
every `r` in `[0.35, 0.5]`; no coefficient choice inside that family brings
the first integrator under the rail.

## 3. kT/C floor and noise budget

**Sampled noise of the first integrator.** In one clock the first
integrator samples four capacitors of `C_S` each: input and DAC, p side and
n side. Each has sampled voltage variance `kT/C_S` (V²) and corresponding
charge variance `kT·C_S` (C²). All four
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
0.027 mm² of MIM plate area for the whole modulator at the planning sizes of §4,
and leaves the OTA noise planning value at 17.2 % of the budget.

**The capacitor.** Use the `cap_mim_2f0fF` xschem symbol from
`gf180mcuD` at open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`
with the instance property `model=cap_mim_2f0_m4m5_noshield` and
`spiceprefix=X`. The symbol in
`libs.tech/xschem/symbols/cap_mim_2f0fF.sym` emits
`@spiceprefix@name @pinlist @model c_width=@W c_length=@L m=@m`.
Its default model name `cap_mim_2f0fF` is undefined in the selected SPICE
library sections. The explicit M4–M5 model in
`libs.tech/ngspice/sm141064_mim.spice` (section `cap_mim_new`) matches
the five-metal variant's extraction rule in
`libs.tech/magic/gf180mcuD.tech:4181` and the generic-symbol equivalence
in `libs.tech/netgen/gf180mcuD_setup.tcl:343–345`. Check this device
identity in the schematic and extracted netlists in #3 and #4.

For a square of side `s`,
`C = 1.99 fF/µm² · s² + 0.2383 fF/µm · 4s`, times the `mimcap` corner
(`typical` 1.0, `ss` 1.1, `ff` 0.9); usable to 6 V. Temperature
coefficient `tc1 = 1.46e-5 /°C`, `tc2 = −5.55e-8 /°C²`: +0.09 % at
`125 °C` relative to 25 °C, so the hot corner does not reduce the
capacitance; the model's voltage-dependence line is commented out and is
not available to a simulation. A nominal 1 pF capacitor is approximately
22.3 µm square, about 497 µm², at the typical corner and 25 °C; the
budget conservatively uses 1.0 pF typical and 0.9 pF at the `ff`
corner, giving `P_kT/C = 9.54e-11 V²` (103.2 dB) at `ff`, the worst
MIM noise case for row 2.5.

**M4–M5 model check (2026-12-20).** The earlier draft specified the
M2–M3 subcircuit. Its density, perimeter and temperature parameters agree
with those of the M4–M5 subcircuit, so the planning calculation above
still applies. A direct ngspice 47 AC check on the pinned M4–M5 model,
using 22.3 µm square plates at DC biases of −1.6, 0 and +1.6 V,
gave the following capacitances from `−Im(I(V))/(2π · 1 MHz)`.

| MIM section | Temperature | −1.6 V (pF) | 0 V (pF) | +1.6 V (pF) |
|---|---:|---:|---:|---:|
| `mimcap_typical` | 25 °C | 1.010863460 | 1.010863460 | 1.010863460 |
| `mimcap_ff` | 25 °C | 0.909777114 | 0.909777114 | 0.909777114 |
| `mimcap_ss` | 25 °C | 1.111949806 | 1.111949806 | 1.111949806 |
| `mimcap_typical` | 125 °C | 1.011778291 | 1.011778291 | 1.011778291 |

Reproduce this check with the following deck (replace `<models>` with
the pinned variant's `libs.tech/ngspice` directory). Run
`ngspice -n -b mim-check.cir` for each listed section and temperature.

```spice
M4-M5 MIM model check
.include "<models>/design.ngspice"
.lib "<models>/sm141064.spice" typical
.lib "<models>/sm141064.spice" mimcap_typical
.temp 25
V1 p1 0 dc -1.6 ac 1
V2 p2 0 dc 0 ac 1
V3 p3 0 dc 1.6 ac 1
XC1 p1 0 cap_mim_2f0_m4m5_noshield c_width=22.3e-6 c_length=22.3e-6 m=1
XC2 p2 0 cap_mim_2f0_m4m5_noshield c_width=22.3e-6 c_length=22.3e-6 m=1
XC3 p3 0 cap_mim_2f0_m4m5_noshield c_width=22.3e-6 c_length=22.3e-6 m=1
.control
set numdgt=12
ac lin 1 1meg 1meg
let c1=-imag(i(v1))/(2*pi*frequency)
let c2=-imag(i(v2))/(2*pi*frequency)
let c3=-imag(i(v3))/(2*pi*frequency)
let ratio=c1/c2
print c1 c2 c3 ratio
quit
.endc
.end
```

The instance lines follow the pinned xschem symbol's format. Substituting
its default model name `cap_mim_2f0fF` caused ngspice to exit 1 with
`unknown subckt`. The explicit model completed each run and reproduced
the corner multipliers and temperature dependence. The identical
capacitance across bias is a limitation of the active capacitor
equation in this PDK. Independent voltage-coefficient evidence remains
required by §4.

**Budget.** `P_0dBFS = 2.0 V²`; `DR ≥ 78 dB` allows `P_N = 3.170e-8 V²`
(178.0 µV rms) of input-referred in-band noise. Allocations are ceilings a
later record may re-cut, not measurements; planning values are the
ideal-loop quantization noise simulated above and first-order estimates for
the rest.

| Term | Allocation | Planning value | Basis of the planning value |
|---|---|---|---|
| Quantization, ideal loop at `-2 dBFS` | 10 % = 3.17e-9 V² | 1.861e-10 V² (0.59 %) | simulated, record |
| `kT/C`, first-integrator sampling (`4kT/C_S`) | 5 % = 1.585e-9 V² | 8.589e-11 V² (0.27 %) | §3, `C_S = 1 pF` |
| OTA thermal noise, first integrator | 25 % = 7.92e-9 V² | 5.457e-9 V² (17.21 %) | `(4/3)·kT/C_L,eff·(1/a1 + 2)²/N` with `C_L,eff = 1.7 pF`: a single-pole OTA settled to 9.2 time constants in half a clock has noise bandwidth `1/(4τ)` and `g_m·τ = C_L,eff`, input noise `16kT/(3g_m)`; `1/a1 + 2` is the ratio of total integrating-node capacitance to `C_S` |
| OTA flicker noise, first integrator | 10 % = 3.17e-9 V² | allocation taken as the value | unshaped; needs the OTA's device sizes (#3) |
| Second-integrator sampling and OTA noise | 1 % = 3.17e-10 V² | allocation taken as the ceiling | referred to the input pins, not the bitstream: see the paragraph below the table. In-band power is `0.00571153` (−22.43 dB) times the white per-clock variance at the x2 update; the allocation allows 235.6 µV rms per clock |
| Jitter, reference, charge injection, settling, decimator rounding and aliasing | 15 % = 4.75e-9 V² | allocation taken as the value | 16-bit rounding alone is 3.10e-10 V² (0.98 %); decimator folding allocation ≤6.34e-10 V², the achievable folded-power bound for the replacement filter is pending in #1 (the 7.99e-11 V² worst bound came from 850 sampled DC inputs of the retired 15th-order filter, and the withdrawn 19th-order filter reached 2.450376422e-9 V² before PCM rounding at −6/3071 V_REF; see [DR-0002](0002-decimator-architecture.md)); 50 ps rms jitter at 8 kHz is −112 dB |
| **Total** | **66 %** | **1.397e-8 V² (44.1 %)** | planning `DR ≈ 81.6 dB`, `SNDR ≈ 79.6 dB` at `-2 dBFS` before distortion |

**Deferred spectral stretches (rows 2.4 and 2.5).** The README's 84 dB
SNDR and 86 dB DR stretches cannot be supported by this nominal
8 kHz noise budget. At 125 °C the estimated first OTA thermal
term alone is 5.457e-9 V². For the two stretch goals, the total allowed
noise (plus distortion for SNDR) would be:

| Stretch | Allowed in-band power | First OTA planning term / allowance |
|---|---:|---:|
| 86 dB DR, full-scale sine reference | `2.0 / 10^(86/10) = 5.024e-9 V²` | 109 % |
| 84 dB SNDR at −3 dBFS | `2.0 · 10^(-3/10) / 10^(84/10) = 3.991e-9 V²` | 137 % |

The estimated first OTA term on its own corresponds to 85.64 dB DR
and 82.64 dB SNDR at −3 dBFS, before sampling noise, flicker,
quantization, or distortion. The full 1.397e-8 V² planning sum gives
81.56 dB DR and 78.56 dB SNDR at −3 dBFS before distortion. The
74 dB SNDR and 78 dB DR design-to tests remain in force for the
nominal mode. The 84/86 dB stretch objectives are deferred to a
future design decision with a closed revised noise budget and
qualification at its stated bandwidth, rate, and drive. The README
continues to record the original aspirational stretch numbers.

**Second-integrator referral.** Eliminating `x1` from the two loop updates
of D1 gives an equivalent input amplitude of `|z−1|/(b1·c1)` times an
additive differential step at the `x2` update; with `b1 = 1/16` and
`c1 = 3/32` that gain is 44.64 dB, not the −43 dB differentiator factor
alone. For white per-clock step variance `σ²`, the in-band (0–8 kHz)
input-referred power is
`2·(1 − sin(π/N)/(π/N)) / (N·(b1·c1)²) · σ² = 0.00571153·σ²` at `N = 256`.
The 1 % allocation (3.17e-10 V²) therefore corresponds to `σ = 235.6 µV`
rms per clock, differential, at the `C_I2` output step. Each side
samples the `0.75 pF` x1 capacitor and the `0.125 pF` DAC capacitor
once per clock. Each independent event contributes charge variance `kT·C`.
Adding the four variances gives `2·kT·(0.75 + 0.125) pF`; for equal
capacitors this reduces to the first stage's `4·kT·C`. Dividing by
`(8 pF)²` gives 12.26 µV rms and, with the referral factor above,
8.585e-13 V² in band, 0.27 % of the allocation. The residual allowance
for the second OTA's own white noise, referred to that same step, is
235.3 µV rms per clock, differential. Issue #3 verifies the
loaded second-stage circuit against that bound; coloured (flicker) noise
there needs its own referral. The row stays a ceiling, not a measurement.

The 10 % quantization ceiling corresponds to `SQNR ≥ 86.1 dB` at `-2 dBFS`;
the nominal ideal loop has 12 dB of margin on it, which is the margin the circuit
non-idealities of #3 have to live on against the 74 dB row.

## 4. Consequences for the modulator design (issue #3)

- **OTA output range.** The nominal tone starting at a rising zero crossing
  requires 0.432 and 0.074 Vpp per node. At the joint multipliers
  (1.1, 0.9, 1.1, 0.9), the former 4 pF second integrator required
  1.2604 Vpp on the positive-peak 1 kHz tone (edge 66) and 1.3076 Vpp
  at +0.8 DC (edge 70). Both exceeded the 0.980 Vpp limit from reset.
  With 8 pF the same peaks are 0.6302 and 0.6538 Vpp respectively.
  The latter requires at least 0.934 Vpp of symmetric linear range at
  70% utilization. B assumes 1.40 Vpp per node (VCM ±0.70 V). Issue #3 must
  characterize the loaded OTAs from reset at all 45 PVT points and at
  each of the three explicit MIM corners. At each point, use twice the
  smaller linear excursion from VCM as the available per-node range.
  Check the two swing fractions. Record min/max voltage on each of
  the four output nodes, its margin to the characterized linear limits
  and both rails, and settled error in both non-overlapping phases.
  With external ideal references of 0.65 V and 2.65 V, the nominal
  voltage distances to the rails at VDD = 2.97 V are 0.65 V and 0.32 V.
  Check the loaded DAC switches and reference/CM headroom at that
  supply and the other corner points. Establish actual switch and OTA
  settling margins as well as the effective gain
  `g = b1/a1` and the four physical ratios by the acceptance rule in §5,
  including sampling switch and extracted routing parasitics. The pinned
  PDK's MIM Monte Carlo section cannot supply the relative variation of
  two capacitors (§5).
- **Planning capacitor sizes per side.** First stage: two 1 pF sampling
  capacitors and `C_I1 = 16 pF`. Second stage: use a 0.125 pF unit,
  `C_S,dac2 = 0.125 pF`, `C_S,x1 = 0.75 pF`, `C_I2 = 8 pF`.
  Both sides total 53.75 pF, or about 0.027 mm² of active MIM plate at
  2 fF/µm². Switches, OTAs, routing, capacitor spacing and the digital
  block still need layout before grading area. The plate estimate leaves
  0.373 mm² of the 0.40 mm² macro limit for all additional area. Use
  matched unit MIM capacitors for the first-stage input and DAC, with
  symmetric placement, dummies and matched routing, then extract the
  effective ratios. Report the integrated bounding-box dimensions and area
  based on DRC and LVS evidence. The nominal noise budget
  uses the planning load `C_L,eff = 1.7 pF` and the revised noise gain
  `1/a1 + 2 = 18`. Verify the load, settling and input-referred noise
  with the sized circuit in #3. The single-pole planning model needs
  9.2 time constants in the available integrate phase. Half a clock is
  122.07 ns, so the corresponding upper limit on `τ` is 13.27 ns before
  subtracting clock dead time. Characterize the settled error under the
  actual non-overlapping phase timing and loaded swing at every PVT point.
- **Power planning.** At 3.3 V the combined limit corresponds to
  1.061 mA of average supply current. Provisionally allocate 2.0 mW
  (606 µA) to the analog modulator, 1.0 mW (303 µA equivalent) to the
  digital decimator, and 0.5 mW of integration margin. A switched-capacitor
  charging estimate for the two sides of the four sampling capacitors,
  `2·(1 + 1 + 0.125 + 0.75) pF · (2 V)² · 4.096 MHz`, is 0.094 mW
  assuming a full reference-span charge on every clock. OTA bias and
  drive, comparator, clocks, switches, parasitics and the actual digital
  activity remain to be characterized. Use the simulated
  analog supply current from #3 and placed digital activity power from #4 in
  row 2.8. Grade the total against 3.5 mW.
- **Comparator.** At the nominal tone the second integrator reaches
  0.0368·V_REF (0.074 V differential peak). Recheck comparator offset and
  hysteresis at this smaller signal level in #3.
- **Noise, settling, charge injection and finite gain** are characterized at
  the 45 PVT points in T. The spectral qualification uses the
  transistor-calibrated behavioral model and cross-check below. Pin the
  model sections, device netlists, bench and toolchain in each `klt sim`
  request and report (see "Simulation runner" below).

**Simulation runner (amended 2026-12-26, issue #17; operator ruling).** The
2026-12-20 text of this record named the scaffolded `sim/harness` package
for three jobs: pinning the model sections, device netlists, bench and
toolchain; extending its MOS-only corner families for MIM; and batching
the 45-point grid through it. No bench, script or CI step ever ran that
package. It had no manifest or PDK configuration to run, and its grid
runner launched `ngspice` on the submitting host. It is removed, and a
`klt sim` request is the one way this repository runs a circuit grid.
Every requirement placed on it is kept. The table says what meets each
today. The two open rows are work of #3 under step 1 below, as they were
when the harness was named.

| Requirement | How a `klt sim` request and report meet it | State |
|---|---|---|
| Pin the model sections | Each process corner of the request names its sections, and the deck `klt sim` generates for a corner carries one `.lib <models.lib> <section>` card per section. `record_subblocks.py` refuses a deck that instantiates a MIM capacitor at a corner naming no `mimcap_*` section | met |
| Pin the model library | `models.lib` names the library; the report carries its SHA-256 and, for a batch run, the comparison of the batch runner's digest with the client's | met |
| Pin the device netlists and bench | They are committed (`design/netlist/`, `sim/<bench>/testbench/`); the report's `netlist_closure` carries each repository file's SHA-256, and the recorder recomputes each from the checkout and refuses a difference | met |
| Pin the toolchain | The report carries the PDK version and install digest, the executing host's ngspice version and binary digest, and the `klt` version and commit; each record archives the report | met, reported per record rather than enforced as a floor |
| All three MIM sections at each of the 45 points | One process entry per MOS and MIM section pair (`swing_tone.request.json`: fifteen entries, 135 points; the three `ota_settle*` requests: one section each) | in use for the swing and first-integrator settling benches |
| Record the resolved library sections in each deck | The generated deck's `.lib` cards are those sections | open: a record today carries the requested sections, the request digest and each point's process name, not the executed deck's `.lib` cards; a parameter-extraction record must keep and digest them |
| MIM multipliers with a forced-typical negative control | The control keeps the corner names and selects `mimcap_typical` in every corner; it must not reproduce the 1.0/0.9/1.1 spread. Its result is recorded as a control, never as a corner result | open: the §3 check ran the three sections directly, with no control |
| Batch the 45-point grid | One request with `backend: batch` and `capacity_wait_s` 600 goes to the batch fleet | met |

### Spectral qualification: transistor/behavioral evidence split (rows 2.4–2.7)

Adopt the cross-check approach of
[sky130 DR-001 at `9e7fbce1`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/9e7fbce1cecad19c9907977535ad8bae1cd82695/spec/decisions/DR-001-evidence-split.md).
A long spectral record at 32 kS/s needs 2^17 retained PCM words
([DR-0003](0003-output-rate-and-decimator-selection.md) D7). In the
rejected 19th-order recursive chain (DR-0002), the number of active modulator
clocks through the last strobe for `N` retained words is
`256·(B + 10003 + N) + 64`. The first `B` frames blank the filter
for analog settling, then 10003 words are discarded for digital settling.
The final 64 clocks account for the registered MAC output. For `N = 65536`
this takes 19,338,048 clocks (4.721203125 s), plus 256 clocks per blanking
frame. Size the qualification capture using the selected filter's
implemented first strobe and verified discard.
Use short T transients to validate a non-ideal behavioral model, then
use that model for the long records. The following is the proposed
qualification protocol for #3 in conjunction with the implemented
decimator from #2.

1. **Extract parameters at each of the 45 PVT points.** Use the GF180
   switched-capacitor bench with the specified reference, common mode
   and MIM sections. In the pinned `sm141064.spice`, explicitly bind
   `mimcap_typical`, `mimcap_ff` and `mimcap_ss` (each imports
   `cap_mim_new`) in addition to the MOS corner: name both in each process
   corner's `sections` of the `klt sim` request in #3. Exercise all three MIM
   sections at each of the 45 MOS/supply/temperature points for
   loaded OTA linear range, startup swing and settling; record the worst
   MIM corner per metric and use the worst applicable corner in subsequent
   qualification. Record the resolved library sections in each deck and
   verify the selected MIM models reproduce their 1.0/0.9/1.1 capacitance
   multipliers, including a forced-typical negative control. Extract
   effective capacitor ratios, finite OTA DC
   gain, loaded linear range, phase-dependent settling, charge-injection
   offset and gain error, sampled `kT/C` and OTA thermal/flicker noise,
   comparator offset and hysteresis, decision time and clock jitter.
   Include observed distortion and clipping.
   Record each parameter's extraction bench and units, including noise
   bandwidth and correlation assumptions. Use the actual ratio
   distribution from §5 for mismatch cases.

   The pinned MIM subcircuit (§3) leaves its voltage coefficients
   `c_vcr1` and `c_vcr2` out of the active capacitor equation. Both short
   cross-checks and long T/P records using that subcircuit leave distortion
   from voltage-dependent capacitor ratios unbounded.

   Rows 2.4 and 2.6 remain pending at both large-signal drives until #3
   bounds the distortion left after differential cancellation. Use
   independently characterized capacitance versus plate voltage for the
   implemented MIM geometry, with uncertainty covering the applicable PVT
   and mismatch cases. Apply it to both branches at their actual plate
   voltages during sampling and charge transfer. Propagate the differential
   error through the loop and implemented decimator into the rounded PCM.
   Include its effect on tone power, total in-band residual and the largest
   nine-bin spur at each required corner and extracted anchor. Account for
   coherent addition to existing harmonics when combining bounds. This
   requirement applies to both the calibrated model and direct circuit
   records. Agreement between runs sharing the omission cannot establish
   the bound.
2. **Short full-loop cross-check at every PVT point.** Run T and the
   corner-specific non-ideal model from reset with the same input and
   clock phases, at 1 kHz and each of −3 dBFS, 0.8 reference (±1.60 V)
   and −60 dBFS. Capture the integrator states at the end of each
   integrate phase and both decision streams. Pass both bitstreams
   through the same implementation-verified, bit-exact decimator of
   #2, with its actual integer coefficients, rounding, saturation and startup
   discard. Start with 2^11 retained PCM words per drive (15.625 Hz
   bins, 64 coherent tone cycles). Size the capture as 2,048 retained words
   after the selected filter's verified startup and pipeline latency, using
   the architecture-dependent rule given for the long capture above. As a
   historical example only, the withdrawn 19th-order recursive schedule
   took 2,822,976 clocks (689.203125 ms) plus 256 clocks (62.5 µs) per
   analog blanking frame. Apply the same blanking and digital discard to both
   captures. Batch the 45-point grid through one `klt sim` request on the
   batch fleet, never as local `ngspice` processes.
   Record elapsed time for the first T run to size the subsequent batch.
3. **Compare on matched records.** Use the FFT convention below for both
   T and the model. Require absolute disagreement
   ≤ 3 dB in SNDR at each drive and in SFDR at the two large-signal
   drives. Compare the settled differential integrator waveforms at
   the same phase and report the equivalent per-node peak-to-peak envelopes.
   Their utilization of the smaller of the two T-characterized node
   linear ranges must agree within 5 percentage points for each
   integrator (use peak absolute differential voltage as the
   equivalent per-node peak-to-peak envelope). Compare
   envelopes from reset and record the actual T node excursions and
   settling independently against row 2.9. For the stochastic tests,
   include noise in T (sampled transient noise or calibrated noise
   injection from independently extracted noise data) and the model,
   with documented seeds and noise bandwidths. If short-record variance
   obscures agreement, extend both matched records or repeat with
   independent seeds, report the spread and require the same
   tolerances. A noise-free transient alone cannot cross-check
   noise-inclusive SNDR or DR.
4. **Grade the long records.** A model must pass the short cross-check
   at the corresponding PVT point and drive **and** establish circuit-derived
   bounds on the full long-record spectrum, including the short FFT's
   excluded bands and the remaining-band model error described below. Run at
   least 2^17 retained PCM words using the same circuit-derived parameters
   and decimator (0.24414 Hz bins, 4096 coherent 1 kHz cycles at exactly
   2^17 words). Grade SNDR/ENOB and SFDR at −3 dBFS and 0.8 reference,
   and DR at −60 dBFS with noise included. Retain the short T and long
   calibrated B bitstreams or phase-preserving complex spectra before
   decimation for DR-0002 §3's folded-noise check, along with the
   corresponding rounded PCM spectra.
   Report cross-check discrepancies, full-band bounds and long-record
   margins to the spec rows. Missing or failing cross-check or bound
   evidence leaves the associated spectral claim pending until the model
   is corrected and rechecked or a qualifying long-record circuit run
   is available. Record any simulated target failure.
5. **Post-layout anchors and records.** Report each metric's worst
   schematic PVT identity and the typical point. At the union of those
   points, repeat parameter extraction, the short cross-check and the
   full-band bounds on extracted netlists, then re-evaluate the long
   records using the refreshed parameters. Keep append-only evidence with
   the netlist, PDK/tool, bench and decimator pins, PVT identity, amplitude,
   clock, noise method and seeds, record lengths, FFT conventions, T and
   behavioral numbers, cross-check and coverage status, covered frequencies,
   signal, residual power and remaining-band error bounds, supporting
   uncertainty evidence, resulting margins and row verdict.
   Identify these long results as circuit-calibrated behavioral
   simulations, including for the extracted-netlist case.

The 3 dB spectral tolerance follows the sibling precedent. The
initial short-record length and 5 percentage-point waveform tolerance
are proposed model-validation conditions for this port. Changes to
those conditions require a decision record with supporting evidence.
The 74 dB SNDR and other converter qualification limits are applied
independently of the cross-check tolerances.

#### PCM spectral estimator and full-band qualification bounds

For rows 2.4–2.7, use retained, rounded 16-bit PCM samples, a power-of-two
record length `L`, `Δf = 32000/L` Hz and coherent 1 kHz tone bin
`k₀ = L/32`. Apply the periodic four-term Blackman-Harris window
`w[n] = 0.35875 − 0.48829 cos(2πn/L) + 0.14128 cos(4πn/L) − 0.01168 cos(6πn/L)`.
With `X[k] = FFT(w[n]·x[n])`, one-sided bin power is
`p[k] = d[k]·|X[k]|²/(L·Σw[n]²)`, where `d[k] = 1` at DC and Nyquist
and `2` elsewhere. Use the same voltage or normalized PCM units throughout.
Sum the nine tone bins `k₀−4 … k₀+4` for signal power `S`. Exclude
DC bins 0–4 and those nine tone bins from the residual noise/distortion
power `E`. Sum every other bin up to and including 8 kHz (bin `L/4`). Bins
above 8 kHz, including the 16 kHz output Nyquist, enter neither `S` nor `E`.
The limit is by bin index: window leakage from a line just above 8 kHz into
bins `≤ L/4` stays in `E`. Ideal-loop DC inputs can place a line of about
3.3e-9 V² there ([DR-0003](0003-output-rate-and-decimator-selection.md) D3).
`SNDR = 10·log10(S/E)` and row 2.5 uses `SNDR + 60 dB` at −60 dBFS.
For SFDR, use the largest sum over a nine-bin window centered at any
retained residual bin (clip at DC and at 8 kHz and omit excluded bins),
so a spur's windowed power is included even when it spans several bins.
Report the center frequency and the power relative to the signal.

| Retained PCM words | Bin width | Excluded DC bins | Tone bin / excluded bins | First retained bin | Retained bins adjoining the tone |
|---|---:|---|---|---:|---|
| 2,048 | 15.625 Hz | 0–4 (0–62.5 Hz) | 64 / 60–68 (937.5–1062.5 Hz) | 5 (78.125 Hz) | 59, 69 (921.875, 1078.125 Hz) |
| 131,072 | 0.244140625 Hz | 0–4 (0–0.9765625 Hz) | 4096 / 4092–4100 (999.0234375–1000.9765625 Hz) | 5 (1.220703125 Hz) | 4091, 4101 (998.779296875, 1001.220703125 Hz) |

A passing short comparison alone leaves low-frequency noise, idle tones,
slow settling and close-in tone sidebands unresolved. For each corner,
drive, mismatch case requiring spectral qualification and extracted
anchor, identify the long-record residual bins inside these short-record
frequency intervals (endpoints inclusive):

- DC through `8·Δf_short` (125 Hz for 2,048 words).
- `f_in ± 8·Δf_short` (875–1125 Hz for 2,048 words).

These intervals cover the short exclusions plus a four-bin guard for the
Blackman-Harris main lobe. Intersect them with the long-record residual
bins (exclude only the long FFT's DC and tone bins). At 131,072 words the
required coverage is bins 5–512 and 3584–4091 / 4101–4608. Recalculate
these intervals using the actual short and long record lengths if either
is extended. Account for window sidelobes, off-bin tones, drift and any
other leakage or unresolved power outside these intervals by extending
the coverage as needed.

Obtain circuit-derived upper bounds on the **long-window residual power**
in those bins, including stochastic noise and deterministic spurs at the
specified drive. A targeted longer T transient resolving the affected
frequencies through the same decimator, or an independently validated
circuit-derived bound on their power, can supply this evidence. The
bound must apply to the actual long-record resolution, account for the
noise uncertainty and leakage above, and be supported by pinned circuit
benches at that PVT/drive. A noise-free short record, its FFT-bin powers,
or extrapolation from the short-record agreement alone cannot supply
these bounds. A qualifying full-length T (or extracted P) PCM record
can instead be graded directly with the long estimator.

To use the calibrated B result, retain its long-record signal and residual
powers. Let `C` be the covered residual bins (at least the guarded
intervals above, plus any extensions), and `R` all other long residual
bins. For `k ∈ C`, let `p*[k] = max(p_B[k], u_T[k])`, where `u_T[k]`
is the circuit-derived upper bound. For `k ∈ R`, start with
`p*[k] = p_B[k]` and include independently justified model-error allowances
for the remaining-band total and largest spur as follows.

For a residual spectrum `p`, write `E_R(p) = Σ_(j∈R) p[j]` and
`W_R(p,k) = Σ_(j∈R, |j−k|≤4) p[j]`. The center `k` ranges over **all**
long residual bins, including covered bins whose windows straddle the
boundary. Obtain nonnegative circuit-derived excess-power bounds
`δE_R` and `δW_R` that satisfy

- `δE_R ≥ max(0, E_R(p_T) − E_R(p_B))`,
- `δW_R ≥ max(0, max_k (W_R(p_T,k) − W_R(p_B,k)))`.

Here `p_T` denotes the circuit residual spectrum at the long-record
resolution. Both inequalities must hold for the characterized circuit
and its documented noise and model uncertainty at the relevant PVT,
drive and mismatch case. The 3 dB short-record agreement tolerance
supplies neither inequality. A small measured short discrepancy cannot
limit an unresolved spur, and even resolved broadband noise and
harmonics may be underestimated by the model.

For example, independently characterize circuit noise and distortion
with pinned loaded-stage and full-loop benches. Propagate the bounded
parameter and spectral uncertainties through the modulator, actual
quantized decimator and long-window estimator. If this establishes a
remaining-band total-power upper bound `U_E` and upper bounds `U_W(k)`
for each remaining-band window, use
`δE_R = max(0, U_E − E_R(p_B))` and
`δW_R = max(0, max_k (U_W(k) − W_R(p_B,k)))`.
A uniform upper bound on all `U_W(k)` is sufficient, although it may
consume more margin. Include deterministic harmonics, idle tones,
aliases, leakage and stochastic noise uncertainty in these bounds;
combine correlated contributions conservatively. Document the source
measurements, uncertainty assumptions and how they establish the bounds
at the long-record resolution. Alternatively, per-bin circuit bounds
for the entire residual spectrum make `R` empty and both excess-power
allowances zero. A qualifying long circuit record can be graded directly.

With `p*` as defined above, the conservative full-band residual and spur
bounds are

- `E_upper = Σ_j p*[j] + δE_R`,
- `W_upper = max_k (Σ_(|j−k|≤4) p*[j]) + δW_R`.

Both sums range only over long residual bins. The first accounts for all
excess remaining-band power and the second bounds every nine-bin window,
including those crossing the coverage boundaries. The allowances may be
zero only when supported by the corresponding circuit evidence. Use a
conservative lower bound `S_lower` on tone power consistent with both B
and the circuit evidence (including gain uncertainty).
Require `E_upper ≤ S_lower·10^(−74/10)` at each large-signal drive and
`E_upper ≤ S_lower·10^(−18/10)` at −60 dBFS (78 dB DR). At each
large-signal drive also require `W_upper ≤ S_lower·10^(−80/10)` for
80 dB SFDR. The long B metrics must also meet their targets. An
independently established aggregate full-band upper bound may be used
if it bounds both the total residual and the largest spur, including
contributions across the interval edges.
Every supplied per-bin power bound and remaining-band error allowance
must be finite and nonnegative. The tone-power lower bound must be
finite and strictly positive to grade these driven tests. The associated
spectral qualification stays pending if any required bound is missing or
any supplied bound is unusable. If a conservative bound exceeds a
target's allowed power, the model cannot qualify that row until tighter
circuit evidence or a qualifying long circuit record establishes a pass.

**Synthetic qualification regression.** The [spectral qualification test](../../sim/behavioral/test_spectral_qualification.py)
uses a −3 dBFS, 1 kHz sine at 32 kS/s and Gaussian white noise (RMS
`10^(−82/20)` in full-scale units over the 16 kHz Nyquist span, seed 5),
rounded to signed 16-bit PCM. It adds a −75 dBFS sine to the comparison stream before
rounding, using the opening 2,048 samples and all 131,072 samples of
the same records. The short and long SNDR results in dB are:

| Injected spur | Short model | Short comparison | Long model | Long comparison |
|---|---:|---:|---:|---:|
| 15.625 Hz | 80.111 | 80.035 | 79.040 | 71.196 |
| 984.375 Hz | 80.111 | 79.986 | 79.040 | 71.223 |
| 1015.625 Hz | 80.111 | 80.033 | 79.040 | 71.216 |

Each short SNDR and SFDR difference is below 3 dB, and the long model
exceeds 74 dB SNDR and 80 dB SFDR. The qualification test stays pending
with absent or incomplete coverage and rejects the long model when the
synthetic comparison's long-window powers supply the full-band bounds.
It also checks a passing comparison without the added spur.

Two further synthetic regressions use the same tone, rounding and seed.
The broadband case uses noise levels of −78.5 and −76.5 dBFS in the
model and comparison respectively. The harmonic case uses −82 dBFS noise
in both, plus a 3 kHz sine at −84.5 and −82.5 dBFS respectively. Both
short SNDR and SFDR discrepancies are within 3 dB. The following table
shows the metric at risk (all values in dB relative to the tone).

| Case / metric | Short model | Short comparison | Long model | Long comparison | Covered bins only | Full-band bound |
|---|---:|---:|---:|---:|---:|---:|
| Broadband / SNDR | 76.51 | 74.56 | 75.57 | 73.58 | 75.46 | 73.58 |
| 3 kHz harmonic / SFDR | 81.53 | 79.50 | 81.47 | 79.47 | 81.47 | 79.47 |

Exact comparison power in every guarded bin alone produces a false pass
in both cases. The regression obtains the remaining-band excess bounds
from the synthetic long comparison to exercise the inequalities above.
With those bounds the grading rule rejects each failing metric, and
with missing bounds it stays pending. These artificial streams exercise
the grading procedure. GF180 circuit bounds and spectral qualification
remain pending.

## 5. Behavior at and beyond the input range

- **DC inputs inside `±0.8·V_REF`.** Each of the 129 levels is applied
  from reset for 2¹⁴ clocks, including the switch-on excursion in D3.
  Row 3.7 grades PCM startup with the longer record specified by DR-0002.
- **DC inputs beyond the range (nominal, reported only):** `u = 0.9`
  uses 28.0% / 7.3% of rail and `u = 0.95` uses 27.7% / 10.3%. At
  `u = 1.0` the second integrator ramps without bound. Row 2.7's
  linear range stops at `0.8·V_REF`.
- **Tones beyond the range:** the amplitude sweep keeps SQNR above 90 dB to
  `-0.92 dBFS`; the ideal loop does not overload below `-1 dBFS`.
- **Spectral limit under mismatch.** The 24 sensitivity runs at the
  0.8-reference tone span 72.22–100.99 dB ideal SQNR. The lowest is at
  (1.1, 0.9, 0.9, 1.1), where the effective input is
  `0.8·1.1/0.9 = 0.978` of the feedback range. This drive puts the simulated ideal SQNR below the 74 dB target even before
  accounting for thermal noise. This stress case fails the spectral design
  requirement even though the headroom check passes.

**Input/DAC matching requirement.** Constrain the effective ratio
`g = b1/a1` to `0.95 ≤ g ≤ 1.05` through PVT and mismatch, keeping unity
as its nominal value. This caps the effective feedback-range drive at
`0.8·1.05 = 0.84` at the specified ±1.60 V input. In normalized state
coordinates `x1/a1`, `x2/a2` the loop depends on `g` and
`r = a1·c1/a2`; keep the full stressed `r` interval
`[(3/8)·0.9²/1.1, (3/8)·1.1²/0.9] = [0.276136…, 0.504167…]`.
The [supplemental record](../../sim/behavioral/records/20261220-162357-7df4599.md)
samples five gain values across the proposed matching interval and ten
`r` values covering both endpoints, intermediate values and nominal.
At 0.8 reference and −3 dBFS, each of the 100 cases uses a coherent 1 kHz tone
of 2¹⁸ clocks. Worst ideal SQNR is **95.28 dB**, and the maximum
input-referred in-band quantization noise is **3.795e-10 V²** against the
3.170e-9 V² allocation (dividing bitstream voltage noise by `g²`).
This gives a feasible sampled design envelope with more than 9 dB of
margin on the quantization allocation. The existing wide-tolerance swing
stress tests and the 72.22 dB failure remain part of the evidence.

The ±5% gain constraint is a circuit design requirement derived from
behavioral feasibility. **Acceptance rule for the matching limit.**

*Why PDK Monte Carlo alone is insufficient.* In the pinned `gf180mcuD`
model (`f6eeac7d`), section `mimcap_statistical` draws one global
multiplier (`mc_c_cox_2p0ff`) that every `cap_mim_2f0_m4m5_noshield`
instance shares through `c_c0`. Two capacitors of equal geometry
therefore always have a ratio of exactly 1, whatever the seed.

The earlier observation (commit `a1dc2b1`) used
`cap_mim_2f0_m2m3_noshield` in ngspice 47 with `sw_stat_global=1`,
`sw_stat_mismatch=1`, `cap_mc_skew=3`: absolute values varied by about
±1% across four seeds, ratio 1.000000 in each. On 2026-12-20 the check
was repeated on the M4–M5 model pinned in §3 using that section's deck
at 25 °C, replacing `mimcap_typical` with `mimcap_statistical`,
adding `.param sw_stat_global=1 sw_stat_mismatch=1 cap_mc_skew=3`,
and setting `.options seed=1` through `.options seed=4` before a fresh
ngspice invocation for each seed.

| Seed | C at −1.6 V (pF) | C at 0 V (pF) | C at +1.6 V (pF) | C1/C2 |
|---:|---:|---:|---:|---:|
| 1 | 1.038763858 | 1.038763858 | 1.038763858 | 1.000000000 |
| 2 | 1.035596113 | 1.035596113 | 1.035596113 | 1.000000000 |
| 3 | 1.008901099 | 1.008901099 | 1.008901099 | 1.000000000 |
| 4 | 1.010540737 | 1.010540737 | 1.010540737 | 1.000000000 |

The corrected-device Monte Carlo reproduces the unity-ratio
observation with varying absolute capacitance. It exercises the
common-scale term, which cancels (D3). Local pair mismatch, switch
charge-injection asymmetry and routing parasitics still require the
qualification below.

*What #3 must supply.* At each of the 45 PVT points, use effective
ratios extracted from the pinned netlists with routing parasitics, with
the applicable MIM corners identified in §4. Establish a local
pair-mismatch model whose source, area scaling and spatial correlation
(for the actual geometry, spacing and orientation) are stated and
justified. Sample the individual capacitor mismatch terms jointly with
the justified correlation, including `C_S,in`, `C_S,dac1` and the
second-stage capacitors, and combine them with switch charge-injection
asymmetry and extracted parasitic ratio error. Accept when at least 1000
independent samples per PVT point give a one-sided 95% Clopper–Pearson
lower confidence bound of at least 99.7% on the fraction with
`0.95 ≤ g ≤ 1.05` (zero violations in 1000 samples just meets it).
Record the model, sample count, seeds, settings, joint `(g,r)`
distribution and every violation.

Include two controls: with only the PDK's common MIM multiplier active,
equal capacitors should retain a unity ratio; with a known differential
mismatch injected into one pair so the effective ratio exceeds 1.05,
the ratio test must report a violation and the yield criterion must
reject a population of such samples. Report sampled local ratio
variation as well as absolute capacitance variation in the actual run.
A validated deterministic bound on the extracted ratio may supplement
the population evidence. The required local mismatch and yield evidence
remains pending until the statistical test is established and run.

The matching limit and row 2.7 remain pending without this evidence.
The numerical thresholds are proposed acceptance criteria subject to
ratification.

Check the ratio population under the accepted evidence above and decimated SNDR and
SFDR at both specified amplitudes, with circuit noise included. A grid of
ideal-loop samples establishes feasibility at those samples; physical
matching, behavior between samples and spectral qualification remain open.
If the circuit cannot meet the matching constraint or the converter rows,
record the failed evidence and revisit the design in a decision record.

## 6. Alternatives considered

- **(a) Keep the upstream `0.5 / 0.5 / 0.5 / 0.5`.** Rejected: 199 % and
  233 % of the rail at `-2 dBFS` (§2).
- **(b) Reduce the input range to the upstream's `-6 dBFS` instead.**
  Rejected: the README fixes `±1.60 V`; changing a target is not this
  record's to do, and `0.5·V_REF` would cost the SNR row 4 dB of signal.
- **(c) Other nominal loop ratios.** In the original 1/8 state-scale
  family, 1/4 costs first-stage swing and 7/16 costs second-stage swing
  (§2). The 3/8 choice retains nominal SQNR with the revised capacitors.
- **(d) `r = 1/2` or above in the original family.** Second-integrator
  swing reaches 58–81% of rail at `-2 dBFS`.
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
