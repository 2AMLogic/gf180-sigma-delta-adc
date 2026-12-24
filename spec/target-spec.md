# Target specification — gf180 delta-sigma ADC

- **Status**: **partially RATIFIED** (issue #1): only the interface rows 2.1,
  2.11, 3.6 and 3.8, each marked **RATIFIED** in its table. Every other
  row is **proposed**. The mark takes effect only when the pull request that
  carries it has its EE and market reviews and the operator's approval, and is
  merged (`CLAUDE.md` § ratification). Until then no row binds a design. A
  ratified row's references to a proposed row (for example the discard interval
  in row 3.8) do not ratify that row or its values. Rows 2.2 and 2.3 stay
  proposed until #1 settles the output rate and bandwidth.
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
  `f_s = 4.096 MHz` and 8 kHz. Under the usual definition
  `OSR = f_s/(2·f_B)` those numbers give 256. This specification keeps the
  README row text verbatim (§5) and writes `N = f_s/(2·f_B) = 256`, the
  nominal decimation ratio, wherever a noise-shaping or kT/C formula needs it. The
  README's 128 is that ratio divided by two.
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
| 2.2 | Decimation ratio and oversampling ratio | **`f_s / f_out = 256`, `N = f_s/(2·f_B) = 256`** (README: `OSR = 128`) | Deferred `N = 512` stretch at 4.096 MHz and 4 kHz bandwidth (README: `OSR = 256`) | Count 256 input clocks between nominal output strobes. For future stretch verification, count 512 clocks between strobes at 8 kS/s |
| 2.3 | Signal bandwidth and output rate | **`f_B = 8 kHz`, `f_out = f_s/256 = 16 kS/s`** | 4 kHz, 8 kS/s in the deferred row 2.2 mode | The recoverable tone band is below 8 kHz for arbitrary phase. Row 3.3 grades the filter response at 8 kHz. For a full-scale 15 kHz blocker, row 3.4’s +1.75 dB planning example allocates 44.81 dB of external attenuation at the blocker, 7 kHz above the band edge. The verified pin mask is pending. These rates do not establish that a suitable decimator exists: no evaluated filter meets rows 3.3–3.5 together with the band edge at output Nyquist, and selection is open in #1 ([DR-0002](decision-records/0002-decimator-architecture.md#architecture-selection-remains-open)). If none is found, this row returns through a decision record. Count output strobes in RTL simulation |
| 2.4 | Fixed-tone SNDR / ENOB | **`SNDR ≥ 74 dB` (`ENOB ≥ 12.0 bits`)** at `f_in = 1 kHz`, `-3 dBFS` differential, over `0–8 kHz` | Deferred `SNDR ≥ 84 dB` (`13.7 bits`) because the current noise budget exceeds the stretch allowance (DR-0001 §3) | FFT of the decimated output, ≥ 2^16 output samples, coherent tone, periodic 4-term Blackman-Harris window, exclude DC bins 0–4 and tone bin ±4, include Nyquist. Use circuit-calibrated B with passing T cross-check and circuit-derived full-band bounds (short FFT exclusions and remaining-band model error) or a qualifying long T run at every one of the 45 points. For either route, missing required bounds leave SNDR/ENOB pending. These bounds must include voltage-dependent MIM ratio distortion remaining after differential cancellation. Repeat with P evidence at the anchors (DR-0001 §4). Report achieved SNDR and ENOB at the stated tone, drive and bandwidth, and any amplitude-sweep peak separately. Ideal B gives the quantization floor |
| 2.5 | Dynamic range | **`≥ 78 dB`** | Deferred `≥ 86 dB` because the current noise budget exceeds the stretch allowance (DR-0001 §3) | `DR = 10·log10(P_0dBFS / P_N)` with `P_N` the input-referred thermal plus quantization noise in `0–8 kHz`; grade the unweighted decimated SNDR at `-60 dBFS` plus 60 dB with circuit noise included, using the long-record, cross-check and full-band bound protocol in DR-0001 §4. Reconcile with the noise budget of [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) with component estimates checked at `125 °C` |
| 2.6 | SFDR | **`≥ 80 dB`** at `f_in = 1 kHz`, `-3 dBFS`, over `0–8 kHz` | `≥ 90 dB` | FFT of the decimated output, largest nine-bin residual power sum in `0–8 kHz` relative to the tone; use row 2.4’s protocol at all 45 points and P anchors. SFDR remains pending until the spur bound includes residual voltage-dependent MIM ratio distortion (DR-0001 §4) |
| 2.7 | Differential input range | **`±1.60 V` differential (`0.8·V_REF`, `-1.94 dBFS`, written `-2 dBFS`) around `VCM = 1.65 V`**, linear; full scale `0 dBFS = ±2.0 V` differential | — | B: integrator swing at `-2 dBFS` (row 2.9) and sampled ideal spectral margin with `0.95 ≤ b1/a1 ≤ 1.05` (DR-0001 §5). T: demonstrate `0.95 ≤ b1/a1 ≤ 1.05` at all 45 points by the matching acceptance rule in DR-0001 §5: a justified local pair-mismatch model with at least 1000 independent samples per point, recorded seeds, controls and a one-sided 95% confidence lower bound of at least 99.7% yield. The pinned PDK MIM statistical section applies one global multiplier to every instance, so it cannot show local capacitor mismatch and does not qualify this row. The limit and row remain pending until this evidence is available. Rows 2.4 and 2.6 must also pass at `-2 dBFS` with circuit noise and the actual decimator, using the DR-0001 §4 qualification protocol at this drive |
| 2.8 | Total active power, analog modulator + digital decimator | **`≤ 3.5 mW`** at `tt`, `27 °C`, `3.3 V` | `≤ 2.0 mW` | analog: mean `VDD` current of the modulator over ≥ 2^14 clocks in T; digital: gate-level power of the placed-and-routed decimator with the modulator bitstream as activity; multiply mean current by VDD and report analog power, digital power and their sum for one channel at 16 kS/s. Report the external reference driver’s supply power separately over the same activity interval when characterized, including its quiescent draw. With ideal reference sources, report their pin currents and delivered power and leave driver supply power pending. It is excluded from the channel budget. Combine #3 analog current and #4 placed digital activity records against the 3.5 mW total. DR-0001 §4 gives planning allocations |
| 2.9 | Integrator output swing | **from post-reset edge 0, up to `-2 dBFS`, each integrator's differential peak-to-peak envelope is ≤ 70 % of VDD and each node's envelope is ≤ 70 % of its available symmetric linear OTA range about VCM** | — | B assumes 1.40 Vpp linear range per node and checks both limits with `python3 -I sim/behavioral/modulator_check.py` from zero state on the 1 kHz tone starting at a rising zero crossing and at either peak, and on each of 129 DC levels from −0.8 to +0.8 `V_REF`. Grade every updated state at nominal ratios, eight single-ratio changes and all 16 joint ±10 % endpoints for `(b1,a1,c1,a2)`. T must characterize each loaded OTA’s linear range and check both fractions from reset for ≥ 2^14 clocks at all 45 points ([DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) §4) |
| 2.10 | Macro area, modulator + routed digital decimator | **`≤ 0.40 mm²`** | `≤ 0.25 mm²` | `klt` area of the DRC-clean, LVS-matched modulator-plus-decimator layout. Report integrated macro width, height and bounding-box area, using #3 analog and #4 placed digital evidence |
| 2.11 **RATIFIED** | Output word | **16-bit two's complement, `code = floor(value × 32768 + 1/2)` (round-half-up, ties toward `+∞`), saturating: `+1.0 → +32767`, `-1.0 → -32768`**; 1 LSB = `V_REF/32768` = `61.04 µV` | — | RTL against the bit-exact model, including output-encoder values `±0.125 → ±4096` |

`ENOB = (SNDR − 1.76)/6.02`. The SFDR target is this specification's
addition: the README draft has no SFDR row, and `SNDR + 6 dB` is the
convention the same-PDK sibling `gf180-sar-adc` states in its README
([`REUSE.md`](../REUSE.md) §2).

## 3. Digital decimation filter

[DR-0002](decision-records/0002-decimator-architecture.md) derives the
numbers behind rows 3.3–3.5 and records the rejected candidates.
The nominal clock, 8 kHz response endpoint, 16 kS/s output and noise
allocation apply throughout the evaluation.

| # | Parameter | Target | Test condition |
|---|---|---|---|
| 3.1 | Architecture | **4.096 MHz to 16 kS/s, total ratio 256. Topology selection pending in #1.** | Document stage ratios, coefficients, sample phases and arithmetic. Demonstrate joint feasibility under rows 3.3–3.5 and estimate startup, area and power before adoption in #2. See [DR-0002](decision-records/0002-decimator-architecture.md#architecture-selection-remains-open) |
| 3.2 | Clock and output rate | **Decimator clock = modulator clock (4.096 MHz). One single-clock `dout_valid` strobe per output word at 16 kS/s.** | In RTL, check the first post-reset strobe against the phase specified for the selected filter. Check that successive strobes are 256 clocks (62.5 µs) apart, including during startup |
| 3.3 | Passband | **0–8 kHz, ripple ≤ 0.1 dB peak-to-peak, unity DC gain** | Grade the selected filter's quantized response on a ≤ 50 Hz grid including 8 kHz. Refine the response extrema, including any narrow features adjacent to 8 kHz |
| 3.4 | Single-tone alias rejection | **Whole-chain digital attenuation ≥ `A_min(f) = −0.1 + 80.1·(f−8)/16` dB for `8 < f < 24` (f in kHz), then ≥ 80 dB to 2.048 MHz. Complete PCM alias ≤ −78 dBFS both before and after rounding.** The verified pin limit at each frequency comes from the worst complete alias over admitted drives, phases and corners. `min(0, A_min(f) − 78 − G_max(f))` dBFS is the isolated-line planning allocation, where `G_max(f)` bounds analog-to-bitstream fundamental gain for the assumed conditions. At 15 kHz a +1.75 dB gain assumption allocates 44.81 dB of external attenuation for a 0 dBFS source. The ideal loop exceeds that gain at 150 kHz with unity DC gain (DR-0002 D3) | #2 grades the selected filter’s whole-chain digital response on a ≤ 50 Hz grid including the band edges and 15 kHz, refines local minima of attenuation minus the mask, and reports the worst margin. After row 3.7 discard, #2 grades coherent words from #3's blocker-only stream. With a wanted DC level or one sine below 8 kHz, grade the sample-wise difference from an aligned blocker-off capture separately before and after rounding (DR-0002 D3). Include a 1 kHz wanted tone at the 15 kHz blocker alias. Sweep relative phase, using the mean at output DC and alternating mean at Nyquist. The pin limit remains pending where complete-alias coverage is missing |
| 3.5 | Folded noise | **out-of-band content folded into `0–8 kHz` by the decimator `≤ 2 %` of the dynamic-range budget (`≤ 6.34e-10 V²`)** | Apply the quantized chain to the content strictly above 8 kHz and grade total power before PCM rounding. Preserve the implemented sample and strobe phases, including register and filter delay. Sum filtered complex amplitudes at each output bin, or decimate the isolated out-of-band waveform directly with fixed strobes. Use the unwindowed DFT on demonstrated periodic records. A periodic grade establishes the result for that input. To qualify the DC envelope, supply a conservative bound covering admitted input levels, gains and loop ratios, per DR-0002 §3. Grade free-running inputs using a demonstrated period or a conservative bound. Sum bin powers times squared gain only for components established as uncorrelated. Repeat with qualifying non-ideal data from #3. Report transition-only, stopband-only, cross term and total folded power alongside total output noise |
| 3.6 **RATIFIED** | 1-bit input encoding | **`din = 1` ⇔ `y = +1` ⇔ the modulator comparator decides the second integrator's differential output is `≥ 0`; `din = 0` ⇔ `y = -1`.** The zero threshold, including the assignment of exactly zero to `+1`, is the behavioral model's convention. It applies to the physical comparator only above its trip region, set by offset and hysteresis; this row assigns no decision inside that region. With `y = +1` the DAC feeds back `-V_REF` (`V_REFN` on the p side, `V_REFP` on the n side) in the following integrate phase. The feedback is negative: the DAC charge for `y = +1` steps both integrators’ differential outputs `x1` and `x2` downward, and for `y = -1` upward, where a positive input steps `x1` upward and a positive `x1` steps `x2` upward. The behavioral check emits the same mapping | RTL simulation with the behavioral bitstream; pin-level check in issue #2; transistor-level check of the DAC step sign at both integrators, and characterization of the comparator trip region (offset and hysteresis), in issue #3 |
| 3.7 | Reset and start-up | **Synchronous, active-high reset clears every register** (`dout = 0`, `dout_valid = 0`, frame counter restarted). Successive strobes are 256 clocks apart. The first strobe and discard count depend on the selected architecture | Check reset outputs and every subsequent strobe against the selected filter’s digital timing, including after a second reset. Verify the first settled output word and its time from reset using the implemented filter’s input history (#2) and the worst-case analog settling edge (#3). Publish a worst-case reset-to-data limit for the intended acquisition use case |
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

With zero analog blanking, the rejected candidate first gave a digitally
settled word at word 10004, active edge 2561087 (625.265625 ms).
The replacement's digital discard and #3's worst settled analog edge will
determine its host discard count.
[Candidate arithmetic, area and power](decision-records/0002-decimator-architecture.md#rejected-19th-order-candidate)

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
| 2.8, 2.10 | 1.061 mA total current allowance at 3.3 V and estimated 0.027 mm² MIM plate area. DR-0002's single-MAC proxy gives 0.46–0.53 mm² placed (0.345 mm² cells) plus the analog area, and 0.92–1.74 mW digital. The area projection exceeds 0.40 mm² and the upper power estimate exceeds the 1.0 mW allocation | **Pending.** Analog nominal current, placed digital activity power, combined channel power and integrated DRC-clean/LVS-matched macro dimensions | #2, #3 and #4, integration |
| 3.1, 3.3 | The rejected 19th-order chain passed the digital response checks at 256 clocks/word | **Selection pending.** Demonstrate joint feasibility in #1, then verify the implemented integer response and schedule | #1, #2 |
| 3.4 | The rejected candidate passed 1746 sampled blocker cases, including 1440 observations at 8192 Hz | **Pending.** Frequency-dependent maximum pin level from the worst complete blocker-only aliases and paired blocker-induced errors before and after PCM rounding, covering admitted drives, phases, effective ratios and PVT | #2 with #3 |
| 3.5 | The 19th-order candidate fails eight exact DC orbits. Its earlier DC and tone samples remain historical controls | **Failed on the evaluated candidate.** Establish a DC envelope bound for the replacement in #1. Repeat on implemented coefficients and qualifying non-ideal bitstreams | #1, #2 and #3 |
| 2.1–2.3, 2.11, 3.2, 3.6–3.8 | External clock and word rates specified. Bit-exact arithmetic and reset timing tested for the rejected 64 × 4 chain | **Pending.** Verify the RTL sample history, first strobe phase and spacing from reset, digital discard count, polarity, DC codes, rounding ties and saturation. Combine the verified input history with #3’s worst analog settling edge for row 3.7 | #1 timing, #2 RTL, #3 analog settling |

For integration, the proposed ±1.60 V linear input range and the blocker
pin limits await qualification. The usable arbitrary-phase tone band is
below 8 kHz at 16 kS/s. The 44.81 dB external attenuation example at 15 kHz
is conditional on the stated planning gain. The qualified blocker envelope
must precede any claim of supported pin levels. The host discard count
is pending. For the filter selected in #1, publish the first word whose
entire contributing input history falls within #3’s settled interval
and whose output passes the applicable tests in #2. Report its one-based
index and elapsed time from reset. Host software discards all preceding words. Report external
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
| `f_s`, `OSR` | `f_s = 4.096 MHz`, `OSR = 128` (16 kS/s, 8 kHz); stretch `OSR = 256` | rows 2.2–2.3: nominal decimation 256, `N = 256`. Deferred stretch `N = 512` halves the bandwidth and output rate at the same clock | `OSR = f_s/(2·f_B)` is 256 at these rates; 128 is half the nominal decimation ratio. Section 3 and the present behavioral evidence cover the nominal mode. The README text is not edited by this issue; the README row is corrected when the README is next touched |
| SNDR / ENOB | ≥ 74 dB (≥ 12.0 bits) at 1 kHz, −3 dBFS, 8 kHz; stretch ≥ 84 dB | row 2.4, same nominal target, with 84 dB stretch deferred | 84 dB at −3 dBFS permits 3.991e-9 V² total; estimated first OTA thermal noise at 125 °C alone is 5.457e-9 V² (DR-0001 §3) |
| Dynamic range | ≥ 78 dB; stretch ≥ 86 dB | row 2.5, same nominal target with the definition made explicit and 86 dB stretch deferred | 86 dB permits 5.024e-9 V² total, also below the first OTA estimate (DR-0001 §3) |
| Input range | `V_REFP − V_REFN = 2.0 V`, `VCM = 1.65 V`, ±1.60 V differential (−2 dBFS) | row 2.7, same | `±1.60 V` is `0.8·V_REF = −1.94 dBFS`; "−2 dBFS" is kept as the row's label |
| Power | ≤ 3.5 mW; stretch ≤ 2.0 mW | row 2.8, same | — |
| Area | ≤ 0.40 mm²; stretch ≤ 0.25 mm² | row 2.10, same | — |
| — | no SFDR row | row 2.6 adds ≥ 80 dB; stretch ≥ 90 dB | a converter table without SFDR cannot be compared with public parts |
| — | no swing row | row 2.9 adds the `70 %` integrator swing bound | the `CLAUDE.md` rule, stated as a testable row |
| — | "digital `sinc³` decimation filter" | §3 specifies ratio 256. Topology selection is pending | The upstream uses CIC4 plus an FIR. [DR-0002](decision-records/0002-decimator-architecture.md) records why the evaluated candidates failed the 16 kS/s mode's requirements |

## 6. Sources

- `README.md` of this repository: the draft target table (2026-12-20).
- [`spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md`](decision-records/0001-modulator-coefficients-and-ktc-budget.md):
  loop coefficients, swing definition and result, kT/C floor, noise budget.
- [`spec/decision-records/0002-decimator-architecture.md`](decision-records/0002-decimator-architecture.md):
  decimator architecture, rates, passband, stopband, folded noise.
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
