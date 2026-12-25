# behavioral

Behavioral model of the ideal modulator loop: `modulator_check.py`, the
testbench behind `spec/decision-records/0001-…` and `0002-…`, the decimator
selection check behind `0003-…`, and their records under `records/`
(append-only). The modulator script uses the Python
standard library. Behavioral test discovery and the recursive-filter checks
also use NumPy, SciPy and mpmath.

## What it checks

```
# Complete behavioral test discovery from a fresh Python environment
uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 --with mpmath==1.4.1 python -IB -m unittest discover -s sim/behavioral
# With the same packages installed in the active Python environment
python3 -IB -m unittest discover -s sim/behavioral

python3 -I sim/behavioral/modulator_check.py            # full run
python3 -I sim/behavioral/modulator_check.py --quick    # short records, smoke only
python3 -I sim/behavioral/modulator_check.py --write-record sim/behavioral/records
python3 -B sim/behavioral/proposal_check.py           # supplemental feasibility checks
uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 python -B sim/behavioral/decimator_selection.py            # full run
uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 python -B sim/behavioral/decimator_selection.py --quick    # smoke
```

Exit status 0 when every gate passes, 1 otherwise. The report printed on
stdout is the record's body.

[`scripts/check.sh`](../../scripts/check.sh) runs the discovery command above
verbosely on Python 3.12 (`UV_PYTHON` overrides) with these pins; `npm test`
and CI ([`ci.yml`](../../.github/workflows/ci.yml)) call it. It exits nonzero
when a `test_*.py` file contributes no test or when the `--with` pins in this
README differ from its own. `BEHAVIORAL_DIR=<dir> scripts/check.sh` points the
test step at another directory.

| Gate | Limit |
|---|---|
| Estimator self-test: 1 kHz tone in white noise | SQNR within ±1.0 dB of the closed-form value |
| Loop invariance: two coefficient sets with the same `a1·c1/a2` | bit-for-bit identical bitstreams |
| Integrator swing at −2 dBFS (±1.60 V differential), 1 kHz | Each integrator uses ≤ 70 % of the rail (differential envelope) and ≤ 70 % of the assumed 1.40 Vpp linear range about VCM (per-node envelope) |
| 1 kHz tone starting at its positive and negative peaks, from zero state | both limits from the first active edge, including the discarded PCM frames |
| Swing with eight single-ratio changes and all 16 joint ±10 % endpoints at −2 dBFS | both limits |
| Swing at 129 DC levels from reset in `±0.8·V_REF`, nominal and all 24 variations | both limits |
| Ideal quantization-limited SQNR, 0–8 kHz, Hann window, coherent tone | `> 82 dB` at −3 dBFS and at −2 dBFS |

The same run prints the amplitude sweep, the noise budget of decision
record 0001 (`kT/C` floor and planning values at 125 °C) and the folded-noise
arithmetic of decision record 0002, so every number in those records is
reproduced by one command. The SQNR figures are quantization-only: the
loop is ideal, has no thermal noise and no non-ideality, and they are never
to be quoted as SNDR.

## Selected decimator (DR-0003)

`decimator_selection.py` grades the chain selected in
[DR-0003](../../spec/decision-records/0003-output-rate-and-decimator-selection.md):
a CIC of order 4 with `R = 32` and a 53-tap symmetric FIR decimating by 4
to a 32 kS/s output. The script commits the integer coefficients and
regenerates them. Its gates are the quantized whole-chain response
(ripple, exact unity DC gain, at least 80 dB at every frequency that
folds into 0–8 kHz), the equality of a vectorized model with a serial
register-level schedule (strobe at frame counter 53 of 128, 15 discarded
words, reset), row 3.5 on 2,129 exact periodic DC orbits found by integer
state recurrence, a control that the same orbits decimated to 16 kS/s
exceed the row 3.5 limit, the −2 dBFS tone, and in the full run two
blockers. `test_decimator_selection.py` holds the regressions, including a
33-tap design that must fail the stopband gate. The current record is
[`records/20261224-173614-7cb1933.md`](records/20261224-173614-7cb1933.md). The quick run skips the
larger DC denominators and the blockers. Every number the script prints
is quantization-only and ideal-loop.

## Recursive decimator candidate

The [near-edge qualification record](records/20261220-232716-b2ee1be.md)
gives the earlier passing results for the quantized CIC5 ÷64, equalizer
and 19th-order elliptic ÷4. The
[exact DC counterexample record](records/20261221-011634-8f0fc43.md)
withdraws this candidate. Run `check_recursive_decimator.py response dc`
to reproduce the passing response and eight failing exact DC orbits.
The `dc` gate compares the signed fold and settled fixed-point MACs before
PCM rounding and exits 1 for this candidate. Run
`check_recursive_decimator.py response dc-edge` to reproduce the
[independent single-line lower bound](records/20261221-014844-dc-edge.md)
for the longer +511/261631 V_REF reset orbit. This check exits 1 for a
proven violation and 2 if the lower bound leaves the result pending.

The `dc-samples` command retains the original 850 exact cases, 28,724
near-edge cases and the +51/511 V_REF control. The `pcm` command
cross-checks all 21 earlier FIR failures and the original +0.192 V
control. The `blockers` sweep grades both fixed-point outputs before
rounding and final PCM16.

The `replays` command requires 102 sufficient upper bounds at the original
phases. It accepts `--workers` to grade ratios in parallel. The
[earlier recursive study](records/20261220-221050-b34d858.md) preserves the
15th-order filter's results, including the explicitly adjusted phases from
`free_tone_cycles.py`. The [original-phase derivation](records/20261220-225425-1627feb.md)
also gives the method used for the revised coefficients.

The FIR studies below preserve the previous architectures and their controls.

## Supplemental feasibility checks

`proposal_check.py` uses the same ideal loop. It scans 100 spectral cases
at the proposed 0.95–1.05 input/DAC gain range and the full range of
`r = a1·c1/a2` derived from the wide ±10% ratio stress. The existing swing
check and its spectral failure at unrestricted mismatch remain part of
the evidence. The supplemental script also checks a concrete symmetric
512-tap Q18 FIR, the quantized CIC/FIR mask and ripple, folded noise,
the rounded 15 kHz to 1 kHz PCM alias at all 25 wide-stress ratio sets,
steady DC codes and half-LSB rounding ties. These are Python feasibility
checks. Circuit model, mismatch, final RTL timing and routed results
remain qualification tests in #2, #3 and #4.

The [revised record](records/20261220-172105-4a13e82.md) includes the exact
periodic-replay row 3.5 results and the hashes of the grading scripts.
The original 255-tap coefficients are retained for regression controls.
Their reinforcing and 97-clock-rotated 15/17 kHz replays fail when the
grader preserves the four-clock CIC register delay and fixed strobes.
The revised filter passes those replays. The periodic FFT helpers
accept power-of-two records of at least 256 clocks and fold FIR
coefficients modulo the CIC period for short replays.

The serial model pre-adds each pair of samples for the 512-tap FIR.
A direct moving-average and convolution reference checks the
paired history reads, last product, strobe edges and reset. At 512 taps
the first digitally retained word is word 66 at edge 16895. The impulse
test checks edge 159 as the earliest contributing decision clock when
tap 511 is nonzero. Applying the integrated startup rule in DR-0002 D7
requires the circuit settling edge.

The script compares 4096 clocks past each matching or two-tone capture
with the start of its periodic replay. All 102 free-running tone
streams diverge. Their folded power for this historical FIR remains pending.
The band-edge regression keeps the original filter's phase +2 rad case and reproduces
the former Hann false pass before checking the exact periodic FAIL.

## Single-blocker sweep

`python3 -B sim/behavioral/blocker_sweep.py` reproduces the
[revised blocker record](records/20261220-172104-4a13e82.md). It measures bitstream
gain and rounded PCM at five coherent frequencies, two drives and three
sets of ratios. The complete-alias table adds 210 observations at
8062.5 Hz, 8093.75 Hz and 15 kHz with nominal and all four matching-envelope
corners, two phases (three for the 8093.75 Hz counterexample frequency),
two pin levels and wanted input off, DC or a coincident sine. The
[original record](records/20261220-162643-7df4599.md) preserves the
wide-stress rounded alias failure at 8062.5 Hz. At 150 kHz even a
corner with unity DC gain exceeds the +1.75 dB gain allowance.

`alias_grade.py` grades the complete blocker-only bin or the
blocker-induced error with a wanted input. In the second case it uses an
aligned wanted-only stream supplied as `wanted_only_bits`. One grade
subtracts the unrounded outputs and the other subtracts the final
signed PCM words. Both grades skip the D7 discard and check coherence
on the measurement interval. The physical pin mask remains pending.

## Free-running DC and 8192 Hz paired blocker

`python3 -B sim/behavioral/dc_alias_check.py` compares the original
and revised FIRs at the exact +0.192 V DC idle cycle and the 8192 Hz
blocker, then grades exact periodic DC fractions at denominators
113, 116, 127 and 169 and the 129 DC-grid points at r = 0.30. It checks
the signed spectral reconstruction against serial PCM for the original
control and the review's odd and even cycles. The wider family uses
independent circular CIC/FIR convolution at the fixed strobes after
an exact state recurrence; the 504 graded cases contain 21 failures.
The 512-tap candidate passes the earlier +0.192 V control but fails
the expanded family, so the command exits 1.

With `--sweep --workers 12`, the command also grades 500 and 2000
words at five pin drives, 24 phases and six ideal-loop ratio settings.
The [earlier record](records/20261220-172105-4a13e82.md) documents that
sampled range. The [DC-family record](records/20261220-174117-a2e8bfb.md) documents
the current failures and the candidate's retained passing controls.

The numerical feasibility study uses the relaxed response constraints
to lower-bound folded power for the entire proposed symmetric 512-tap
FIR class (both tap parities). Run with NumPy 2.5.5 and SciPy 1.18.1:

```
uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 python -B sim/behavioral/dc_fir_feasibility.py
```

Exit status 0 means the study successfully establishes the feasibility
conflict. The coefficients remain controls pending an architecture
decision in DR-0002 §3.

## Spectral qualification regression

`test_spectral_qualification.py` exercises the PCM estimator and the
full-band qualification rule of DR-0001 §4 with a 1 kHz tone, noise and
injected low-frequency, close-in and 3 kHz spurs, as well as a broadband
noise mismatch. The short records agree within the cross-check tolerance
even though the comparison's long record fails a converter target. The
qualification test leaves missing excluded-band or remaining-band bounds
pending and rejects the failing cases once both bounds are applied.
These synthetic streams validate the grading procedure. Circuit spectral
evidence remains due in #3.

## Records

`records/<YYYYMMDD>-<HHMMSS>-<git short sha>.md`, the same id shape as
`sim/harness/` mints, with the script's own SHA-256 and the run conditions
in the header and a JSON block at the end. `--write-record` never
overwrites an existing record; a later record supersedes an earlier one by
saying why, never by editing it. The current record grades DC from reset
and adds tones starting at either peak with the revised second-stage
coefficients, and corrects the second-stage four-event sampling variance.
The spec cites
[`records/20261220-125601-4a2fbfd.md`](records/20261220-125601-4a2fbfd.md).

When the script changes, commit it first and then run with
`--write-record`, so the id's short SHA names a commit that contains the
exact script; the SHA-256 in the record is the binding provenance either
way.

## Model

Second-order single-bit loop, two delaying integrators, DAC fed back into
both, coefficients `b1 = a1 = 1/16`, `c1 = 3/32`, `a2 = 1/64` in units of
`V_REF = V_REFP − V_REFN = 2.0 V`; the equations and the coefficient
convention are in the script's docstring and in
[`spec/decision-records/0001`](../../spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md).
The FFT is an iterative radix-2 with a packed real input; the window is
Hann with coherent sampling, so the tone's leakage is confined to ±1 bin.
