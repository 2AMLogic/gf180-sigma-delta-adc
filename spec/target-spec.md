# Target specification — gf180 delta-sigma ADC

- **Status**: **proposed** (issue #1). Ratified only by the operator's approval of
  the pull request that carries this file after its EE and market reviews
  (`CLAUDE.md` § ratification). Until then no row binds a design.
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
  cross-checked model defined in DR-0001 §4. The
  current behavioral evidence is record
  [`20261220-125601-4a2fbfd`](../sim/behavioral/records/20261220-125601-4a2fbfd.md).
  The supplemental [matching and integer-filter feasibility run](../sim/behavioral/records/20261220-162357-7df4599.md)
  adds sampled spectral and rounded PCM evidence under B.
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
| 2.1 | Modulator clock `f_s` | **4.096 MHz** | — | measure the input period (244.140625 ns), count 256 rising edges between output strobes and measure their 62.5 µs interval in RTL simulation |
| 2.2 | Decimation ratio and oversampling ratio | **`f_s / f_out = 256`, `N = f_s/(2·f_B) = 256`** (README: `OSR = 128`) | Deferred `N = 512` stretch at 4.096 MHz and 4 kHz bandwidth (README: `OSR = 256`) | Count 32 × 8 clocks per nominal output strobe (128 → 16 kS/s). For future stretch verification, count 64 clocks per CIC sample (64 kS/s) and eight CIC samples per FIR output (8 kS/s), or 512 clocks per output strobe |
| 2.3 | Signal bandwidth and output rate | **`f_B = 8 kHz`, `f_out = f_s/256 = 16 kS/s`** | 4 kHz, 8 kS/s in the deferred row 2.2 mode | The recoverable tone band is below 8 kHz for arbitrary phase. Row 3.3 grades the filter response at 8 kHz. For a full-scale 15 kHz blocker, row 3.4’s +1.75 dB planning example allocates 44.81 dB of external attenuation at the blocker, 7 kHz above the band edge. The verified pin mask is pending. Count output strobes in RTL simulation |
| 2.4 | Fixed-tone SNDR / ENOB | **`SNDR ≥ 74 dB` (`ENOB ≥ 12.0 bits`)** at `f_in = 1 kHz`, `-3 dBFS` differential, over `0–8 kHz` | Deferred `SNDR ≥ 84 dB` (`13.7 bits`) because the current noise budget exceeds the stretch allowance (DR-0001 §3) | FFT of the decimated output, ≥ 2^16 output samples, coherent tone, periodic 4-term Blackman-Harris window, exclude DC bins 0–4 and tone bin ±4, include Nyquist. Use circuit-calibrated B with passing T cross-check and circuit-derived full-band bounds (short FFT exclusions and remaining-band model error) or a qualifying long T run at every one of the 45 points. For either route, missing required bounds leave SNDR/ENOB pending. These bounds must include voltage-dependent MIM ratio distortion remaining after differential cancellation. Repeat with P evidence at the anchors (DR-0001 §4). Report achieved SNDR and ENOB at the stated tone, drive and bandwidth, and any amplitude-sweep peak separately. Ideal B gives the quantization floor |
| 2.5 | Dynamic range | **`≥ 78 dB`** | Deferred `≥ 86 dB` because the current noise budget exceeds the stretch allowance (DR-0001 §3) | `DR = 10·log10(P_0dBFS / P_N)` with `P_N` the input-referred thermal plus quantization noise in `0–8 kHz`; grade the unweighted decimated SNDR at `-60 dBFS` plus 60 dB with circuit noise included, using the long-record, cross-check and full-band bound protocol in DR-0001 §4. Reconcile with the noise budget of [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) with component estimates checked at `125 °C` |
| 2.6 | SFDR | **`≥ 80 dB`** at `f_in = 1 kHz`, `-3 dBFS`, over `0–8 kHz` | `≥ 90 dB` | FFT of the decimated output, largest nine-bin residual power sum in `0–8 kHz` relative to the tone; use row 2.4’s protocol at all 45 points and P anchors. SFDR remains pending until the spur bound includes residual voltage-dependent MIM ratio distortion (DR-0001 §4) |
| 2.7 | Differential input range | **`±1.60 V` differential (`0.8·V_REF`, `-1.94 dBFS`, written `-2 dBFS`) around `VCM = 1.65 V`**, linear; full scale `0 dBFS = ±2.0 V` differential | — | B: integrator swing at `-2 dBFS` (row 2.9) and sampled ideal spectral margin with `0.95 ≤ b1/a1 ≤ 1.05` (DR-0001 §5). T: demonstrate `0.95 ≤ b1/a1 ≤ 1.05` at all 45 points by the matching acceptance rule in DR-0001 §5: a justified local pair-mismatch model with at least 1000 independent samples per point, recorded seeds, controls and a one-sided 95% confidence lower bound of at least 99.7% yield. The pinned PDK MIM statistical section applies one global multiplier to every instance, so it cannot show local capacitor mismatch and does not qualify this row. The limit and row remain pending until this evidence is available. Rows 2.4 and 2.6 must also pass at `-2 dBFS` with circuit noise and the actual decimator, using the DR-0001 §4 qualification protocol at this drive |
| 2.8 | Total active power, analog modulator + digital decimator | **`≤ 3.5 mW`** at `tt`, `27 °C`, `3.3 V` | `≤ 2.0 mW` | analog: mean `VDD` current of the modulator over ≥ 2^14 clocks in T; digital: gate-level power of the placed-and-routed decimator with the modulator bitstream as activity; multiply mean current by VDD and report analog power, digital power and their sum for one channel at 16 kS/s. Report the external reference driver’s supply power separately over the same activity interval when characterized, including its quiescent draw. With ideal reference sources, report their pin currents and delivered power and leave driver supply power pending. It is excluded from the channel budget. Combine #3 analog current and #4 placed digital activity records against the 3.5 mW total. DR-0001 §4 gives planning allocations |
| 2.9 | Integrator output swing | **from post-reset edge 0, up to `-2 dBFS`, each integrator's differential peak-to-peak envelope is ≤ 70 % of VDD and each node's envelope is ≤ 70 % of its available symmetric linear OTA range about VCM** | — | B assumes 1.40 Vpp linear range per node and checks both limits with `python3 -I sim/behavioral/modulator_check.py` from zero state on the 1 kHz tone starting at a rising zero crossing and at either peak, and on each of 129 DC levels from −0.8 to +0.8 `V_REF`. Grade every updated state at nominal ratios, eight single-ratio changes and all 16 joint ±10 % endpoints for `(b1,a1,c1,a2)`. T must characterize each loaded OTA’s linear range and check both fractions from reset for ≥ 2^14 clocks at all 45 points ([DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md) §4) |
| 2.10 | Macro area, modulator + routed digital decimator | **`≤ 0.40 mm²`** | `≤ 0.25 mm²` | `klt` area of the DRC-clean, LVS-matched modulator-plus-decimator layout. Report integrated macro width, height and bounding-box area, using #3 analog and #4 placed digital evidence |
| 2.11 | Output word | **16-bit two's complement, `code = round(value × 32768)`, saturating: `+1.0 → +32767`, `-1.0 → -32768`**; 1 LSB = `V_REF/32768` = `61.04 µV` | — | RTL against the bit-exact model, including `±0.125 → ±4096` after settling |

`ENOB = (SNDR − 1.76)/6.02`. The SFDR target is this specification's
addition: the README draft has no SFDR row, and `SNDR + 6 dB` is the
convention the same-PDK sibling `gf180-sar-adc` states in its README
([`REUSE.md`](../REUSE.md) §2).

## 3. Digital decimation filter

[DR-0002](decision-records/0002-decimator-architecture.md) derives the
numbers behind rows 3.3–3.5 and documents the evaluated architecture and
ratios. Issue #1 must select a feasible decimator before issue #2 can
adopt it for RTL adaptation, verification and pin enforcement.

| # | Parameter | Target | Test condition |
|---|---|---|---|
| 3.1 | Architecture | **CIC, order 4, `R = 32`, `M = 1`, then a symmetric FIR decimating by 8, with up to 512 taps**; retargeted from the pinned upstream `decimator.v` ([`REUSE.md`](../REUSE.md)); architecture decision pending due to row 3.5 conflict (DR-0002 §3) | frequency response computed from the quantized coefficients in the committed RTL, times the analytic CIC response |
| 3.2 | Stage rates | **`4.096 MHz → 128 kS/s` after the CIC, `→ 16 kS/s` after the FIR**; decimator clock = modulator clock `f_s`; one `dout_valid` strobe per output word (`f_s/256`) | cycle-accurate RTL simulation against the model, CIC sample every 7.8125 µs (32 clocks) on edges 31, 63, … from the pre-edge integrator state, using the prior frame’s history per D7; first output strobe at zero-based post-reset edge `N_mac − 1` (255 at 512 taps), then every 62.5 µs (256 clocks) |
| 3.3 | Passband | **`0–8 kHz`, ripple `≤ 0.1 dB` peak-to-peak, unity DC gain** (the CIC droop of `−0.223 dB` at 8 kHz is compensated by the FIR) | response on a `≤ 50 Hz` grid, 8 kHz included. The DR-0002 §3 integer response candidate gives 0.09765 dB ripple under B |
| 3.4 | Single-tone alias rejection | **Whole-chain digital attenuation ≥ `A_min(f) = −0.1 + 80.1·(f−8)/16` dB for `8 < f < 24` (f in kHz), then ≥ 80 dB to 2.048 MHz. Complete PCM alias ≤ −78 dBFS both before and after rounding.** The verified pin limit at each frequency comes from the worst complete alias over admitted drives, phases and corners. `min(0, A_min(f) − 78 − G_max(f))` dBFS is the isolated-line planning allocation, where `G_max(f)` bounds analog-to-bitstream fundamental gain for the assumed conditions. At 15 kHz a +1.75 dB gain assumption allocates 44.81 dB of external attenuation for a 0 dBFS source. The ideal loop exceeds that gain at 150 kHz with unity DC gain (DR-0002 D3) | #2 grades the analytic CIC × quantized FIR on a ≤ 50 Hz grid including the band edges and 15 kHz, refines local minima of attenuation minus the mask, and reports the worst margin. After row 3.7 discard, #2 grades coherent words from #3's blocker-only stream. With a wanted DC level or one sine below 8 kHz, grade the sample-wise difference from an aligned blocker-off capture separately before and after rounding (DR-0002 D3). Include a 1 kHz wanted tone at the 15 kHz blocker alias. Sweep relative phase, using the mean at output DC and alternating mean at Nyquist. The pin limit remains pending where complete-alias coverage is missing |
| 3.5 | Folded noise | **out-of-band content folded into `0–8 kHz` by the decimator `≤ 2 %` of the dynamic-range budget (`≤ 6.34e-10 V²`)** ([DC-family feasibility record](../sim/behavioral/records/20261220-174117-a2e8bfb.md)) | Apply the actual quantized chain to the content above 8 kHz and grade total power before PCM rounding. Preserve D7’s registered CIC phase, including its four-clock delay; sum filtered complex amplitudes at each output bin, or decimate the isolated out-of-band waveform directly with fixed strobes. Attribute the 8 kHz edge using the unwindowed DFT on periodic records. Require a demonstrated periodic record or conservative upper bound on actual folded power for a PASS, per DR-0002 §3. Free-running cases without either are pending. Sum bin powers times squared gain only for components established as uncorrelated (DR-0002 §3). Repeat with the available non-ideal data from #3. Report transition-only, stopband-only, cross term and total folded power alongside the total output noise |
| 3.6 | 1-bit input encoding | **`din = 1` ⇔ `y = +1` ⇔ the modulator comparator decides the second integrator's differential output is `≥ 0`; `din = 0` ⇔ `y = -1`.** With `y = +1` the DAC feeds back `-V_REF` (`V_REFN` on the p side, `V_REFP` on the n side) in the following integrate phase. The behavioral check emits the same mapping | RTL simulation with the behavioral bitstream; pin-level check in issue #2 |
| 3.7 | Reset and start-up | **synchronous, active-high reset clears every register** (`dout = 0`, `dout_valid = 0`, frame counter restarted). The first `⌈N_taps/8⌉ + 1` output words after reset are start-up transient and are discarded: **65 words at the 512-tap maximum**. `dout_valid` is not held off during them | check every strobe after reset, including the 65 discarded words and first retained word 66 at 512 taps, on edge 16895 (4.125 ms counting from the start of the first active clock period, DR-0002 D7). Combine the demonstrated analog settling edge with the D7 filter support bound and report the integrated first settled word and time |
| 3.8 | Output format | as row 2.11: round-half-up to 16 bits, **saturating, never wrapping**; the FIR accumulator width is the no-overflow bound for any CIC output | after the discard interval, check constant ones and zeros for +32767 and −32768. Repeated 16-bit patterns with nine or seven ones must give +4096 or −4096 respectively, and grade both half-LSB ties with the pre-rounding MAC values in DR-0002 §4 |

## 4. Proposal evidence and qualification

All rows remain proposed. B establishes the ideal-loop swing tests in
row 2.9 and the nominal quantization floor. At the −2 dBFS tone the
ideal SQNR is 98.37 dB nominal and falls to 72.22 dB at one wide-stress
mismatch corner. In DR-0001 §5, the proposed ±5% matching requirement on
input/DAC gain recovers a minimum of 95.28 dB at the sampled spectral
cases. The revised 512-tap FIR passes the sampled digital mask and
ripple, all 100 matching replays and the three 15/17 kHz coherent
replays. The nominal ideal loop repeats exactly every 500 clocks at
+0.192 V DC. The revised chain gives **3.49403e−10 V²** against the
6.33957e−10 V² fold allocation. The original 255-tap chain gives
1.07125e−9 V². The expanded exact DC family nevertheless finds 19 nominal
and two stressed failures, including **1.14422e−9 V²** at ±90/127 V_REF
(±1.41732 V), 1.805 times the row 3.5 limit. The numerical lower-bound
study in DR-0002 §3 finds a minimum folded power above the limit for both
even and odd symmetric FIR classes up to 512 taps under the proposed
coefficient and response constraints. **Architecture feasibility is open.**
Resolve the architecture decision before #2 adopts a filter. All limits
remain proposed at their original values. The free-running tone cases
still need a demonstrated period or a bound. The replay controls appear in
[DR-0002 §3](decision-records/0002-decimator-architecture.md#3-folded-noise-arithmetic).

At 8192 Hz and −78.8888 dBFS the revised chain passes both PCM grades
in 500- and 2000-word paired captures with the wanted DC input from
the original failure. All 1,440 records on the sampled drive, phase
and ratio grid pass. Circuit PVT and coverage between sampled points
remain due for a qualified pin mask. See the
[revised record](../sim/behavioral/records/20261220-172105-4a13e82.md).
The digitally retained word is word 66, at edge 16895 for 512 taps.
Issue #2 verifies the paired sample reads, strobe and reset, and #3
supplies the analog settling edge for the integrated startup time.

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
| 2.8, 2.10 | 1.061 mA total current allowance at 3.3 V, planning power allocations and estimated 0.027 mm² MIM plate area | **Pending.** Analog nominal current, placed digital activity power, combined channel power and integrated DRC-clean/LVS-matched macro dimensions | #3 and #4, integration |
| 3.1, 3.3 | Passing sampled response of the 512-tap integer candidate; row 3.5 feasibility conflict | **Architecture decision pending.** Establish a jointly feasible response and folded-noise design before implementation, then grade the implemented integer coefficients and quantized response | #1 decision, #2 verification |
| 3.4 | Revised filter passes the sampled 8192 Hz grid in both PCM grades | **Pending.** Frequency-dependent maximum pin level from the worst complete blocker-only aliases and paired blocker-induced errors before and after PCM rounding, covering admitted drives, phases, effective ratios and PVT | #2 with #3 |
| 3.5 | **Behavioral FAIL.** 21 exact periodic DC cases exceed the limit despite the passing +0.192 V control and 100 matching-tone replays. The numerical lower bound for the proposed FIR class also exceeds the limit | **Architecture decision pending.** Establish a replacement design meeting the same limits before #2 adopts it. Regrade the full DC family and qualifying streams with demonstrated periodicity or conservative upper bounds including coherent cross terms, and the available non-ideal data through the implemented quantized chain | #1 decision, #2 with #3 |
| 2.1–2.3, 2.11, 3.2, 3.6–3.8 | Specified clocks/rates and bit-exact behavioral arithmetic and timing tests | **Pending.** RTL from reset, CIC pre-edge phase and frame-start sample history, actual clock/strobe periods, last-tap inclusion and addressing, first digitally retained word 66 at edge 16895 for 512 taps, polarity, DC codes, rounding ties and saturation. For row 3.7 combine #3’s worst analog settling edge with the D7 input-history bound to establish the first integrated settled word | #2 with #3 for integrated start-up |

For integration, the proposed ±1.60 V linear input range and the blocker
pin limits await qualification. The usable arbitrary-phase tone band is
below 8 kHz at 16 kS/s. The 44.81 dB external attenuation example at 15 kHz
is conditional on the stated planning gain. The qualified blocker envelope
must precede any claim of supported pin levels. Host software must discard
words 1–65 after reset at the maximum tap count. Use the DR-0002 D7
integrated start-up rule with #3's worst-case analog settling edge to
establish and report the first settled output word and elapsed time.
Integrated start-up evidence remains pending. Report external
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
| — | "digital `sinc³` decimation filter" | §3: CIC order 4 plus FIR | the pinned upstream filter is not a `sinc³`; [DR-0002](decision-records/0002-decimator-architecture.md) records that "`sinc³`" is shorthand for the chain |

## 6. Sources

- `README.md` of this repository: the draft target table (2026-12-20).
- [`spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md`](decision-records/0001-modulator-coefficients-and-ktc-budget.md):
  loop coefficients, swing definition and result, kT/C floor, noise budget.
- [`spec/decision-records/0002-decimator-architecture.md`](decision-records/0002-decimator-architecture.md):
  decimator architecture, rates, passband, stopband, folded noise.
- [`sim/behavioral/records/20261220-125601-4a2fbfd.md`](../sim/behavioral/records/20261220-125601-4a2fbfd.md):
  ideal-loop evidence for rows 2.4, 2.5 and 2.9 and the folded-noise planning estimate.
- [`sim/behavioral/records/20261220-162357-7df4599.md`](../sim/behavioral/records/20261220-162357-7df4599.md):
  sampled matching envelope, integer-filter response, periodic-replay folded-noise grading and rounded PCM feasibility.
- [`2AMLogic/sky130-sigma-delta-adc` @ `6185d49a`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/spec/modulator-adc.md):
  the architecture being ported; its spec and records `DR-006`, `DR-007`.
- [`2AMLogic/gf180-opamp` @ `bd4455bb`](https://github.com/2AMLogic/gf180-opamp/blob/bd4455bb45629341e95e8c4ed5ee2705a023248b/spec/target-spec.md):
  the same-PDK sibling's 2.3 Vpp output-swing target. Row 2.9’s behavioral
  range assumption and required PVT characterization are given in DR-0001.
- gf180mcu PDK at open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`,
  `libs.tech/ngspice/sm141064_mim.spice`: the `cap_mim_2f0_m4m5_noshield`
  subcircuit for the `cap_mim_2f0fF` symbol used in
  [DR-0001](decision-records/0001-modulator-coefficients-and-ktc-budget.md).
