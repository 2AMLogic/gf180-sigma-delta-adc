# 0002: Decimator architecture and its passband, stopband and folded-noise rows

- **Status**: proposed; ratified only by the operator's approval of the pull
  request that carries it (issue #1), after its EE and market reviews.
  The target table marks rows 3.6 and 3.8 for partial ratification; rows
  3.1–3.5 and 3.7 and this record's architecture content stay proposed.
  **Superseded in part by [DR-0003](0003-output-rate-and-decimator-selection.md)**
  (2026-12-24): the 16 kS/s rate geometry and the open selection below are
  replaced by a 32 kS/s output and a selected chain. The rejected
  candidates, counterexamples and grading methods below remain evidence.
- **Date**: 2026-12-20
- **Decided by**: Loom Builder agent, issue #1
- **Evidence**: the ideal-loop bitstream noise spectrum of behavioral record
  [`sim/behavioral/records/20261220-125601-4a2fbfd.md`](../../sim/behavioral/records/20261220-125601-4a2fbfd.md)
  and analytic filter responses. The [revised integer-filter record](../../sim/behavioral/records/20261220-172105-4a13e82.md)
  exercises the 512-tap candidate and retains the original 255-tap
  coefficients for the failing controls. The [DC-family and FIR feasibility
  record](../../sim/behavioral/records/20261220-174117-a2e8bfb.md)
  establishes a conflict between the proposed one-multiplier FIR and
  row 3.5. The earlier [recursive-filter study](../../sim/behavioral/records/20261220-221050-b34d858.md)
  and [original-phase derivation](../../sim/behavioral/records/20261220-225425-1627feb.md)
  apply to the 15th-order filter. The [near-edge qualification record](../../sim/behavioral/records/20261220-232716-b2ee1be.md)
  carries the earlier passing samples for the 19th-order candidate. The
  [exact DC counterexamples](../../sim/behavioral/records/20261221-011634-8f0fc43.md)
  supersede its feasibility conclusion.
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

The filter mask and behavioral evidence below apply to the nominal rate. The
deferred row 2.2 stretch keeps the 4.096 MHz clock and halves the bandwidth
to 4 kHz. A CIC ratio of 64 followed by a decimate-by-8 stage gives 64 kS/s
and 8 kS/s respectively. Qualifying that mode requires its own taps and response tests.

Two consequences of the nominal rates drive every number below.

- **The alias bands are contiguous.** Decimating to 16 kS/s folds a
  component at `f` to `|f − k·16 kHz|`; only `f` within 8 kHz of a multiple
  of 16 kHz lands in `0–8 kHz`, and those bands tile `8 kHz … f_s/2`
  without gaps. Every frequency above 8 kHz is an alias frequency, so there
  is no "elsewhere" band to grade at a lower floor as in the upstream's
  `DR-006`; the transition band is where a practical filter cannot comply.
- **The loop's noise rises as `f⁴` to about 0.5 MHz, then flattens.** The
  record's ideal-loop spectrum at `-2 dBFS` (V²/Hz): 2.9e-16 at 2 kHz,
  6.1e-14 at 8 kHz, 6.4e-13 at 16 kHz, 1.7e-11 at 32 kHz, 1.5e-10 at
  64 kHz, 3.8e-9 at 128 kHz, 7.4e-8 at 256 kHz, 7.3e-7 at 512 kHz,
  1.8e-6 at 1–2 MHz. In-band quantization noise `P_q` is 1.861e-10 V²;
  the noise above 8 kHz is of the order of the signal power itself.

## Decision

### Architecture selection remains open

*Historical as of 2026-12-24: [DR-0003](0003-output-rate-and-decimator-selection.md)
resolves this section by moving the first folding frequency to 24 kHz
through a 32 kS/s output.*

Reject the 19th-order recursive chain for issue #2. At unity input/DAC
gain and loop ratio 3/10, all eight reset orbits at ±3/1535, ±4/2047,
±3/3071 and ±6/3071 of the reference exceed row 3.5 in fixed-point
PCM before rounding. The worst, −6/3071, gives 2.45038e−9 V² against
6.33957e−10 V². The signed fold gives a lower bound of 2.42218e−9 V²
for that orbit after allowing for fixed-point arithmetic. The earlier
29,574 exact DC cases remain valid for their sampled inputs.

The +3/1535 orbit gives a necessary filter constraint. The period 1535
is coprime with 256, so distinct input DFT bins map to distinct word-rate
bins and higher harmonics cannot cancel the third harmonic. Its frequency
is 8005.211726 Hz and its RMS voltage before filtering is 61.3335 µV.
The entire folded-noise allocation allows 25.1785 µV RMS. Even allowing
the candidate's full 0.2874 µV RMS rounding error to cancel part of the
line, this single harmonic needs at least 7.63 dB attenuation. The
candidate gives only 4.63 dB there. A replacement with different
arithmetic must use its own error allowance. This is a necessary
condition on filters using the same modulator, with whole-chain folded
power still to be bounded.

The [longer exact DC orbit](../../sim/behavioral/records/20261221-014844-dc-edge.md)
at +511/261631 V_REF and loop ratio 3/10 puts a 56.227 µV RMS line just
0.030577 Hz above 8 kHz. With the same arithmetic allowance it needs
6.880 dB attenuation there. The withdrawn chain gives 0.076 dB and
the line alone proves at least 3.075e−9 V² of folded power. The exact
arithmetic FIR bound in that record requires over 1.02 s of whole-chain
input history for the same modulator, even before adding analog
settling. Use this line as an early architecture screen alongside the
eight full-orbit regressions. A replacement must also pass the
full-envelope bound below.

Keep the 4.096 MHz clock, 16 kS/s output, 8 kHz response endpoint,
0.1 dB ripple and row 3.5 allocation. Issue #1 must demonstrate a
replacement filter or a revised modulator/filter pair against those
targets before #2 adopts it. Require a conservative bound covering the
admitted DC levels, input/DAC gain and loop ratio, alongside the exact
orbit regressions. The set of admitted DC levels is continuous. Adding
denominators can find new violations and leaves the unsampled levels
unqualified. Changing the modulator also requires a new swing, noise and
matching assessment under DR-0001.

The 19th-order chain also projects 0.46–0.53 mm² of digital area against
the integrated 0.40 mm² target and 625.265625 ms of digital startup
before analog blanking. Require a replacement schedule, area and power
estimate and a supported reset-to-data limit for the intended use case
before making a startup or implementation claim.

### Rejected 19th-order candidate

The evaluated chain used a fifth-order CIC with R = 64 and M = 1
(4.096 MHz to 64 kS/s), a five-tap droop equalizer and a 19th-order elliptic low-pass sampled
every fourth tick (16 kS/s). The extra CIC order provides the required
image rejection at 56 kHz. The recursive sections sharpen the transition
immediately above 8 kHz with 19 feedback state words. Both earlier
filters exceeded the row 3.5 budget on exact DC orbits. The 512-tap FIR
failed 21 cases in its graded sweep. The 15th-order recursive filter
passed that set but failed at +51/511 V_REF with nominal coefficients
and at ±2/1023 V_REF with loop ratio 3/10. The revised filter's worst
upper bound across 850 original and 28,724 additional exact DC cases
is 3.221e−10 V² against 6.340e−10 V² allocated. Its digital settling
and implementation costs are given below.

**Original-phase tone qualification.** The largest long-time upper bound over
the 100 single-tone and two multitone inputs is 1.322e−10 V², against
6.340e−10 V² allocated. It occurs at 0.8 reference amplitude, input/DAC
gain 41/40 and loop ratio 121/240. The check starts from reset, retains
the original phases and combines coherent aliases at the registered strobe.
It bounds unresolved spectral content and fixed-point roundoff.
[Derivation](../../sim/behavioral/records/20261220-225425-1627feb.md) ·
[Revised bounds](../../sim/behavioral/records/20261220-232716-b2ee1be.md)

**Transfer function and fixed arithmetic.** Map comparator decisions to ±1
before the first integrator. All five integrators use the pre-edge state of
the preceding stage. At edges 63, 127, … the comb reads the old fifth
integrator. Relative to five causal length-64 boxcars this adds five input
clocks of delay. At DC the CIC gain is 64⁵ = 2³⁰. Signed 32-bit modular
integrators and comb differences recover the full bipolar sum, including
+2³⁰. At 64 kS/s apply taps (10, −93, 422, −93, 10)/256 and round the Q38
result to 34 fractional bits. Its zero-phase gain is
1 + (53/64)sin²(πf/64000) + (5/8)sin⁴(πf/64000).

Let q denote a one-sample delay at 64 kS/s. The equalized sample x feeds
a unity direct path and ten parallel sections, each with transfer
(1−q)(b₀+b₁q)/(1+a₁q+a₂q²). One section is first order. The signed
22-bit coefficients with 20 fractional bits in
[`recursive_decimator.py`](../../sim/behavioral/recursive_decimator.py)
are the evaluated integers. To reproduce them, obtain (z,p,k) from
`scipy.signal.ellip(19, .05, 78, 8000, fs=64000, output="zpk")`.
For pole pᵢ, form Rᵢ = k·∏(1−zⱼ/pᵢ)/∏ⱼ≠ᵢ(1−pⱼ/pᵢ) and
cᵢ = −Rᵢpᵢ/(1−pᵢ). Each upper-half-plane pole contributes
(2Re cᵢ, −2Re(cᵢ·conj pᵢ), −2Re pᵢ, |pᵢ|²). The real pole contributes
(cᵢ, 0, −pᵢ, 0). Round each value times 2²⁰ to the nearest integer.
Differencing x makes the linear DC gain exactly one after quantization.

Round each full section sum once, half up, to a signed 42-bit state with
34 fractional bits. Sum x and the section outputs in 45 bits.
Round half up by shifting 19 bits and saturate to signed PCM16. For a
complex pole of radius ρ and angle θ, the inverse-denominator impulse is
bounded by ρⁿ/|sin θ|. For the real pole the envelope is ρⁿ. Summing these
geometric series bounds section roundoff, propagation of equalizer
roundoff and worst state magnitude (71.72 full scales). The worst
arithmetic error is 1.437e−7 full scale. For a complex pole p, the full
section's impulse response at n ≥ 2 is
`Im[p^(n−1)·(p−1)·(b₀p+b₁)]/Im[p]`. Bound the numerator by
its modulus and sum the resulting geometric series from the available
history length. The first-order section uses
`b₀(p−1)·p^(n−1)`. This bounds omitted history using the actual
quantized numerator as well as the poles.

**Schedule and startup.** Each tick needs 38 products (2 + 9×4).
A shared signed 42×22 multiplier and a 66-bit accumulator use 38 of
64 clocks at one product per clock. Store the signed feedback terms
−a₁ and −a₂ in the coefficient ROM so all terms enter the same
accumulation. Update the section history with its rounded final sum.
The equalizer and output sum have separate adders. Register every fourth
result 64 clocks after its CIC capture. Word j+1 appears at edge
319 + 256j, with the first active edge numbered zero. Synchronous reset
clears the state and restarts this phase.

Let S be the first input edge #3 guarantees is settled at the worst corner. Hold
the *filter state* at zero for B = ceil(S/256) frames after reset, while
the strobe counter runs and emits zeros for the blanked frames. This keeps
pre-settling decisions out of the recursive history. Then discard 10003
words, allowing ten incomplete CIC/equalizer ticks plus 40000 recursive
ticks rounded up to a frame. Twice the omitted-history envelope is
2.322e−7 full scale. Including arithmetic error stays below 1/64 PCM LSB.
The first eligible word is B + 10004 at edge 256B + 2561087, elapsed
625.265625 ms + B × 62.5 µs. #2 verifies the implementation phase and
#3 supplies S before the host count can be published.

**Power and area planning.** The 9-track GF180D library at the REUSE.md PDK
pin gives a nominal 3.3 V planning check for #2. The product and accumulator
alone map to 6144 cells, 0.14521 mm². The combinational expression
is `acc + extended_product`, with the signed 42×22 product
sign-extended to 66 bits. Synthesize
with Yosys 0.67 `synth -top mac -noabc`, then `abc -liberty` and
`stat -liberty` using `gf180mcu_fd_sc_mcu9t5v0__tt_025C_3v30.lib`.

The ten 32-bit CIC registers, four 32-bit equalizer delays and nineteen
42-bit feedback words total 1246 state bits. Allow about 1450 flip-flops
including arithmetic temporaries, output and control (0.115 mm² at
79.0272 µm² per DFF). The 38 nonzero coefficient words are 836 constant
bits. A provisional allowance of 0.085 mm² for CIC/equalizer/output adders,
operand selection, enables and decoding gives 0.345 mm² digital cell area.
At 65–75% placement utilization this implies 0.46–0.53 mm² digital, before
the modulator's 0.027 mm² capacitor plates, switches, OTAs and routing.
This schedule exceeds the 0.40 mm² integrated area target in the planning estimate.

The mapped MAC's cell input capacitances total 95.38 pF. At 0.10–0.25
rising transitions per input pin per master clock, C·V²·f gives
0.425–1.064 mW. Clocking 1450 DFF clock pins at 4.9 fF adds 0.317 mW.
Allowing another 4–8 pF of effective switched capacitance for wiring,
other logic and internal transitions gives a first planning range of
0.92–1.74 mW digital against 1.0 mW allocated. Activity, glitches, clock
gating, leakage and parasitics require implementation evidence. The upper
end exceeds the digital allocation. A replacement needs its own arithmetic
and resource estimate. #4 must report placed activity power and macro
dimensions, and integration must add #3's analog power and layout
before claiming either converter target.

### Earlier CIC4 and FIR evaluation

**D1. Rejected FIR candidate:
retarget the upstream CIC-plus-FIR chain to a total ratio of 256 with
CIC order 4, `R = 32`, `M = 1`, then a linear-phase FIR decimating by 8.** Rates: `4.096 MHz → 128 kS/s` after the CIC, `→ 16 kS/s`
after the FIR. "`sinc³`" in the README and `CLAUDE.md` is shorthand for
this chain; neither file is edited by this PR. The FIR equalizes the CIC
passband droop (−0.223 dB at 8 kHz) and supplies the stopband; its
coefficients are regenerated for the new rate. Use symmetry to evaluate
up to 512 taps with 256 products per frame and one multiplier. This
sharper transition addresses the 8192 Hz DC idle line (see §3), but
the wider DC family and the feasibility bound below show that this
proposed architecture cannot satisfy row 3.5 with the retained
response and coefficient constraints. Its timing (D7) remains part of the
regression control.

**D2. Passband (row 3.3): `0–8 kHz`, ripple `≤ 0.1 dB` peak-to-peak, unity
DC gain.** The upstream row 8 value limits the passband amplitude variation to
a factor of 1.0116. Grade the endpoint with the filter response;
samples of a Nyquist-frequency sine depend on its phase.

**D3. External tones and the first alias band (row 3.4).** A tone at
15 kHz folds to 1 kHz. The −78 dBFS limit is for the complete alias of
one blocker at the **16-bit PCM output** (0 dBFS is a sine with
32768 counts peak before saturation). At the ADC pins, 0 dBFS is
`V_REF` differential peak. Let `L_pin` be the blocker level there in dBFS,
`G(f)` the analog-to-bitstream fundamental gain in dB (normalized bipolar
bitstream peak relative to pin amplitude in units of `V_REF`), and
`A(f)` the digital chain's attenuation in dB relative to unity DC gain.
The **isolated-fundamental** contribution to the folded output level, before
rounding and saturation, is

```
L_line = L_pin + G(f) − A(f)
```

`L_line` is an isolated-line planning quantity. The one-bit stream has
other components that fold into the same output bin and can reinforce or
cancel the blocker's fundamental. Row 3.4 grades the **complete PCM alias**
at the folded frequency, both before rounding and saturation and in the
final 16-bit words. The pin mask admits one blocker with zero wanted input,
a differential DC level, or one wanted sine in the recoverable band
(`0 < f_w < 8 kHz`). Sweep the wanted level and relative phase within
row 2.7's ±1.60 V limit for both the wanted input and the combined drive.

With zero wanted input, grade the absolute level of the blocker-only bin.
With a nonzero wanted input, grade the **blocker-induced error**. Run a
second capture with the blocker off and the identical wanted waveform,
converter corner, initial state, reset edge, clocks and strobe phase.
Use the same retained word indices in both. For the unrounded grade,
subtract the two full MAC outputs in PCM counts word by word. For the
rounded grade, round and saturate each output independently, then subtract
the signed words in wider arithmetic. Project each difference series onto
the alias bin before taking its magnitude. An equivalent unrounded grade
can sum all folding components with phase preserved in each capture and
subtract the complex bin values. Both grades must be
at or below −78 dBFS. Bound measurement uncertainty before reporting a
qualifying level.

For the 15 kHz blocker, include a wanted 1 kHz sine and a blocker-off
control. At nominal ratios, 0.5 reference peak wanted, −44.81 dBFS blocker,
both sines starting at a rising zero crossing, and the last 512 words of
262,144 clocks, the wanted-only bin measures −6.0153 dBFS. The paired
blocker-induced levels are −86.6871 dBFS before rounding and −86.5728 dBFS
in final PCM. Two deterministic blocker-off runs give zero difference.

Counterexample with the original 255-tap coefficients (ideal loop from reset,
second half of 262,144 clocks, 8,093.75 Hz, −77.6406640625 dBFS, phase 13/3
rad; alias at 7,906.25 Hz): `L_line` is −78.05520 dBFS (−78.03612 dBFS at the
minimum mask attenuation), but the complete alias is **−77.89786 dBFS before
rounding** and −77.77446 dBFS rounded. A periodic replay of the retained
decisions gives −77.94116 dBFS before rounding. The regression
`CompleteBlockerAlias.test_isolated_line_passes_while_complete_alias_exceeds_limit`
(`sim/behavioral/test_proposal_check.py`, helpers in
`sim/behavioral/alias_grade.py`) pins this case.

Two further runs at the same frequency and length show how cancellation
and rounding affect the verdict. At −77.6200 dBFS and phase 2 rad, the
isolated line is −77.99779 dBFS and the complete alias passes both before
rounding (−78.01816 dBFS) and after (−78.02900 dBFS). At −77.6707 dBFS and
phase 4 rad, the isolated line passes (−78.04108 dBFS) and so does the rounded
alias (−78.00483 dBFS). The unrounded alias fails at −77.93423 dBFS.

Blockers that fold to output DC (16 kHz and its multiples) or output Nyquist
(8 kHz + k·16 kHz, e.g. 24 kHz) have a phase-dependent signed output
component. Grade the mean of the PCM series at DC and the alternating mean
`mean(w[i]·(−1)^i)` at Nyquist, sweep the input phase, and take the worst
absolute value as a peak, using the row's convention (0 dBFS = 32768 counts
peak). Interior bins use the peak estimate `2·|Σ w[i]·e^(−jωi)|/N`.
After each reset, discard the first `ceil(N_taps/8) + 1` strobes per D7
(65 for the 512-tap candidate) and allow any additional analog settling.
Retain the same nonempty, consecutive `N` output words in each capture,
with an integer number of alias cycles (`N·f_alias/f_out`). The behavioral
grader uses the later of the D7 boundary and its usual half-run boundary.
DC permits any positive length, and Nyquist needs an even length. The
grader rejects captures with no usable words or fractional retained cycles.
Check that the verdict holds with longer coherent captures. Leave
qualification pending where suitable
captures or bounds on the complete alias are missing.

Use the following minimum digital attenuation. For `8 < f < 24` kHz,
`A_min(f) = −0.1 + 80.1·(f−8)/16` dB with `f` in kHz. From 24 kHz to
the modulator Nyquist (2.048 MHz), require at least 80 dB. The allowance
of 0.1 dB gain at the lower edge accommodates row 3.3's ripple.

Use `min(0, A_min(f) − 78 − G_max(f))` dBFS as an isolated-line planning
allocation, with `G_max(f)` an upper bound on `G(f)` for the conditions
assumed in the calculation. The qualified limit `L_pin,max(f)` is the
highest pin level for which the worst complete alias meets −78 dBFS both
before and after rounding throughout the admitted drive range up to that
level, over input phases, the wanted inputs defined above, ratio mismatch and PVT.
For a source at `L_src` dBFS, the required external attenuation is
`max(0, L_src − L_pin,max(f))` dB once that limit is qualified. The total
input including the wanted signal must also stay within row 2.7.

DR-0001 §2 gives the DC gain range `b1/a1 = 0.8182…1.2222` in the
ratio sweep. Its maximum corresponds to `20·log10(1.1/0.9) = +1.7430 dB`.
The table uses +1.75 dB as an illustrative gain, rounded up from DC.
The [single-blocker sweep](../../sim/behavioral/records/20261220-162643-7df4599.md)
rules it out as a broadband upper bound even in the ideal model. At
150 kHz and ±1.60 V, the `(1.1, 1.1, 1.1, 0.9)` ratio multipliers give
`b1/a1 = 1` at DC and **+3.53066 dB** fundamental gain at the blocker.
Reducing the drive by 1 dB gives +0.53621 dB at the same corner.
Both PCM records pass the alias limit at this frequency. Each frequency
and drive needs its own evidence before the pin limit can be published.

| Blocker | Folded frequency | Minimum digital attenuation | Isolated-line planning attenuation for a 0 dBFS source at +1.75 dB gain (rounded up to 0.01 dB) |
|---|---|---|---|
| Just above 8 kHz | Just below 8 kHz | approaches −0.1 dB | approaches 79.85 dB |
| 8062.5 Hz | 7937.5 Hz | 0.212891 dB | ≥ 79.54 dB |
| 8093.75 Hz | 7906.25 Hz | 0.369336 dB | ≥ 79.39 dB |
| 8192 Hz | 7808 Hz | 0.861200 dB | ≥ 78.89 dB |
| 15 kHz | 1 kHz | 34.94375 dB | ≥ 44.81 dB |
| 20 kHz | 4 kHz | 59.975 dB | ≥ 19.78 dB |
| 24 kHz | 8 kHz | 80 dB | 0 dB |

At 15 kHz the planning allocation is −44.80625 dBFS at the pin:
`−44.80625 + 1.75 − 34.94375 = −78` dBFS. The wide-transition
planning filter gives 35.79 dB at 15 kHz, which would require
43.97 dB externally under the same gain assumption (rounded up from
the unrounded response). The mask-derived 44.81 dB is a planning
value for this blocker. A unity-gain estimate would understate the required
attenuation at a positive-gain corner.

Issue #3 characterizes the blocker fundamental gain and supplies
blocker-only streams and aligned blocker-on/off pairs for the admitted
wanted inputs, or conservative bounds on the corresponding grades. Cover
the applicable frequencies, drives, phases, ratio mismatch and PVT.
Issue #2 verifies `A(f)` against the digital mask
on the actual quantized chain and uses that chain with #3's evidence
to establish `L_pin,max(f)` from both complete output levels. Include
the 15 kHz blocker at the qualified maximum pin level and grade its
1 kHz alias alone and with the coincident wanted tone, after D7 discard.
Apply the same procedure throughout
the first alias band and the stopband, including aliases at DC and
Nyquist. Pin levels beyond the coverage of the complete-alias evidence
remain pending.

The original [supplemental behavioral check](../../sim/behavioral/records/20261220-162357-7df4599.md)
uses a coherent 15 kHz tone at −44.81 dBFS from reset for 2¹⁸ clocks
at nominal and all 24 wide-stress ratio sets. The largest settled
analog-input-to-ideal-bitstream gain is +1.7431 dB. With the integer FIR
candidate of §3 and rounded 16-bit PCM, its largest simulated
alias fundamental is **−84.47 dBFS**. This passes the sampled blocker case
with 6.47 dB of margin. Near the passband edge a planning level can
miss the PCM limit. At 8062.5 Hz, the planning level is −79.537109 dBFS.
The wide-stress corner gives **−77.98325 dBFS** in 512 retained words and
**−77.98819 dBFS** in 2048 retained words. An extra 1 dB of input
attenuation gives −78.95024 and −78.99667 dBFS in those runs.
This is a sampled recovery at that frequency and corner.

The same [blocker record](../../sim/behavioral/records/20261220-162643-7df4599.md)
also samples the complete alias at the planning pin level and 1 dB
below it at 8062.5 Hz, 8093.75 Hz and 15 kHz. It uses nominal
`(g,r)` and all four combinations of the matching-envelope endpoints
`g = 0.95, 1.05` and `r = 0.27613636, 0.50416667`. Each setting
uses blocker phases 0 and π/2 rad and, at 8093.75 Hz, 13/3 rad (the
phase of the counterexample). Each is tested with wanted input off,
+0.5 reference DC or a 0.5-reference sine at the alias frequency.
Each pair shares the wanted waveform, ideal-loop ratios and
reset-to-strobe timing. Grade the final 512 words of 262,144 clocks
before and after rounding. All 210 sampled grades pass both PCM
limits, including 45 observations at each of the two 8093.75 Hz levels.

| Blocker | Planning pin level (dBFS) | Worst sampled level before rounding (dBFS) | Worst sampled level after rounding (dBFS) |
|---|---:|---:|---:|
| 8062.5 Hz | −79.537109 | −79.18295 | −79.00357 |
| 8093.75 Hz | −79.380664 | −79.18556 | −79.19086 |
| 15 kHz | −44.806250 | −86.25488 | −85.42527 |

These maxima cover 30 observations at each planning level, except
8093.75 Hz with 45. The earlier 8093.75 Hz −77.6406640625 dBFS
failure remains a counterexample to grading the isolated line alone.
The new planning-level samples give at least 1.00 dB of observed
complete-alias margin at the three frequencies. A continuous
frequency, drive and phase envelope requires further coverage or
conservative bounds.
The earlier wide-stress failures, including at the 8062.5 Hz
and 8125 Hz planning levels, remain part of the evidence. #3 and #2
still have to establish the frequency-dependent pin limits using the
complete alias in the implementation, including bounds on measurement
uncertainty, coverage between sampled conditions, and circuit PVT.
Publish the maximum verified pin level and its applicable conditions
only after both grades are qualified. Pending that result, the external
attenuation figures are planning examples, and a supported blocker
envelope remains a prerequisite to a pin-performance claim.

**Complete-alias controls at 8192 Hz.** With wanted DC
`(12/125)/1.05` in reference units and `g = 1.05, r = 3/8`, the original
255-tap filter fails the unrounded grade at −78.8888 dBFS in 500 and
2000 words. At phase π/6 the 2000-word grades are −77.83129 dBFS before
rounding and −78.11627 dBFS after rounding. The revised FIR passes
both grades at −82.69363 and −82.32253 dBFS on the same capture.

For this blocker and effective wanted DC of `(12/125)·V_REF`, the
[revised record](../../sim/behavioral/records/20261220-172105-4a13e82.md) covers five
pin drive levels from −90.8888 to −78.8888 dBFS, 24 equally spaced
phases and six ideal-loop ratio settings in both record lengths. All
1,440 sampled records pass before and after rounding. The
[repeat of the wider blocker sweep](../../sim/behavioral/records/20261220-172104-4a13e82.md)
rechecks the other frequencies, wanted inputs and drives on the same
revised filter. Issues #2 and #3 must establish coverage between samples,
across the full wanted-input range and under circuit PVT before
publishing a pin limit or required external attenuation.

**Integration limitation for ratification.** The 8 kHz passband ends at
the 16 kS/s Nyquist frequency. A finite filter passing the band edge
cannot reject an arbitrary full-scale blocker immediately above it.
An application using the full passband must supply the specified input
spectrum. An application that relies on an external low-pass filter
for blocker protection needs a guard band between its wanted signals
and blockers. As a planning example, suppose the external filter passes
the wanted band through 8 kHz and provides at least 40 dB attenuation at
and above the first full-scale blocker. Its pin level is then at most −40 dBFS.
If gain is bounded by +1.75 dB at that blocker, the isolated-line
allocation calls for at least 39.75 dB of digital attenuation. Inverting
the digital mask gives
`f ≥ 8 + 16·(39.75 + 0.1)/80.1` kHz. Rounding up to 15.97 kHz leaves
a 7.97 kHz planning guard band. A 15 kHz blocker gives a 7 kHz guard
band and an external attenuation allocation of 44.81 dB. Both examples
assume the combined input stays in row 2.7's linear range. The verified
guard band for an application depends on its source spectrum, external
filter and the complete-alias pin mask from #2 and #3. Row 3.5 budgets
broadband modulator noise and coherent out-of-band idle lines.

**D4. Folded noise (row 3.5): total out-of-band content folded into
`0–8 kHz` `≤ 2 %` of the dynamic-range budget, `≤ 6.34e-10 V²`,
graded with the phase-preserving method in §3.** Under the uncorrelated
noise assumption, the planning envelope for the candidate chain (D1, D3,
transition to 24 kHz) gives **7.205e-11 V²**, or 0.23 % of the budget
and 0.39·`P_q`.

**D5. The transition band is where the decimator's cost is paid, and it is
bounded.** With the transition allowed to run 8 → 24 kHz, the folded noise
is 7.205e-11 V², of which 7.204e-11 comes from the transition band and
1.143e-14 from the stopband. The total lies 4.1 dB below the ideal
`-2 dBFS` in-band quantization noise. Adding it to that noise lowers
the estimated ideal SQNR from 98.37 to 97.0 dB. A transition ending at
8.5 kHz gives 1.430e-12 V² folded power and a 0.03 dB SQNR penalty.
Both analytic envelopes fit the allocation under the uncorrelated-noise
assumption. Section 3 grades the integer candidates and establishes a
coherent DC-fold feasibility conflict. Issue #2 grades the implemented
replacement response under row 3.5 after ratification.

**D6. 1-bit encoding and full scale (rows 2.11, 3.6).** `din = 1` ⇔
`y = +1` ⇔ the modulator comparator decides the second integrator's
differential output is `≥ 0`; `din = 0` ⇔ `y = -1`. With `y = +1` the DAC
feeds back `-V_REF` (`V_REFN` on the p side, `V_REFP` on the n side) in the
following integrate phase. This is negative feedback with the signs of D1 in
DR-0001: `y = +1` steps both integrator outputs downward. Output code `= round(value × 32768)` in 16-bit
two's complement, saturating: `+1.0 → +32767`, `-1.0 → -32768`. The
behavioral check emits the bipolar decisions used by #2's RTL and model.
The earlier FIR candidate's unipolar CIC has DC gain `32⁴ = 2²⁰`. After subtracting midscale, a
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
These pattern codes depend on this CIC's nulls, which no spec row requires of
a replacement. Row 3.8 therefore grades ±0.125 → ±4096 at the output encoder.

**D7. Clock, strobe, reset, start-up (rows 3.2, 3.7).** The decimator clock
is the modulator clock `f_s`. `dout_valid` is a one-clock strobe once per
output word, every 256 clocks. Reset is synchronous and active high and
clears every register: the CIC then holds an all-zeros input history (a
`-1.0` stream), the FIR memory 0.0, `dout = 0`, `dout_valid = 0`, the frame
counter restarted. Number the first rising edge with reset low as edge 0.
The schedule below documents the earlier FIR candidate.
Within each 256-clock frame, use the pre-edge counter `fc = 0…255`.
On every edge the four CIC integrators update simultaneously from their
old states: `i1' = i1 + din`, `i2' = i2 + i1`, `i3' = i3 + i2`,
`i4' = i4 + i3` (all modulo 2²¹). On edges 31, 63, … the comb cascade
uses the old `i4` and old comb delays, then shifts the centered CIC sample
into the history. This preserves the sample phase of the pinned RTL:
relative to four causal 32-clock moving averages the three interstage
registers plus the pre-edge comb read add exactly four input clocks of
delay. A zero-based impulse response of the registered chain is the
moving-average impulse response shifted right by four clocks.

The revised 512-tap FIR stores 256 coefficients. At `fc = k` for
`0 ≤ k < 256`, pre-add the samples for taps `k` and `511 − k` and
multiply once by their shared coefficient. Start the accumulation from
zero at `fc = 0`. On edge `fc = 255` register the rounded, saturated sum
including that edge’s product, and assert `dout_valid` for one clock.
For 257–511 symmetric taps, use `ceil(N_taps/2)` MAC clocks and
multiply an unpaired center sample alone. For at most 256 taps, use
the original single-tap schedule. Label the number of MAC clocks
`N_mac`. Frame `j` uses the history at the start of edge `256j` (the
latest CIC sample came from edge `256j − 1`) and emits on edge
`256j + N_mac − 1`. The first frame starts with zero-valued FIR history.

At MAC clock `k`, access pre-edge history at
`k + floor(k/32)` and `(N_taps − 1 − k) + floor(k/32)`. Both indices
account for the CIC shifts since the frame started, so every operand
uses that frame’s history. Allocate `N_taps + floor((N_mac−1)/32)`
entries. At 512 taps, the ROM has an 8-bit address and history has
519 entries with 10-bit addresses. At MAC 255 the two indices are
262 and 263. Widen the signed sample pre-add to cover ±2²⁰; sum the
full products and keep D6’s accumulator and rounding bounds.

Discard the first `ceil(N_taps/8) + 1` strobed words after each reset.
This covers eight CIC samples per frame and the CIC settling transient.
At 512 taps, grade word 66 onward. Its strobe is on edge
`255 + 65·256 = 16895`, the 16896th active edge (4.125 ms in clock
periods). Check strobe phase and spacing through reset and discard.

For integrated start-up, let `S` be the first post-reset input-clock
edge from which #3 establishes the settled modulator decision stream
under the applicable circuit conditions. A frame numbered `j` from zero
uses its newest CIC sample at edge `256j − 1`. The earliest input
edge contributing to the last FIR tap is
`256j − 1 − 32·(N_taps − 1) − 4 − 4·31`. The four-clock pipeline
delay and 125-clock moving-average support are both included.
The first word eligible for integrated qualification is therefore
the one-based index

```
1 + max(ceil(N_taps/8) + 1, ceil((S + 129 + 32·(N_taps − 1))/256))
```

at edge `256·(word − 1) + N_mac − 1`. The bound allows the final tap
to be nonzero. For 512 taps, input edge 159 is the earliest possible
contributor to word 66. The behavioral impulse
regression checks the unrounded MAC at this exact boundary. Report
the worst circuit settling edge, first eligible word, and its
time from reset across the qualified conditions. Confirm the first
eligible words also meet the applicable output tests. Until #3
establishes settling and #2 verifies the actual chain, integrated
first-settled-word evidence is pending.

The filter group delay is `66 + 16·(N_taps − 1)` input clocks (8242
clocks, 2.0122 ms, at 512 taps). Add `N_mac` input clocks for serial readout from the last CIC sample at
the preceding frame boundary to the output strobe.

## 1. Historical FIR port comparison

| Item | Upstream (`6185d49a`) | This port | Why |
|---|---|---|---|
| Structure | CIC order 4, `R = 16` → 320 kS/s; FIR 41 taps ÷ 4 → 80 kS/s | CIC order 4, `R = 32` → 128 kS/s; FIR ÷ 8 → 16 kS/s | total ratio 64 → 256 (`CIC_LOG2R` 4 → 5, `FIR_LOG2D` 2 → 3) |
| Serial MAC | one tap per clock, `N_TAPS ≤ FRAME = 64` | 512 symmetric taps in 256 clocks using one pre-add and one product per clock | the 256th pair and output share edge 255 (D7) |
| CIC sample phase | simultaneous registered integrator updates, comb reads old fourth integrator | same pre-edge register order, comb edges 31, 63, …; four-clock delay beyond the CIC moving averages | preserve the pinned phase for coherent alias grading (D7) |
| CIC register width | `N·log2R + 1 = 17` bits | 21 bits; CIC DC gain `2^20`, offset-removed FIR sample `±2^19` in 21-bit signed | `CIC_W = CIC_N·CIC_LOG2R + 1` carries over as a formula |
| Coefficient ROM | 41 entries, 6-bit address `k`, 17-bit signed, scale `2⁻¹⁸`, sum exactly `2¹⁸` | 256 distinct coefficients for 512 taps, 8-bit address; width, scale and exact-sum rule carried over | the address width is hard-coded as `6'd` upstream and must be widened |
| Accumulator | `ACC_W = 35`, checked as `32768·Σ abs(h[k])` no-overflow | sized for `2¹⁹·Σ abs(h[k])`, with an extra bit for the rounding addition | larger CIC output |
| FIR design | minimax LP (scipy/HiGHS), stopband 60–160 kHz at 320 kS/s, whole-chain passband held within ±0.02 dB, CIC droop compensated | same method; passband 0–8 kHz, transition 8–24 kHz, stopband 24–64 kHz at 128 kS/s, `A = 80 dB` | same transition-width ratio (0.125 of the FIR input rate) as the upstream design |
| Response check | `response.py`: passband ripple and alias-band / gap attenuation from the quantized integers in `decimator_coef.v` | same tool, rows 3.3–3.5 of this spec (no gap band: the alias bands are contiguous) | `DR-006`'s two-band reading has no counterpart here |
| Bit-exact model | `model.py` `Decimator`, `VALID_EDGE = N_TAPS` | update constants, history index, final-sum rounding and `VALID_EDGE = N_mac − 1` | match the final MAC strobe in D7 |
| Encoding, rounding, saturation, reset | `din = 1` ⇔ `+1`; add `2¹⁷`, shift 18 (round half up); saturate, never wrap; synchronous reset | add `2²¹`, shift 22 on the full MAC, then saturate (D6) | four additional bits of CIC gain at `R = 32` |

## 2. Alternatives considered

*Historical.* This section records the alternatives screened against the
upstream FIR port at order 4. The CIC order 5 chain was the evaluated split that passed the
image-rejection check; the Decision above withdraws it, so it is not an
adopted chain. Where (c) and (c′) below reject order 4 or order 3, that refers to
those candidates. The evaluated ÷64 / ÷4 split
rejected in (c) at order 4 passed the image-rejection check at order 5 because the extra order
provides the image rejection at 56 kHz and 57 kHz that (c) shows order 4
cannot.

- **(b) A true `sinc³` at ratio 256.** Rejected on the passband: its response
  at 8 kHz is `(2/π)³ = 0.258`, a droop of 11.8 dB that row 3.3 forbids,
  and its first sidelobe is −40 dB, so a compensating FIR is needed anyway,
  which is the CIC-plus-FIR chain. Its folded noise is not the problem:
  the record computes 1.1e-11 V² (0.03 % of the budget) for it, because its
  droop also attenuates the noise just above 8 kHz.
- **(c) CIC order 4, `R = 64`, FIR ÷ 4.** Rejected by row 3.4.
  The CIC output rate is 64 kS/s. A tone at `64 kHz − f` folds to
  the same real FIR frequency as a wanted tone at `f`. Their FIR
  magnitudes are identical, regardless of tap count, so the chain's
  gain difference is fixed by the normalized CIC magnitude
  `|sin(πRf/f_s)/(R·sin(πf/f_s))|⁴`. Let `G_CIC` denote its gain
  in dB. Unity DC gain and 0.1 dB peak-to-peak ripple (row 3.3)
  require the combined wanted gain to be at least −0.1 dB. The
  maximum image attenuation is therefore
  `0.1 + G_CIC(f) − G_CIC(64 kHz − f)` dB.

  | Wanted / image (kHz) | Wanted CIC gain (dB) | Image CIC gain (dB) | Maximum chain image attenuation (dB) |
  |---|---:|---:|---:|
  | 7 / 57 | −0.68623 | −73.53748 | 72.95124 |
  | 8 / 56 | −0.89740 | −68.49478 | 67.69738 |

  Both images exceed the 24 kHz stopband edge and require at least
  80 dB attenuation. Even ideal FIR compensation cannot meet both
  rows at this split. The 5.86e-11 V² folded-noise planning estimate
  (0.18 % of the budget) in §3 does not establish joint feasibility.
  For any alternative first-stage rate or order, check the fixed CIC
  attenuation difference for every image folding into the wanted band
  before using folded-noise estimates to select the architecture.
- **(c′) CIC order 3.** The README's "`sinc³`" read literally. The FIR's
  response repeats every 128 kS/s, so within 8 kHz of each multiple of
  128 kHz it is back in its passband and the CIC stands alone there: order 4
  gives −87 dB at 8 kHz either side of a multiple, order 3 gives −65 dB,
  under row 3.4. Order 4 was the upstream's verified choice and was kept for
  the FIR candidate. The recursive candidates evaluated order 5.
- **Start-up cost of the recursive chain.** The FIR discarded 65 words.
  The 15th-order recursive filter's first eligible word was 1604 with zero
  analog blanking. The market review rates that 100.265625 ms delay
  uncompetitive. The sharper 19th-order filter has a largest pole radius
  of 0.999557 and needs 625.265625 ms before analog blanking. The
  candidate's schedule is recorded above. An acquisition-time claim
  requires the measured worst analog settling edge and the implemented
  decimator schedule.
- **(a) with a wider transition or a lower stopband.** Not needed for row
  3.5 (even 40 dB folds only 0.75 % of the budget) and rejected for the
  interferer argument of D3.
- **A longer CIC (`R = 128`) with a half-band FIR.** Rejected: droop
  −3.64 dB at 8 kHz to equalize and no benefit in folded noise.

## 3. Folded-noise arithmetic

### Row 3.5 grading

**Band-edge attribution and evidence.** At `L = 262144` clocks, bin 512
is exactly 8 kHz and is in band. For a record comprising whole periods of
its content, use the unwindowed DFT and keep bins strictly above 8 kHz.
A coherent line at bin 513 counts in full and a line at 8 kHz counts zero.
A periodic Hann redistributes both amplitude and phase: the edge leakage
can map conjugate coefficients onto output Nyquist and partially cancel.
For a 38 µV peak cosine at 8,015.625 Hz with phase +2 radians, the retired
Hann guard gave 5.855165e-10 V², below the 6.339573e-10 V² limit; the exact
periodic result is 7.032181e-10 V² and fails. The regression tests include
this phase, both sides of the edge and the edge itself.

A PASS for one input requires an exact periodic grade or a demonstrated
conservative upper bound on the actual folded power at or below the limit.
Document the record's periodicity, or the bound's coverage of leakage,
unresolved content, phase and alias cross terms. The DC envelope requires
a bound covering all admitted levels, gains and loop ratios. An estimate
above the limit without exact or lower-bound evidence leaves the case
pending. A windowed estimate alone leaves the case pending.
For finite captured streams, an explicitly defined periodic replay can
be graded exactly by circular filtering. The free-running stream remains
pending until periodicity or a sufficient bound is established for it.

One sufficient conservative route uses jointly valid upper bounds
`U_T` and `U_S` on the mean-square transition-only and stopband-only
outputs of the actual quantized chain, in the same voltage reference,
over the qualifying interval. By the Cauchy–Schwarz inequality the
signed cross term is bounded above by `2·sqrt(U_T·U_S)`, so

```
P_fold ≤ (sqrt(U_T) + sqrt(U_S))².
```

Use this bound when only the separate powers can be bounded and coherence
is unknown. Include any unresolved content and statistical uncertainty
in the individual bounds. Apply it in both pin- and PCM-referred units,
using the larger result. For a pass, the resulting upper bound must be
at most 6.339573e-10 V² at every required condition. For a fail, establish
an actual folded power or a sufficient lower bound above the limit.
The historical replay powers below apply to their replay periods.
The near-edge qualification record gives the 19th-order chain's
free-running bounds for the stated tone inputs.

Use clock-aligned records with a whole number of decimation frames and
phase-preserving complex FFT coefficients. Keep both signs of the bins
strictly above 8 kHz in absolute frequency. For a record of
`L` modulator clocks, there are `M = L/256` output words. Multiply each
retained input coefficient at signed bin `k` by the complex CIC and
quantized FIR response, including the sample phase of the CIC history used
by each FIR result. D7's serial MAC determines when that result is strobed.
Sum those products at `k mod M` before squaring magnitudes. Count input
Nyquist once and keep both members of each conjugate pair, including
when they fold to the same output DC or Nyquist bin.

Equivalently, reconstruct the isolated out-of-band waveform and pass it
through the normalized CIC and quantized FIR using the same decimation
phases. For the periodic FFT record, circularly filter by the four
causal 32-clock moving averages and delay the result by four input
clocks before retaining input indices 31, 63, … at the CIC and CIC
sample indices 7, 15, … at the FIR, both zero-based. Keep the strobes
fixed relative to the captured input. This FIR sequence uses the
history for the following frame's strobe (D7); a circular shift of one
whole PCM word leaves mean-square folded power invariant. Equivalently
the signed-bin CIC factor is
`|H_CIC(f_k)|·exp(−i·2π·k·66/L)`; multiply by the complex quantized
FIR response at `f_k` and `exp(i·2π·k·255/L)` for the end-of-frame
sample. Compare the mean-square voltage before PCM rounding to the
limit, reporting the larger of pin- and PCM-referred
power. Report the transition contribution (above 8 kHz and below 24 kHz)
and stopband contribution (24 kHz through input Nyquist) when each band
is filtered alone. Also report the signed cross term, the combined power
minus those two contributions.

For components established as uncorrelated at the alias bins, the expected
cross terms are zero. Their expected folded power can be estimated by
summing one-sided bin power (PSD × bin width) times `|H(f)|²`. State the
independence assumption and apply phase-preserving grading to any coherent
content. An expected-power estimate for non-periodic content needs a
conservative bound, including statistical uncertainty, to establish a PASS.
When coherence is unknown, a PSD alone leaves verification pending. At 16 kS/s, for example, 15 and 17 kHz both fold to 1 kHz and
can reinforce or cancel.

### Planning estimates for uncorrelated noise

For each analytic decimator model `H(f)` the table below sums the
one-sided bin power from the `-2 dBFS` run above 8 kHz (3.906 Hz
bins), weighted by `|H(f)|²`. The models are the `sinc³`
alternative in §2; CIC order 4 (`|sin(πRf/f_s)/(R·sin(πf/f_s))|⁴`) times an
FIR that is unity to 8 kHz, falls linearly in dB to `A` at `f_stop` and
holds `A` to the CIC output rate's Nyquist, repeating every CIC output rate.
This planning model omits FIR passband compensation, leaving 0.223 dB
of CIC droop at 8 kHz. Verification of the 0.1 dB ripple and the D3
mask requires the quantized, compensated response in #2.

| Chain model | Transition band (V²) | Stopband (V²) | Total folded (V²) | vs `P_q` | % of DR budget |
|---|---|---|---|---|---|
| `sinc³`, ratio 256 | — | 1.054e-11 | 1.054e-11 | −12.5 dB | 0.03 % |
| **CIC4 `R = 32`, FIR ÷ 8, 80 dB, transition to 24 kHz (rows 3.1–3.4)** | 7.204e-11 | 1.143e-14 | **7.205e-11** | −4.1 dB | **0.23 %** |
| CIC4 `R = 32`, FIR ÷ 8, 80 dB, transition to 8.5 kHz | 1.424e-12 | 5.855e-15 | 1.430e-12 | −21.1 dB | 0.00 % |
| CIC4 `R = 64`, FIR ÷ 4, 80 dB, transition to 24 kHz (fails row 3.4, §2) | 5.852e-11 | 8.039e-14 | 5.860e-11 | −5.0 dB | 0.18 % |
| CIC4 `R = 32`, FIR ÷ 8, 40 dB, transition to 24 kHz | 2.020e-10 | 3.527e-11 | 2.372e-10 | +1.1 dB | 0.75 % |
| CIC4 `R = 32`, FIR ÷ 8, 60 dB, transition to 24 kHz | 1.084e-10 | 3.665e-13 | 1.088e-10 | −2.3 dB | 0.34 % |

Row 3.5's bound is 6.34e-10 V². With the wide-transition envelope, a
uniform rise in out-of-band PSD of 10 dB gives 7.205e-10 V² and fails.
The uniform-rise margin is only `10·log10(6.34e-10/7.205e-11) = 9.44 dB`.
For a different uncorrelated spectrum, integrate the bin powers as above.

Using the same full-run spectrum and 8–24 kHz transition, evaluating
`folded_noise` at 30 and 31 dB gives totals of 6.851e-10 and 5.935e-10 V²,
respectively. Thus 31 dB is the minimum whole-dB attenuation for this
idealized response to meet row 3.5. Row 3.4 also protects the converter
from single-tone interferers, which sets the mask and external input
limit in D3.

### Original quantized feasibility candidate

The earlier envelope describes a design trade-off. The supplemental
[behavioral record](../../sim/behavioral/records/20261220-162357-7df4599.md)
and [`proposal_check.py`](../../sim/behavioral/proposal_check.py) exercise
the original symmetric 255-tap, signed 17-bit FIR at 128 kS/s, with integer
sum 262144 and scale 2⁻¹⁸. A linear programming design (SciPy 1.18.1,
HiGHS) constrained the analytic CIC times the real symmetric FIR response
on a 25 Hz grid from DC to 64 kHz. The passband design bounds were
−0.082 to +0.013 dB, with an equality for unity DC gain. In the transition
band the magnitude envelope used `A_min(f)` plus at least 0.02 dB and up to
3 dB of extra attenuation; the stopband requested 90 dB. A common
nonnegative slack was minimized, scaled by the allowable magnitude in the
stopband and transition. Symmetric pairs were rounded to the Q18 integer
scale and the center tap was adjusted to make the sum exact. The
committed tap witness and its grader require only the Python standard
library.

The quantized chain, graded on a 5 Hz grid through 2.048 MHz with
0.1 Hz refinement around sampled extrema and band boundaries, gives
**0.09616 dB** peak-to-peak ripple (−0.08214 to +0.01402 dB), a minimum
mask margin of **+0.01885 dB** near 8.0972 kHz and 41.88086 dB of
digital attenuation at 15 kHz. The supplemental grader keeps the complex
bins for both drives across all 50 sampled matching settings from DR-0001
§5. The matching sweep uses the periodic Hann for SQNR and the
unwindowed DFT for an explicit periodic replay of each complete captured
bitstream. Worst periodic-replay folded power is **9.342385e-11 V²**, with
9.353487e-11 V² from the transition alone, 8.880456e-15 V² from the
stopband alone, and a −1.199000e-13 V² cross term. These are the larger
of pin- and PCM-referred powers. The nominal 0.8-reference replay gives
3.850780e-11 V². The worst of the 100 matching replays has 8.32 dB of margin to the
6.339573e-10 V² limit.

To test the replay assumption, the same loop continues from its final
state for one more 1 kHz tone period (4096 clocks). Every matching case
differs from the start of its 262,144-clock capture. Across all 100
cases the first differing bit is at offset 0 through 833, counting the
next clock as zero. That capture length therefore cannot certify the
free-running fold from reset. A different steady-state period or a
conservative bound could still qualify the stream.

The coherent regression adds 15 and 17 kHz components to the nominal
1 kHz drive, retains 262,144 clocks after discarding 32,768, and repeats
with the 17 kHz component inverted. The periodic replay of the reinforcing
case fails at 9.012577e-10 V² and that of the cancelling case passes at
7.201662e-11 V². An independent-bin estimate gives 4.748261e-10 V² and
5.005693e-10 V², respectively, which would pass both replay cases.

The phase regression also circularly rotates the reinforcing replay
right by 97 input clocks with the decimation strobes held fixed. With
the retired undelayed CIC phase it passed at 5.562271e-10 V². With the
registered CIC it fails at **6.411152e-10 V²** against 6.339573e-10 V².
These exact circular results exercise the alias bookkeeping and
distinguish the two CIC timings. They are deliberate over-limit tests
of the grader alongside the passing matching replays. This FIR study left
the original free-running matching and two-tone cases pending.

**Free-running DC counterexample.** With nominal coefficients and a
constant +0.192 V differential input (`12/125` reference units), exact
rational updates return both states to reset after 500 clocks. The first
non-DC line is 8192 Hz. Subtract the known DC component from the settled
unrounded PCM and grade a full 125-word output period with the actual
strobe phase. The folded power is **1.071250175e−9 V²** against
**6.339572770e−10 V²** allowed. The independent complex sum of transition
and stopband lines agrees word by word, including the cross term.
The 255-tap candidate therefore fails row 3.5 under a DC input within the
linear range. Issue #2 must demonstrate a correction on the implemented
chain, repeat the blocker and frequency-response grades, and integrate
the available circuit streams from #3. [DC and blocker record](../../sim/behavioral/records/20261220-165618-369dc9b.md)

### Revised integer FIR (sampled response and tone evidence)

The [512-tap candidate](../../sim/behavioral/fir_taps.py) keeps the Q18
scale, 17-bit signed coefficients and exact integer sum 262144. It
uses a type II symmetric response with 256 independent coefficients.
The design minimizes the real zero-phase CIC × FIR response at 8192 Hz
with SciPy 1.18.1/HiGHS on a 20 Hz grid to 64 kHz, including 8192 Hz,
8062.5 Hz and 8093.75 Hz. It enforces unity DC gain, constrains the
passband to −0.076…+0.020 dB, and requests 105 dB from 24 kHz. Within the
transition, add `clip(0.8·(f−8000)/16000, 0.01, 1)` dB to the D3 mask
and apply additional lower bounds on attenuation around 15 and 17 kHz
of `46 − 0.06·abs(f−15000)` and `57 − 0.06·abs(f−17000)` dB, with
frequencies in Hz. Select rounded symmetric pairs against the mask
and correct the center pair to keep the integer sum exact.

The resulting quantized chain gives **0.09765 dB** peak-to-peak
ripple, a minimum sampled mask margin of **+0.00328 dB** at
21,434.3 Hz, and **46.06259 dB** attenuation at 15 kHz. The serial
chain gives **3.49403e−10 V²** at +0.192 V DC. The original
coefficients give 1.07125e−9 V² on the same exact input. The modified
serial MAC and the signed spectral reconstruction agree for every
word in the 125-word settled output cycle.

All 100 matching-tone periodic replays pass with the revised FIR,
as do the reinforcing, cancelling, and rotated 15/17 kHz replays.
The two free-running 15/17 kHz streams diverge from the corresponding
replays at offsets 0 and 14 clocks, and all 100 single-tone streams
diverge within 834 clocks. The verified period belongs to the +0.192 V DC case.
Free-running tone power for this historical FIR remained unqualified. See the [revised record](../../sim/behavioral/records/20261220-172105-4a13e82.md).

The serial [timing regression](../../sim/behavioral/test_proposal_check.py)
compares every strobe with four delayed moving averages and independent
frame-start convolution. A 512-tap fixture checks both operands and the
last MAC product through two synchronous resets. Word 66 arrives at edge
16895. A boundary impulse at edge 159 affects its full MAC when tap 511 is
nonzero. The original single-tap path retains the 256-tap reset fixture
with tap 255 included at word 34 on edge 8703. Issue #2 must repeat the
reset, history addressing and last-product checks on the retargeted RTL.
Issue #4 measures the placed impact of the extra history, second history
read and pre-add.

### DC-family feasibility conflict

The [DC-family record](../../sim/behavioral/records/20261220-174117-a2e8bfb.md)
supersedes the case-specific feasibility conclusion of the 512-tap run.
The earlier filters and results remain regression evidence. Under
nominal coefficients and unity input/DAC gain, the +0.192 V DC control
still passes. At +37/169 reference units, the cycle has 507 clocks,
and the folded power is **6.57964e−10 V²**. At ±90/127 reference units
(±1.41732 V), each cycle has 508 clocks, and both give
**1.14422e−9 V²**, or 1.805 times the unchanged 6.33957e−10 V²
allowance. Their first AC lines are strictly above 8 kHz. The
odd-period spectral reconstruction now weights every conjugate pair
twice and gives weight one only to the true even-period Nyquist bin.
For these cases the signed spectral result, serial PCM after the
settling discard and independent circular convolution agree.

The exact-state search covers reduced fractions at denominators
113, 116, 127 and 169 within ±0.8 reference units, the original DC
control, and the complete 129-point swing-grid levels at r = 0.30
and unity input gain. Of 409 nominal and 95 stressed cases with
a proven period shorter than 512 clocks, 19 nominal and two stressed
cases fail. The 346 ungraded cases either have no demonstrated
repeat within 1,025 clocks or have AC at or below 8 kHz, where
subtracting only DC would overstate folded power. They remain
unqualified by this method.

A numerical lower-bound study
([dc_fir_feasibility.py](../../sim/behavioral/dc_fir_feasibility.py))
tests the entire proposed symmetric FIR class at +90/127 V_REF.
Relax the signed 17-bit Q18 integers to real values in [−0.25, +0.25],
require exact unity gain, retain the 0.1 dB passband ripple, and retain
only 20 Hz sampled response-mask constraints through 64 kHz and the
first idle-line frequency. The relaxed set contains all filters
meeting the proposed continuous response. For each independent
coefficient, compute its contribution to the complete settled PCM
period in volts with the fixed registered CIC phase. Projection
onto a unit-RMS real sinusoid at the folded first idle line is a
linear function of the coefficients. By Cauchy–Schwarz its positive
minimum bounds the output RMS from below, even in the presence of
coherent aliases. The calculation checks both maximum lengths,
512 and 511, since symmetric zero padding embeds shorter even
and odd filters respectively. The added delay is a multiple of
32 input clocks and therefore a multiple of gcd(508, 256) = 4;
it rotates the complete decimated period without changing its power.

SciPy/HiGHS gives a minimum projection of about 33.65 µV in
both classes. Evaluating the dual multipliers with an explicit
finite-box stationarity correction and a further 10 nV numerical
allowance gives a lower bound of **1.1314e−9 V²** for the even
class and approximately **1.1316e−9 V²** for the odd class, above
the 6.33957e−10 V² allocation in both cases. This is a numerical
bound on the relaxed sampled problem, with substantial margin,
rather than a formal interval-arithmetic certificate. Increasing
precision of the existing 512-tap coefficients within their
17-bit range or retuning their response cannot close this conflict.

**Disposition.** Keep both FIR candidates and the two recursive
candidates as regression controls. The 19th-order candidate passed the
sampled DC, response, blocker and tone checks in the earlier record.
The review found eight further admitted DC inputs that fail the same limit.

## 4. What issue #2 inherits

After #1 selects and ratifies an architecture, #2 implements its
coefficients, widths, strobe phase and startup schedule. Verify reset, the
two rails, signed half-LSB ties, ±4096 output-encoder codes and the fixed strobe after a
second reset. Sweep the complete pin alias before and after rounding with
#3's circuit data using D3. Recheck the DC and tone evidence using the
signed-bin method of §3 and the actual output phase. Enforce the applicable
pins in REUSE.md.

## 5. Outstanding qualification

Issue #1 owns architecture selection and ideal-loop feasibility. The
circuit-qualified pin mask and integrated host discard count remain open.
After selection and ratification, #2 supplies RTL evidence, #3 supplies
transistor-level settling, matching, reference-driver power and non-ideal
bitstreams, and #4 supplies timing, placed activity power and routed dimensions.
