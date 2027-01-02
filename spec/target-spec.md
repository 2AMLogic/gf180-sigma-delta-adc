# Target specification — gf180 delta-sigma ADC

- **Status**: **partially RATIFIED** (issue #1): only the interface rows 2.1,
  2.11, 3.6 and 3.8, each marked **RATIFIED** in its table. Every other
  row is **proposed**. The mark takes effect only when the pull request that
  carries it has its EE and market reviews and the operator's approval, and is
  merged (`CLAUDE.md` § ratification). Until then no row binds a design. A
  ratified row's references to a proposed row (for example the discard interval
  in row 3.8) do not ratify that row or its values. Rows 2.2, 2.3 and 3.1–3.5,
  3.7 carry the 32 kS/s decimator selection of
  [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md)
  and stay proposed until ratified.
- **Date**: 2026-12-20
- **Design under spec**: 3.3 V switched-capacitor second-order single-bit
  delta-sigma modulator plus a digital decimation filter, on the `gf180mcuD`
  3.3 V devices and MIM capacitors of [gf180mcu](https://github.com/google/gf180mcu-pdk).
- **Assembled by**: Loom Builder agent, issue #1.

## How to read this document

- **Target / Stretch / Test condition.** Every row has a numeric target, a
  stretch value where the README draft has one, and the test that will judge
  it. Nominal targets are proposed design-to limits. Deferred stretches
  require a subsequent design decision and qualification. Section 4 records the
  present evidence and the outstanding implementation qualification for
  each group of rows. Ratification of a design-to limit establishes the
  acceptance test for implementation. Reporting that the converter meets
  the limit requires the separate qualification evidence.
- **dBFS.** 0 dBFS is a sine whose peak differential voltage equals the DAC
  reference span `V_REF = V_REFP − V_REFN = 2.0 V`, so a 0 dBFS sine has power
  `V_REF²/2 = 2.0 V²`. SNDR and SQNR are referenced to the signal power of the
  stated input.
- **Oversampling ratio.** The README row says `OSR = 128` next to
  `f_s = 4.096 MHz` and 8 kHz. The noise-bandwidth ratio
  `N = f_s/(2·f_B) = 256` is what the noise-shaping and kT/C formulas use.
  The decimation ratio `f_s/f_out` is 128, the README's number, so
  `f_out = 32 kS/s = 4·f_B`
  ([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md)).
  The README's "16 kS/s Nyquist output rate" is corrected in §5.
- **Simulated, never measured.** Every figure quoted as evidence is
  simulated. Nothing is measured until silicon exists (`measurements/` is
  empty).
- **Evidence codes.** **B** behavioral model
  ([`sim/behavioral/`](../sim/behavioral/README.md)); **T** transistor-level
  ngspice; **P** post-layout; **RTL** cocotb and gate-level simulation.
  B results distinguish the ideal loop from the circuit-calibrated,
  cross-checked model defined in DR-0001 §4. The [ideal-loop record](../sim/behavioral/records/20261220-125601-4a2fbfd.md)
  reports swing and quantization noise. The [matching study](../sim/behavioral/records/20261220-162357-7df4599.md)
  also reports historical filter and PCM results for the 255-tap FIR.
  The [512-tap response and PCM record](../sim/behavioral/records/20261220-172105-4a13e82.md)
  reports 0.097648 dB passband ripple and a minimum alias-mask margin of
  +0.003279 dB. The [expanded DC-family record](../sim/behavioral/records/20261220-174117-a2e8bfb.md)
  finds that the same filter exceeds the row 3.5 limit in 21 of 504 graded cases.
  The [near-edge qualification record](../sim/behavioral/records/20261220-232716-b2ee1be.md)
  grades the 19th-order recursive filter on 29,574 exact DC cases and documents
  its tone evidence. The [counterexample record](../sim/behavioral/records/20261221-011634-8f0fc43.md)
  supersedes its feasibility conclusion with eight admitted DC failures.
  The [decimator selection record](../sim/behavioral/records/20261224-173614-7cb1933.md)
  grades the selected 32 kS/s chain on 2,129 exact DC orbits.
- **Quantization-only numbers are not SNDR.** An ideal-loop SQNR excludes
  thermal noise. Total in-band noise is the budget of
  [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md).

## 1. Operating conditions

| # | Condition | Value | Test condition |
|---|---|---|---|
| 1.1 | Supply voltage `VDD` / `VSS` | **3.3 V ± 10 % (2.97–3.63 V)** across `-40 °C` to `125 °C`, `gf180mcuD` 3.3 V CMOS devices and MIM capacitors | evaluate electrical performance at the 45 PVT points below. Row 2.8 specifies a nominal power limit and row 2.10 grades one routed footprint |
| 1.2 | PVT grid | process `tt`, `ff`, `ss`, `fs`, `sf` × `-40`, `27`, `125 °C` × `2.97`, `3.30`, `3.63 V` | T extraction, loaded swing and short circuit/model cross-checks at all 45 points. Use circuit-calibrated B long records with passing cross-check and circuit-derived full-band bounds at each point or qualifying long T runs. Identify the typical point and the worst point per metric for P extraction, cross-check, full-band bounds and long-record re-evaluation (DR-0001 §4) |
| 1.3 | Reference and common mode | `V_REFP − V_REFN = 2.0 V` around `VCM = 1.65 V`, supplied from outside the block | ideal sources in T and P; reference noise is excluded from the channel budget. Check reference switch and common-mode headroom and settling at each PVT and MIM corner (DR-0001 §4) |
| 1.4 | MIM capacitor corner | `cap_mim_2f0fF` of the installed PDK with xschem instance `model=cap_mim_2f0_m4m5_noshield`; noise and swing rows use the corner that makes them worst (`ff` for noise: −10 % capacitance) | T with explicit MOS and `mimcap_typical`, `mimcap_ff`, `mimcap_ss` library selections at each of the 45 PVT points for loaded swing and settling, checking the M4–M5 subcircuit identity in schematic and extracted netlists and the corner multipliers, and reporting the worst MIM corner per metric (DR-0001 §§3–4) |

## 2. Converter targets

| # | Parameter | Target | Stretch | Test condition |
|---|---|---|---|---|
| 2.1 **RATIFIED** | Modulator clock `f_s` | **4.096 MHz** | — | measure the input clock period (244.140625 ns) in RTL simulation |
| 2.2 | Decimation ratio and oversampling ratio | **`f_s / f_out = 128`, `N = f_s/(2·f_B) = 256`** (README: `OSR = 128`); `f_out = 4·f_B` | Deferred ratio 256 at 4 kHz bandwidth (README: `OSR = 256`), 16 kS/s | Count 128 input clocks between nominal output strobes. For the deferred mode, count 256 clocks between strobes at 16 kS/s. [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D1 |
| 2.3 | Signal bandwidth and output rate | **`f_B = 8 kHz`, `f_out = f_s/128 = 32 kS/s`**; the 8–24 kHz transition band does not fold into 0–8 kHz | 4 kHz, 16 kS/s in the deferred row 2.2 mode | The recoverable tone band is 0–8 kHz. Row 3.3 grades the filter response at 8 kHz; row 3.4 grades every frequency from 24 kHz, the first that folds into the band. Count output strobes in RTL simulation |
| 2.4 | Fixed-tone SNDR / ENOB | **`SNDR ≥ 74 dB` (`ENOB ≥ 12.0 bits`)** at `f_in = 1 kHz`, `-3 dBFS` differential, over `0–8 kHz` | Deferred `SNDR ≥ 84 dB` (`13.7 bits`) because the current noise budget exceeds the stretch allowance (DR-0001 §3) | FFT of the decimated output, ≥ 2^17 output samples at 32 kS/s, coherent tone, periodic 4-term Blackman-Harris window, exclude DC bins 0–4 and tone bin ±4. Sum noise and distortion over the remaining bins up to and including 8 kHz (bin `L/4`); bins above 8 kHz, including the 16 kHz output Nyquist, are outside the graded band. Window leakage from a line just above 8 kHz into bins `≤ L/4` stays in the sum (DR-0001 §4). Use circuit-calibrated B with passing T cross-check and circuit-derived full-band bounds (short FFT exclusions and remaining-band model error) or a qualifying long T run at every one of the 45 points. For either route, missing required bounds leave SNDR/ENOB pending. These bounds must include voltage-dependent MIM ratio distortion remaining after differential cancellation. Repeat with P evidence at the anchors (DR-0001 §4). Report achieved SNDR and ENOB at the stated tone, drive and bandwidth, and any amplitude-sweep peak separately. Ideal B gives the quantization floor |
| 2.5 | Dynamic range | **`≥ 78 dB`** | Deferred `≥ 86 dB` because the current noise budget exceeds the stretch allowance (DR-0001 §3) | `DR = 10·log10(P_0dBFS / P_N)` with `P_N` the input-referred thermal plus quantization noise in `0–8 kHz`; grade the unweighted decimated SNDR at `-60 dBFS` plus 60 dB with circuit noise included, using the long-record, cross-check and full-band bound protocol in DR-0001 §4. Reconcile with the noise budget of [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) with component estimates checked at `125 °C` |
| 2.6 | SFDR | **`≥ 80 dB`** at `f_in = 1 kHz`, `-3 dBFS`, over `0–8 kHz` | `≥ 90 dB` | FFT of the decimated output, largest nine-bin residual power sum in `0–8 kHz` (windows clipped at 8 kHz) relative to the tone; use row 2.4’s protocol at all 45 points and P anchors. SFDR remains pending until the spur bound includes residual voltage-dependent MIM ratio distortion (DR-0001 §4) |
| 2.7 | Differential input range | **`±1.60 V` differential (`0.8·V_REF`, `-1.94 dBFS`, written `-2 dBFS`) around `VCM = 1.65 V`**, linear; full scale `0 dBFS = ±2.0 V` differential | — | B: integrator swing at `-2 dBFS` (row 2.9) and sampled ideal spectral margin with `0.95 ≤ b1/a1 ≤ 1.05` (DR-0001 §5). T: demonstrate `0.95 ≤ b1/a1 ≤ 1.05` at all 45 points by the matching acceptance rule in DR-0001 §5: a justified local pair-mismatch model with at least 1000 independent samples per point, recorded seeds, controls and a one-sided 95% confidence lower bound of at least 99.7% yield. The pinned PDK MIM statistical section applies one global multiplier to every instance, so it cannot show local capacitor mismatch and does not qualify this row. The limit and row remain pending until this evidence is available. Rows 2.4 and 2.6 must also pass at `-2 dBFS` with circuit noise and the actual decimator, using the DR-0001 §4 qualification protocol at this drive |
| 2.8 | Total active power, analog modulator + digital decimator | **`≤ 3.5 mW`** at `tt`, `27 °C`, `3.3 V` | `≤ 2.0 mW` | analog: mean `VDD` current of the modulator over ≥ 2^14 clocks in T; digital: gate-level power of the placed-and-routed decimator with the modulator bitstream as activity; multiply mean current by VDD and report analog power, digital power and their sum for one channel at 32 kS/s. Report the external reference driver’s supply power separately over the same activity interval when characterized, including its quiescent draw. With ideal reference sources, report their pin currents and delivered power and leave driver supply power pending. It is excluded from the channel budget. Combine #3 analog current and #4 placed digital activity records against the 3.5 mW total. DR-0001 §4 gives planning allocations |
| 2.9 | Integrator output swing | **from post-reset edge 0, up to `-2 dBFS`, each integrator's differential peak-to-peak envelope is ≤ 70 % of VDD and each node's envelope is ≤ 70 % of its available symmetric linear OTA range about VCM** | — | B assumes 1.40 Vpp linear range per node and checks both limits with `python3 -I sim/behavioral/modulator_check.py` from zero state on the 1 kHz tone starting at a rising zero crossing and at either peak, and on each of 129 DC levels from −0.8 to +0.8 `V_REF`. Grade every updated state at nominal ratios, eight single-ratio changes and all 16 joint ±10 % endpoints for `(b1,a1,c1,a2)`. T must characterize each loaded OTA’s linear range and check both fractions from reset for ≥ 2^14 clocks at all 45 points ([DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) §4) |
| 2.10 | Macro area, modulator + routed digital decimator | **`≤ 0.40 mm²`** | `≤ 0.25 mm²` | `klt` area of the DRC-clean, LVS-matched modulator-plus-decimator layout. Report integrated macro width, height and bounding-box area, using #3 analog and #4 placed digital evidence |
| 2.11 **RATIFIED** | Output word | **16-bit two's complement, `code = floor(value × 32768 + 1/2)` (round-half-up, ties toward `+∞`), saturating: `+1.0 → +32767`, `-1.0 → -32768`**; 1 LSB = `V_REF/32768` = `61.04 µV` | — | RTL against the bit-exact model, including output-encoder values `±0.125 → ±4096` |

`ENOB = (SNDR − 1.76)/6.02`. The SFDR target is this specification's
addition: the README draft has no SFDR row, and `SNDR + 6 dB` is the
convention the same-PDK sibling `gf180-sar-adc` states in its README
([`REUSE.md`](../REUSE.md) §2).

## 3. Digital decimation filter

[DR-0003](decision-records/0003-output-rate-and-decimator-selection.md)
selects the chain and derives rows 3.1–3.5 and 3.7 at the 32 kS/s output. [DR-0002](decision-records/0002-decimator-architecture.md)
records the rejected 16 kS/s candidates and the grading methods. The
nominal clock, 8 kHz response endpoint and noise allocation apply throughout.

| # | Parameter | Target | Test condition |
|---|---|---|---|
| 3.1 | Architecture | **CIC order 4, `R = 32` (4.096 MHz to 128 kS/s), then a 53-tap linear-phase symmetric FIR decimating by 4 (128 kS/s to 32 kS/s). Total ratio 128.** Upstream `CIC_LOG2R = 5`, `FIR_LOG2D = 2`, `N_TAPS = 53`, `COEF_W = 18`; coefficients in [`decimator_selection.py`](../sim/behavioral/decimator_selection.py), integer sum `2¹⁸` | Document stage ratios, coefficients, sample phases and arithmetic. #2 verifies the implemented response against rows 3.3–3.5 and replaces the planning area and power of [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D6 with synthesis and placed results |
| 3.2 | Clock and output rate | **Decimator clock = modulator clock (4.096 MHz). One single-clock `dout_valid` strobe per output word at 32 kS/s, at frame counter 53 of 128.** | In RTL, check the first post-reset strobe at edge 53 and that successive strobes are 128 clocks (31.25 µs) apart, including during startup and after a second reset |
| 3.3 | Passband | **0–8 kHz, ripple ≤ 0.1 dB peak-to-peak, unity DC gain** | Grade the selected filter's quantized response on a ≤ 50 Hz grid including 8 kHz. Refine the response extrema, including any narrow features adjacent to 8 kHz |
| 3.4 | Single-tone alias rejection | **Whole-chain digital attenuation ≥ 80 dB at every frequency that folds into 0–8 kHz: from `f_out − f_B = 24` kHz to 2.048 MHz (within 8 kHz of each multiple of 32 kHz). Complete PCM alias ≤ −78 dBFS both before and after rounding.** **Stopband floor: ≥ 70 dB at every other frequency from 24 kHz to 2.048 MHz** (these land at 8–16 kHz in the output). Content at 8–24 kHz does not fold into 0–8 kHz; it reaches the output at 8–16 kHz (above 16 kHz, mirrored to `32 kHz − f`) and is the host's to filter. The verified pin limit at each folding frequency comes from the worst complete alias over admitted drives, phases and corners. `min(0, 80 − 78 − G_max(f))` dBFS is the isolated-line planning allocation, where `G_max(f)` bounds analog-to-bitstream fundamental gain (DR-0002 D3). At +1.75 dB gain the 80 dB bound leaves a 0 dBFS source at −78.25 dBFS or less, so it needs no external attenuation. An input within row 2.7 cannot saturate the output encoder | #2 grades the selected chain's whole-chain digital response on a ≤ 50 Hz grid including 24 kHz and every folding band, refines local minima and reports the worst margin, and likewise grades the 70 dB floor between the folding bands. After the row 3.7 discard, #2 grades coherent words from #3's blocker-only stream at the folding frequencies: with a wanted DC level or one sine below 8 kHz, grade the sample-wise difference from an aligned blocker-off capture separately before and after rounding (DR-0002 D3). Sweep relative phase; use the mean at output DC and the alternating mean at output Nyquist. The pin limit remains pending where complete-alias coverage is missing |
| 3.5 | Folded noise | **out-of-band content folded into `0–8 kHz` by the decimator `≤ 2 %` of the dynamic-range budget (`≤ 6.34e-10 V²`)** | Apply the quantized chain to the content strictly above 8 kHz and grade total power before PCM rounding, preserving the implemented sample and strobe phases, including register and filter delay. Use the unwindowed DFT on demonstrated periodic records: a periodic grade establishes the result for that input. For a DC input, find the exact orbit by integer state recurrence and map its signed spectrum through the chain's complex response; decimate the isolated out-of-band waveform directly with fixed strobes as a cross-check. Grade free-running inputs using a demonstrated period or a conservative bound. Sum bin powers times squared gain only for components established as uncorrelated. A line above 8 kHz that stays above 8 kHz in the 32 kS/s words is not folded and is not counted here; rows 2.4–2.6 count what their bins `≤ L/4` contain of it, up to about 3.3e-9 V² for lines found near 8000 Hz (DR-0003 D3). Repeat with qualifying non-ideal data from #3. [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D3 grades 2,129 exact DC orbits; the worst folds 5.66e-14 V² |
| 3.6 **RATIFIED** | 1-bit input encoding | **`din = 1` ⇔ `y = +1` ⇔ the modulator comparator decides the second integrator's differential output is `≥ 0`; `din = 0` ⇔ `y = -1`.** The zero threshold, including the assignment of exactly zero to `+1`, is the behavioral model's convention. It applies to the physical comparator only above its trip region, set by offset and hysteresis; this row assigns no decision inside that region. With `y = +1` the DAC feeds back `-V_REF` (`V_REFN` on the p side, `V_REFP` on the n side) in the following integrate phase. The feedback is negative: the DAC charge for `y = +1` steps both integrators’ differential outputs `x1` and `x2` downward, and for `y = -1` upward, where a positive input steps `x1` upward and a positive `x1` steps `x2` upward. The behavioral check emits the same mapping | RTL simulation with the behavioral bitstream; pin-level check in issue #2; transistor-level check of the DAC step sign at both integrators, and characterization of the comparator trip region (offset and hysteresis), in issue #3 |
| 3.7 | Reset and start-up | **Synchronous, active-high reset clears every register** (`dout = 0`, `dout_valid = 0`, frame counter restarted). Successive strobes are 128 clocks apart; the first is at edge 53. Discard the first 15 words after each reset. Word 16, at edge 1973 (481.7 µs), is the first whose whole input history follows reset | Check reset outputs and every subsequent strobe against the selected filter's digital timing, including after a second reset. With `S` the first settled input edge from #3, the first eligible word is `1 + ceil((S + 1796)/128)` at edge `128·(word − 1) + 53` ([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D5). Publish a worst-case reset-to-data limit for the intended acquisition use case |
| 3.8 **RATIFIED** | Output format | **Round-half-up to 16 bits and saturate at the row 2.11 rails.** Size the accumulator to prevent overflow across its full input range | After the discard interval, check constant ones and zeros for +32767 and −32768. At the implemented rounding and saturation stage, apply exact values +0.125 and −0.125 and require +4096 and −4096, and grade both half-LSB ties |

## 4. Proposal evidence and qualification

Rows marked **RATIFIED** above are interface definitions; their implementation
qualification is still pending. All other rows remain proposed. B establishes the ideal-loop swing tests in
row 2.9 and the nominal quantization floor. At the −2 dBFS tone the
ideal SQNR is 98.37 dB nominal and falls to 72.22 dB at one wide-stress
mismatch corner. In DR-0001 §5, the proposed ±5% matching requirement on
input/DAC gain recovers a minimum of 95.28 dB at the sampled spectral
cases. The prior 512-tap FIR exceeded the folded-noise allocation on 21 DC
inputs. The 15th-order recursive filter exceeded the same allocation at
+51/511 V_REF. The 19th-order filter passed 29,574 sampled DC cases,
with a worst upper bound of 3.221e−10 V². Eight admitted DC inputs outside
that set exceed the 6.34e−10 V² allocation in settled fixed-point records.
The worst gives 2.45038e−9 V² at −6/3071 V_REF with unity gain and loop
ratio 3/10. DR-0002 rejects this candidate and leaves architecture
selection open. Its worst bound for the 102 original-phase free-running
tone inputs was 1.322e−10 V² at 0.8 reference amplitude, input/DAC gain
41/40 and loop ratio 121/240.
[Exact DC counterexamples](../sim/behavioral/records/20261221-011634-8f0fc43.md)

A separate +511/261631 V_REF reset orbit at the same gain and loop
ratio gives a folded-power lower bound of 3.075e−9 V² from a single
line at 8000.030577 Hz. The line requires 6.880 dB attenuation with
the withdrawn filter's arithmetic allowance.
[Near-Nyquist DC regression](../sim/behavioral/records/20261221-014844-dc-edge.md)

At 8192 Hz the 19th-order candidate passed the entire sampled DC-plus-blocker grid
before and after PCM rounding. Across all 1746 blocker cases the worst
unrounded and rounded levels are −82.521 and −82.789 dBFS respectively.
These results cover sampled pin levels and phases in the ideal loop.
Circuit PVT and intermediate conditions still require a qualified mask.
[Near-edge qualification record](../sim/behavioral/records/20261220-232716-b2ee1be.md)

The selected 32 kS/s chain
([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md))
keeps the 4.096 MHz clock and
the 8 kHz band and moves the first folding frequency to 24 kHz. Over
2,129 exact DC orbits, including the eight counterexamples and the
+511/261631 orbit, its worst folded power is 5.66e-14 V² against the
6.34e-10 V² allocation; the same orbits decimated to 16 kS/s exceed it.
The +511/261631 line at 8000.03 Hz is reclassified by this, not attenuated:
it stays in the 32 kS/s words. A targeted search finds such lines up to
3.27e-9 V², 103 % of DR-0001's quantization share, partly counted by the
rows 2.4–2.6 estimator
([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D3).
With zero analog blanking its first digitally settled word is word 16
at edge 1973 (481.7 µs). #3's worst settled analog edge determines the
host discard count.
[Decimator selection record](../sim/behavioral/records/20261224-173614-7cb1933.md) ·
[Planning cost](decision-records/0003-output-rate-and-decimator-selection.md#d6-planning-cost)

This proposed-specification milestone defines the design-to limits and
test conditions of issue #1. Circuit, RTL and physical qualification
requires the implementations in issues #2–#4. Issue #2 waits on #1's
ratified decimator requirements, #3 is also blocked by #1, and #4 waits
on #2. The initial specification and subsequent implementation evidence
each need their applicable reviews. The table below records the
qualification status independently of the proposal status. The 84 dB
SNDR and 86 dB DR spectral stretches are deferred: even the first OTA
thermal planning estimate exceeds their total allowances (DR-0001 §3).
The nominal spectral tests still require the full qualification below.

| Rows | Current evidence | Qualification status and required evidence | Owner |
|---|---|---|---|
| 1.1–1.4, 2.9 | Ideal-loop swing with assumed 1.40 Vpp per-node OTA range, PDK MIM device and corner checks | **Pending.** Pinned GF180 netlists, explicit MOS and MIM model sections and bench, 45-point × 3 MIM-corner loaded linear range about VCM, swing from reset on all four nodes, headroom and settling with actual phase timing, worst PVT per metric and extracted-layout anchors (DR-0001 §4) | #3 |
| 2.4–2.7 | Ideal SQNR, analytical noise budget and sampled matching envelope | **Pending.** Row 2.7 matching evidence per the DR-0001 §5 acceptance rule (local pair-mismatch model, recorded seeds, negative control, yield and confidence). Obtain extracted effective gain ratios, noise-inclusive SNDR and SFDR at −3 dBFS and ±1.60 V including an independent bound on residual MIM ratio distortion at both drives, DR at −60 dBFS, 45-point calibrated model with passing short T spectral cross-checks, circuit-derived excluded-band and remaining-band error bounds, and post-layout anchors (DR-0001 §§4–5) | #3, with decimator from #2 |
| 2.8, 2.10 | 1.061 mA total current allowance at 3.3 V and estimated 0.027 mm² MIM plate area. [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D6 plans 0.30–0.35 mm² placed digital and 0.2–0.5 mW digital for the selected chain, before the analog area | **Pending.** Analog nominal current, placed digital activity power, combined channel power and integrated DRC-clean/LVS-matched macro dimensions | #2, #3 and #4, integration |
| 3.1, 3.3 | The selected CIC4 + 53-tap FIR chain: 0.0002 dB ripple, ≥ 93.65 dB at every folding frequency and ≥ 72.62 dB elsewhere from 24 kHz ([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D2) | **Pending.** #2 verifies the implemented integer response and schedule | #1 selection, #2 |
| 3.4 | In the ideal loop, −112.7 dBFS worst complete alias for a −20 dBFS 25 kHz blocker with a −3 dBFS wanted tone ([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) D4) | **Pending.** Frequency-dependent maximum pin level from the worst complete blocker-only aliases and paired blocker-induced errors before and after PCM rounding, covering admitted drives, phases, effective ratios and PVT | #2 with #3 |
| 3.5 | The selected chain folds at most 5.66e-14 V² over 2,129 exact DC orbits, including the eight counterexamples; the same orbits at 16 kS/s exceed the limit | **Pending on non-ideal data.** Repeat on implemented coefficients and qualifying non-ideal bitstreams | #1 selection, #2 and #3 |
| 2.1–2.3, 2.11, 3.2, 3.6–3.8 | External clock and word rates specified. Bit-exact arithmetic, strobe phase, discard count and reset tested for the selected 32 × 4 chain in the behavioral model | **Pending.** Verify the RTL sample history, first strobe phase and spacing from reset, digital discard count, polarity, DC codes, rounding ties and saturation. Combine the verified input history with #3's worst analog settling edge for row 3.7 | #1 timing, #2 RTL, #3 analog settling |

For integration, the proposed ±1.60 V linear input range and the blocker
pin limits await qualification. The usable tone band is 0–8 kHz at
32 kS/s; content at 8–24 kHz does not fold into it. External attenuation
is needed only for sources at and above 24 kHz, and a 15 kHz blocker no
longer aliases. The qualified blocker envelope must precede any claim of
supported pin levels. The host discard count is pending. For the selected
filter, publish the first word whose entire contributing input history
falls within #3's settled interval and whose output passes the
applicable tests in #2. Report its one-based index and elapsed time from
reset. Host software discards all preceding words. Report external
reference-drive power separately and report the integrated footprint's
width and height after layout.

If circuit or RTL evidence exposes a failed target, record the result
and revisit the design through a decision record. Each row becomes
qualified once its applicable implementation evidence passes the stated
tests.

- **Not in this block:** the on-die bandgap and reference buffer and any
  input mux or PGA (README, "Not being built yet").

## 5. README parity

The README draft table and this file agree row by row, with these
differences, each deliberate:

| README draft row | README text | This file | Why |
|---|---|---|---|
| Supply | 3.3 V ± 10 %, −40 to 125 °C | row 1.1, same | — |
| `f_s`, `OSR` | `f_s = 4.096 MHz`, `OSR = 128` (32 kS/s, 8 kHz); stretch `OSR = 256` | rows 2.2–2.3: decimation ratio 128, the README's `OSR`, `f_out = 32 kS/s`, `f_B = 8 kHz`, `N = 256`; deferred ratio 256 at 4 kHz and 16 kS/s | The README's `OSR` is the decimation ratio, not `N`. The draft cell gave 16 kS/s, which contradicted its own `f_s/128` = 32 kS/s; 16 kS/s with an 8 kHz band also leaves no transition band, which made rows 3.3–3.5 jointly infeasible ([DR-0003](decision-records/0003-output-rate-and-decimator-selection.md)). The README now gives 32 kS/s (issue #100) |
| SNDR / ENOB | ≥ 74 dB (≥ 12.0 bits) at 1 kHz, −3 dBFS, 8 kHz; stretch ≥ 84 dB | row 2.4, same nominal target, with 84 dB stretch deferred | 84 dB at −3 dBFS permits 3.991e-9 V² total; estimated first OTA thermal noise at 125 °C alone is 5.457e-9 V² (DR-0001 §3) |
| Dynamic range | ≥ 78 dB; stretch ≥ 86 dB | row 2.5, same nominal target with the definition made explicit and 86 dB stretch deferred | 86 dB permits 5.024e-9 V² total, also below the first OTA estimate (DR-0001 §3) |
| Input range | `V_REFP − V_REFN = 2.0 V`, `VCM = 1.65 V`, ±1.60 V differential (−2 dBFS) | row 2.7, same | `±1.60 V` is `0.8·V_REF = −1.94 dBFS`; "−2 dBFS" is kept as the row's label |
| Power | ≤ 3.5 mW; stretch ≤ 2.0 mW | row 2.8, same | — |
| Area | ≤ 0.40 mm²; stretch ≤ 0.25 mm² | row 2.10, same | — |
| — | no SFDR row | row 2.6 adds ≥ 80 dB; stretch ≥ 90 dB | a converter table without SFDR cannot be compared with public parts |
| — | no swing row | row 2.9 adds the `70 %` integrator swing bound | the `CLAUDE.md` rule, stated as a testable row |
| — | digital decimation filter, CIC4 ÷32 then a 53-tap FIR ÷4 | §3, same: ratio 128, CIC4 `R = 32` plus a 53-tap FIR ÷ 4 | The draft said `sinc³`; the README now names the selected chain (issue #100). The upstream uses CIC4 plus an FIR. [DR-0002](decision-records/0002-decimator-architecture.md) records the rejected 16 kS/s candidates; [DR-0003](decision-records/0003-output-rate-and-decimator-selection.md) records the selection |

## 6. Sources

- `README.md` of this repository: the draft target table (2026-12-20).
- [`spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md`](decision-records/0001-modulator-coefficients-and-ktc-budget.md):
  loop coefficients, swing definition and result, kT/C floor, noise budget.
- [`spec/decision-records/0002-decimator-architecture.md`](decision-records/0002-decimator-architecture.md):
  decimator architecture, rates, passband, stopband, folded noise.
- [`spec/decision-records/0003-output-rate-and-decimator-selection.md`](decision-records/0003-output-rate-and-decimator-selection.md):
  the 32 kS/s output rate, the selected CIC-plus-FIR chain, the folding rows and the planning cost.
- [Decimator selection record](../sim/behavioral/records/20261224-173614-7cb1933.md)
  for the response, model, DC-orbit, tone and blocker gates of the selected chain.
- [`sim/behavioral/records/20261220-125601-4a2fbfd.md`](../sim/behavioral/records/20261220-125601-4a2fbfd.md):
  ideal-loop evidence for rows 2.4, 2.5 and 2.9 and the folded-noise planning estimate.
- [Matching study and historical 255-tap results](../sim/behavioral/records/20261220-162357-7df4599.md)
  for the sampled gain and ratio envelope, original FIR response, periodic replays and rounded PCM.
- [512-tap response and PCM record](../sim/behavioral/records/20261220-172105-4a13e82.md)
  for the sampled passband and alias mask, tone replays and paired blocker checks.
- [Expanded DC-family and FIR feasibility record](../sim/behavioral/records/20261220-174117-a2e8bfb.md)
  for the passing +0.192 V control, the 21 folded-noise failures and the lower bound for the evaluated FIR class.
- [`2AMLogic/sky130-sigma-delta-adc` @ `6185d49a`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/spec/modulator-adc.md):
  the architecture being ported; its spec and records `DR-006`, `DR-007`.
- [`2AMLogic/gf180-opamp` @ `bd4455bb`](https://github.com/2AMLogic/gf180-opamp/blob/bd4455bb45629341e95e8c4ed5ee2705a023248b/spec/target-spec.md):
  the same-PDK sibling's 2.3 Vpp output-swing target. Row 2.9’s behavioral
  range assumption and required PVT characterization are given in DR-0001.
- gf180mcu PDK at open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`,
  `libs.tech/ngspice/sm141064_mim.spice`: the `cap_mim_2f0_m4m5_noshield`
  subcircuit for the `cap_mim_2f0fF` symbol used in
  [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md).
