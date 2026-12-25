# 0003: Output rate, decimator architecture and the folding rows

- **Status**: proposed; ratified only by the operator's approval of the pull
  request that carries it (issue #1), after its EE and market reviews.
  Rows 2.2, 2.3, 3.1–3.5 and 3.7 of the target table and this record stay
  proposed. Rows 2.1, 2.11, 3.6 and 3.8 keep their partial ratification and
  are not changed here.
- **Date**: 2026-12-24
- **Decided by**: Loom Builder agent, issue #1
- **Supersedes**: the rate geometry and the open architecture selection of
  [DR-0002](0002-decimator-architecture.md). DR-0002's rejected candidates,
  counterexamples and grading methods remain evidence and are not withdrawn.
- **Evidence**: the selection record
  [`sim/behavioral/records/20261224-173614-7cb1933.md`](../../sim/behavioral/records/20261224-173614-7cb1933.md),
  produced by
  [`decimator_selection.py`](../../sim/behavioral/decimator_selection.py)
  (regressions in `test_decimator_selection.py`; it supersedes record
  `20261224-154016-905802d`, run with the strobe at frame counter 52), the exact-orbit records of
  DR-0002 and the EE and market key reviews of pull request #5 at `6502d50`.
- **Spec lines affected**: `spec/target-spec.md` rows 2.2, 2.3, 3.1–3.5, 3.7
  and the §4 table; row 2.8's output-rate mention; §5 README parity; DR-0001 §4's PCM estimator and record lengths. No RTL,
  no `reuse.lock.json` and nothing under `scripts/` is added.

## Context

DR-0002 evaluated four decimators for a 16 kS/s output with an 8 kHz
passband and rejected all four on row 3.5. The cause is the rate
geometry, not the filters. With `f_out = 2·f_B` the output Nyquist
frequency is the passband edge, so every frequency above 8 kHz is an alias
frequency and the decimator has no transition band. The ideal loop emits
coherent idle lines arbitrarily close to 8 kHz from above: +3/1535 `V_REF`
at loop ratio 3/10 puts a 61.3 µV RMS line at 8005.2 Hz, and
+511/261631 `V_REF` puts 56.2 µV RMS at 8000.0306 Hz. Row 3.3 allows 0.1 dB
of ripple at 8000 Hz while row 3.5 needs 6.88 dB of attenuation at
8000.03 Hz. No finite filter of practical length separates those two
frequencies: DR-0002's exact-arithmetic bound requires over 1.02 s of input
history. The 512-tap FIR failed 21 of 504 exact DC orbits and the 19th-order
recursive chain failed eight more, with folded power up to 4.85 times the
allocation.

Three reviews asked for this decision. The EE key at `6502d50` (F2) finds
rows 3.3–3.5 "jointly infeasible on every filter evaluated" and asks that
`f_out` be weighed in #1's selection, noting that the sibling
`sky130-sigma-delta-adc` ratified `f_out = 4·BW` precisely because `2·BW`
"leaves no transition band between the signal edge and the first alias".
The market key at `2fd4525` (F1) finds no public part at `f_S = 16 kHz`
claiming a passband to `0.5·f_S`; TI's TAC5312-Q1 specifies `0–0.454·f_S`.
Operator ruling `r49-w10` leaves rows 2.2 and 2.3 proposed "until #1 settles
the output rate and bandwidth", and the 2026-12-21 settlement on #1 accepts
rework of #2 and #3 if the decimator architecture changes.

The README table is self-inconsistent on this point: `f_s = 4.096 MHz` with
`OSR = 128` gives `f_s/OSR = 32 kS/s`, not the 16 kS/s the same cell
states. Both readings keep the 8 kHz input bandwidth.

## Decision

### D1. Output rate and ratios (rows 2.2, 2.3)

**`f_out = f_s/128 = 32 kS/s`, decimation ratio `f_s/f_out = 128`,
bandwidth `f_B = 8 kHz`, so `f_out = 4·f_B`.** The noise-bandwidth
oversampling ratio `N = f_s/(2·f_B) = 256` that DR-0001's `kT/C` floor and
noise shaping use is unchanged. The README's `OSR = 128` is the decimation
ratio. One `dout_valid` strobe every 128 clocks (31.25 µs). The deferred
stretch keeps the clock and halves the bandwidth to 4 kHz at `f_out = 16 kS/s`
(ratio 256, the README's stretch `OSR = 256`).

Reason: a 16 kHz transition band, 8–24 kHz, now separates the passband
from the first frequency that folds into it, `f_out − f_B = 24 kHz`. Content
at 8–24 kHz reaches the output outside the 0–8 kHz band that rows 2.4–2.6
grade: 8–16 kHz at its own frequency, 16–24 kHz mirrored to `32 kHz − f`.
This is the geometry of the ratified sibling and of shipping wide-band
delta-sigma parts.

### D2. Architecture (row 3.1)

**Adopt the upstream CIC-plus-FIR chain, retargeted: a fourth-order CIC with
`R = 32` (4.096 MHz to 128 kS/s) followed by a 53-tap linear-phase symmetric
FIR that decimates by 4 (128 kS/s to 32 kS/s).** Total ratio 128. In the
upstream RTL ([`REUSE.md`](../../REUSE.md) §1) this is
`CIC_LOG2R = 5`, `FIR_LOG2D = 2`, `N_TAPS = 53`, `COEF_W = 18`,
`COEF_FRAC = 22` (the upstream output shift, D5; the coefficient scale
stays `2⁻¹⁸`); `FIR_LOG2D` keeps the upstream default and the CIC gains
one bit of ratio. "`sinc³`" in the README and `CLAUDE.md` is shorthand for
this chain; neither file is edited by this record.

The FIR is designed by weighted least squares (`scipy.signal.firls`) with
the inverse of the CIC passband droop as its passband target and a stopband
from 24 kHz to the 64 kHz FIR Nyquist. The integer coefficients are in
`decimator_selection.py`: 27 distinct values, symmetric, signed 18-bit at
scale `2⁻¹⁸`, the centre tap adjusted so the sum is exactly `2¹⁸` and the DC
gain is exactly one. The committed integers are the design; the script
regenerates them and fails if they differ.

| Quantity | Value |
|---|---|
| Passband ripple, quantized chain, 0–8 kHz on a 2 Hz grid | 0.0002 dB (0.0000 to +0.0002 dB) |
| Whole-chain attenuation at every frequency that folds into 0–8 kHz, 24 kHz offset from each multiple of 32 kHz, 50 Hz grid with 1 Hz refinement | ≥ 93.65 dB (minimum at 24.000 kHz) |
| Chain attenuation in the transition band | 0.29 dB at 12 kHz, 1.57 at 14, 5.05 at 16, 12.04 at 18, 24.11 at 20, 44.43 at 22, 60.74 at 23 kHz |
| Chain attenuation at non-folding frequencies above 8 kHz | ≥ 72.62 dB (minimum at 112.05 kHz, which maps to the 16 kHz output Nyquist) |

The stopband is graded only where it matters: a frequency folds into
0–8 kHz when its distance to the nearest multiple of 32 kHz is at most
8 kHz. Around each multiple of 128 kHz the FIR is back in its passband
and the CIC alone rejects the image: 94.0 dB at 120 kHz and 98.4 dB at
136 kHz. Frequencies 8–24 kHz away from every multiple of 32 kHz are
rejected by at least 72.6 dB (the minimum at 112.05 kHz; 145 kHz gets
82.4 dB) from 24 kHz upward and land in the output's 8–16 kHz region.

Row 3.4 therefore also binds a **70 dB floor** at every non-folding
frequency from 24 kHz to 2.048 MHz, so the stopband is graded across its
whole range. This departs from the sibling's ratified 75 dB floor, which
these coefficients do not meet (72.62 dB). The floor protects only the
8–16 kHz part of the output, outside the graded band, where direct input
already arrives with 0.29 dB (12 kHz) to 5.05 dB (16 kHz) of attenuation
and the host must filter. Redesigning the FIR to reach 75 dB there would
not remove that obligation.

The folding-band bound is 80 dB where the sibling ratifies 90 dB (80 dB is
its fallback). The sibling states its 90 dB against an 80 dB SNDR target.
This block targets 74 dB SNDR and 78 dB DR (rows 2.4, 2.5), and row 3.4
limits the complete alias to −78 dBFS: 80 dB puts a 0 dBFS folding source
2 dB below that limit, which covers the +1.75 dB analog gain allowance of
DR-0002 D3 without external attenuation. The measured
93.65 dB is margin, not a bound that a later coefficient set must meet.

### D3. Folded noise (row 3.5)

The row keeps its limit: out-of-band content folded into 0–8 kHz at most
2 % of the dynamic-range budget, `6.34e-10 V²`. With the new geometry only
content at least 80 dB (measured 93.6 dB) attenuated folds, so the row is
now satisfiable. The selection record grades 2,129 exact periodic DC orbits
of the ideal loop: the eight counterexample orbits and +511/261631 `V_REF`
at unity gain and loop ratio 3/10, the nominal controls, every reduced
fraction `p/q` with `q` in {113, 116, 125, 127, 169, 511} and `|p/q| ≤ 0.8`,
and the 129-point swing grid at nominal and at loop ratio 3/10. None is
pending.

| Orbit | Period (clocks) | Folded into 0–8 kHz at 32 kS/s (V²) | Folded into 0–8 kHz at 16 kS/s (V²) |
|---|---:|---:|---:|
| ±3/1535 `V_REF`, r = 3/10 | 1535 | 2.67e-15, 2.62e-15 | 8.06e-9, 8.01e-9 |
| ±4/2047 `V_REF`, r = 3/10 | 24564 | 8.38e-16, 8.27e-16 | 9.52e-9, 9.49e-9 |
| ±3/3071, ±6/3071 `V_REF`, r = 3/10 | 3071, 12284 | 8.46e-16 … 1.29e-15 | 4.57e-9 … 1.03e-8 |
| +511/261631 `V_REF`, r = 3/10 | 784893 | 7.89e-16 | 9.56e-9 |
| +12/125, +37/169, ±90/127 `V_REF`, nominal | 500, 507, 508 | 2.31e-17 … 1.82e-15 | 1.98e-9 … 5.68e-9 |
| Worst of all 2,129 orbits: −90/113 `V_REF`, nominal | 452 | **5.66e-14** | — |

The worst folded power is 40.5 dB below the allocation. The same orbits
decimated to 16 kS/s with the same chain fold between 3.1 and 16.3 times
the allocation, which reproduces DR-0002's finding and shows that the
geometry, not the filter, was the cause. The −2 dBFS 1 kHz tone gives a
planning fold of 9.0e-13 V² from the bitstream spectrum, and the decimated
output's in-band noise excluding the tone is 3.53e-10 V² against
1.90e-10 V² of in-band quantization noise plus 1.55e-10 V² of in-band
16-bit rounding. These are quantization-only numbers; thermal noise is
budgeted in DR-0001.

In-band idle lines below 8 kHz are the modulator's own output and no
decimator removes them. The counterexample orbits carry 2.2e-12 to
2.3e-10 V² of such content.

**Lines just above 8 kHz are reclassified, not attenuated.** At 32 kS/s a
bitstream line at 8000.03 Hz stays at 8000.03 Hz in the output, where the
chain gain is about 0 dB. It is not folded, so row 3.5 (content strictly
above 8 kHz folded into 0–8 kHz) does not count it. The spectral estimator
of rows 2.4–2.6 sums bins through `L/4` (DR-0001 §4), and the 4-term window
spreads such a line into those bins, so those rows do count part of it. The
2,129 orbits of the table do not show how large such lines are. A targeted
search of DC levels `p/(512·h·p − m)` (80 cases, nominal and loop ratio
3/10; 8 have no period inside the bound) finds:

| Quantity | Value |
|---|---|
| Largest line in (8000, 8000.98] Hz | 3.27e-9 V² at 8000.061 Hz, −255/130559 `V_REF`, r = 3/10 |
| Cases above row 3.5's 6.34e-10 V² in that interval | 36 |
| Share the §4 sum keeps of the largest line, `L = 2^17` | 0.631 (2.06e-9 V²) |
| DR-0001 quantization share (10 % of the DR budget) | 3.17e-9 V² |

So one such line, charged whole, is 103 % of the planning quantization share
and 10 % of the row 2.5 noise budget (about 0.43 dB of DR); the §4 long
record charges 65 % of the share for the largest one. The share of a line
that the sum keeps depends on its offset from bin `L/4`, so the whole line
is the planning figure. The search is targeted: it is neither exhaustive nor
a bound.

The two estimators are kept, with that split: row 3.5 grades what the
decimator folds, and rows 2.4–2.6 grade what appears in bins `≤ L/4`, keeping
their limits and their inclusive band edge. Excluding bin `L/4` from §4 would
drop the line from every row, and counting it in row 3.5 would fail that row
for content that no practical filter separates from the passband edge. The
cost is that these DC inputs can consume the whole quantization share of rows
2.4 and 2.5. #3 has to show the rows are met with its non-ideal bitstreams,
where noise may or may not break the orbits; no credit is taken for that
here.

### D4. Blockers (row 3.4)

A blocker folds into 0–8 kHz only from `f_out − f_B = 24 kHz` upward, so
the attenuation requirement is ≥ 80 dB at every folding frequency from
24 kHz to 2.048 MHz; the chain gives 93.6 dB. The linear-in-dB ramp from
8 kHz of the withdrawn 16 kS/s mask is dropped: nothing in 8–24 kHz folds.
The complete PCM alias limit of −78 dBFS before and after rounding, the
`L_pin,max(f)` procedure, the paired blocker-on/off grades and the +1.75 dB
gain allowance of DR-0002 D3 are unchanged and apply to folding
frequencies only. In the ideal loop, a 25 kHz blocker at −20 dBFS gives a
complete alias of −117.2 dBFS alone and −112.7 dBFS paired with a −3 dBFS
1 kHz wanted tone; a 15 kHz blocker at −20 dBFS induces −112.4 dBFS of
in-band error over the same wanted tone. All are below −78 dBFS.

A blocker in 8–24 kHz passes to the output (at its own frequency up to
16 kHz, mirrored to `32 kHz − f` above) with the transition-band attenuation
above (a −20 dBFS 15 kHz blocker leaves
−22.95 dBFS at 15 kHz). It cannot saturate the output encoder: row 2.7
bounds the total input to ±1.60 V, so the output stays within ±0.8 of full
scale plus noise. A host that uses the 32 kS/s words directly must filter
8–24 kHz itself; the performance rows 2.4–2.6 are graded over 0–8 kHz.

### D5. Schedule, arithmetic and start-up (rows 3.2, 3.7, 3.8, 2.11)

Number the first rising edge with reset low as edge 0 and use the pre-edge
frame counter `fc = 0…127`. Every edge updates the four CIC integrators
simultaneously from their old states, modulo `2²¹`. On edges 31, 63, 95 and
127 the comb cascade reads the old fourth integrator and the old comb
delays, then shifts the centred sample (`unipolar − 2¹⁹`, signed 21-bit)
into a 54-entry history. At `fc = k < 53` the single multiplier forms
`taps[k]` times the frame-start history entry `k + floor(k/32)`; the
strobe `dout_valid` asserts for one clock at `fc = 53`, the edge after
the last product, so word `j` appears at edge `128j + 53`. The first active edge after reset is edge 0;
synchronous active-high reset clears every register, `dout`, `dout_valid`
and the frame counter, and restarts this phase. The serial reference model
and a vectorized model agree word for word, including across a reset
(`model_check`).

A steady normalized input `v` gives a centred CIC sample `v·2¹⁹`, the MAC
is `v·2³⁷` and the output encoder is row 2.11's round-half-up with
saturation:

```
code = clamp((mac + 2²¹) >>> 22, −32768, +32767)
```

The MAC magnitude is at most `2¹⁹·Σ|taps| = 2¹⁹·412,668 ≈ 2.16e11`, about
2^37.7, so a signed 39-bit accumulator suffices, including the rounding
offset; #2 sizes `ACC_W` with the upstream `acc_bits_needed()` check.
The pinned upstream `rtl/decimator.v` (blob `2d997887…`) does not give this
behavior by changing `CIC_LOG2R`, `N_TAPS`, `COEF_W` and `ACC_W` alone.

The strobe needs no change: upstream loads `dout` and sets `dout_valid` at
`fc == N_TAPS = 53`, which fits the 7-bit counter and the 128-clock frame.
The output shift needs no change either: `COEF_FRAC` is read only by the
rounding constant `1 <<< (COEF_FRAC − 1)` and the shift `>>> COEF_FRAC`, so
setting it to `COEF_FRAC + 4·(CIC_LOG2R − 4) = 22` gives both for the 21-bit
CIC word. The coefficient scale `2⁻¹⁸` lives in the committed integers, not in
that parameter. #2 makes one source change:

- **Coefficient index.** Upstream pads `fc` to the 6-bit `decimator_coef`
  port with `6 − FC_W` zeros. `FC_W` is 7 here, a negative replication count,
  so #2 passes `fc[5:0]` (indices 0–52; the product is unused from `fc = 53`)
  or widens the port.

Nine-of-sixteen and seven-of-sixteen patterns settle to +4096 and −4096;
constant ones and zeros settle to +32767 and −32768.

Discard the first 15 words after each reset: a decision at edge 0 reaches
CIC samples 0–3 and so words 1–15. The first retained word is word 16 at
edge 1973, 481.7 µs after reset. With `S` the first post-reset input edge
that #3 establishes as settled, the first word whose whole input history
is settled is the one-based index

```
1 + ceil((S + 1796)/128)
```

at edge `128·(word − 1) + 53`. The digital discard is 15 words against
10,004 for the withdrawn 19th-order chain.

### D6. Planning cost

By the method of DR-0002's rejected-candidate section (9-track GF180D
library, 79.0272 µm² per flip-flop): state is 168 CIC bits, 1,134 history
bits and about 90 accumulator, output and control bits; about 1,400
flip-flops, 0.11 mm². Scaling DR-0002's synthesized 42×22 MAC by its
0.41 area ratio gives about 0.06 mm² for the 21×18 product; allowing
0.05 mm² for adders, selection and control gives about 0.22 mm² of cells
and 0.30–0.35 mm² placed at 65–75 % utilization, plus #3's analog area.
Clocking 1,400 flip-flop pins at 4.9 fF and 4.096 MHz is 0.30 mW ungated.
The 84 CIC integrator bits update on every `f_s` edge; the 1,134 history and
84 comb bits (1,218 flip-flops) change only at 128 kS/s and can be
clock-gated. The scaled MAC
switching estimate is 0.17–0.44 mW, so the planning range is 0.2–0.5 mW
digital against the 1.0 mW allocation. These are planning estimates for
#2 and #4 to replace with synthesis and placed activity power; the
integrated 0.40 mm² row stays proposed until #4 reports the routed
dimensions.

### D7. Spectral estimator at 32 kS/s (rows 2.4–2.7)

The 16 kS/s estimator summed every bin through the output Nyquist, which
was the 8 kHz band edge. At 32 kS/s the output Nyquist is 16 kHz. The
residual and spur sums therefore stop at 8 kHz inclusive (bin `L/4`);
nothing above it enters signal, noise or spur power. The record lengths
double to `2^11` short and `2^17` long words, which keeps the capture time,
bin widths, bin indices and short-record coverage intervals of DR-0001 §4.
DR-0001 §4 carries the updated protocol and
`test_spectral_qualification.py` exercises it.

## Alternatives considered

- **Keep 16 kS/s and find a longer filter.** Rejected by DR-0002's
  counterexamples and by the 8000.03 Hz line, which no filter of practical
  length attenuates while passing 8 kHz.
- **Keep 16 kS/s and narrow the band.** A 2 kHz transition band (7–9 kHz)
  at the 128 kS/s FIR rate needs about 320 taps; a 1 kHz band needs more.
  It also gives up 12.5 % of the README bandwidth and changes `N`, so
  DR-0001's `kT/C` floor would be re-derived. Narrowing to 4 kHz restores
  `f_out = 4·f_B` but halves the bandwidth.
- **Dither the modulator** to break the idle orbits and keep 16 kS/s. It
  changes the modulator that DR-0001 qualifies (swing, noise and matching
  reassessed), touches ratified row 3.6's comparator definition and needs
  an on-chip or pin-fed random source in #3. The rate change achieves the
  same end with no analog change.
- **CIC of order 5 with `R = 64` and an FIR decimating by 2.** Same
  geometry; the FIR needs about 20 taps at 64 kS/s but needs a droop
  equaliser for 0.26 dB of fifth-order droop and wider 26-bit samples.
  The order-4 chain reuses the upstream structure, with the parameter and
  source change of D2 and D5.
- **A relaxed folded-noise row at 16 kS/s** (allow idle lines in the
  transition band to exceed 2 %). Rejected: it would loosen a row to
  admit a known failure instead of removing its cause.

## Consequences

- Rows 2.2, 2.3, 3.1–3.5 and 3.7 are re-derived for 32 kS/s and stay
  proposed until ratified. The README target table is not edited; §5 of the
  target table records that its "16 kS/s Nyquist output rate" becomes
  32 kS/s when the README is next touched, as its `OSR` cell already
  implies.
- #2 retargets `rtl/decimator.v` with the parameters above and the source change of D5,
  generates the coefficient file from the committed integers, verifies the
  schedule,
  reset, strobe phase, rounding ties and saturation in cocotb, and grades
  the quantized chain against rows 3.3–3.5 with #3's bitstreams.
- #3 is unaffected in coefficients, swing, noise and matching. Its
  blocker and settling evidence is needed at the folding frequencies only.
- #4 synthesizes and places the chain; the history register is the
  dominant digital state and the 0.40 mm² row remains open until placed
  dimensions exist.
- A host that wants 16 kS/s words decimates the 32 kS/s output by two
  after its own low-pass filter, and faces the geometry DR-0002 rejected:
  8–16 kHz folds into 0–8 kHz. Protecting a passband up to `f_p < 8 kHz`
  leaves a transition band from `f_p` to `16 kHz − f_p`, at most 8 kHz wide
  from the 8 kHz point to the top of the 32 kS/s spectrum and none for
  `f_p = 8 kHz`. The filter must suppress 16 kHz, which folds to DC and which
  this chain attenuates by only 5.05 dB.
