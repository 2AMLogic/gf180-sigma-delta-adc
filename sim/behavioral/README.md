# behavioral

Behavioral model of the ideal modulator loop: `modulator_check.py`, the
testbench behind `spec/decision-records/0001-…` and `0002-…`, and its
records under `records/` (append-only). Standard-library Python only, so it
runs in a fresh agent container with no third-party package.

## What it checks

```
python3 -IB -m unittest discover -s sim/behavioral      # spectral, coherent-folding and ratio-sweep regressions
python3 -I sim/behavioral/modulator_check.py            # full run
python3 -I sim/behavioral/modulator_check.py --quick    # short records, smoke only
python3 -I sim/behavioral/modulator_check.py --write-record sim/behavioral/records
python3 -B sim/behavioral/proposal_check.py           # supplemental feasibility checks
```

Exit status 0 when every gate passes, 1 otherwise. The report printed on
stdout is the record's body.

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

## Supplemental feasibility checks

`proposal_check.py` uses the same ideal loop. It scans 100 spectral cases
at the proposed 0.95–1.05 input/DAC gain range and the full range of
`r = a1·c1/a2` derived from the wide ±10% ratio stress. The existing swing
check and its spectral failure at unrestricted mismatch remain part of
the evidence. The supplemental script also checks a concrete symmetric
255-tap Q18 FIR, the quantized CIC/FIR mask and ripple, folded noise,
the rounded 15 kHz to 1 kHz PCM alias at all 25 wide-stress ratio sets,
steady DC codes and half-LSB rounding ties. These are Python feasibility
checks. Circuit model, mismatch, final RTL timing and routed results
remain qualification tests in #2, #3 and #4.

The [supplemental record](records/20261220-162357-7df4599.md) includes
the current hashes of both scripts and exact periodic-replay row 3.5 results.
The re-run reproduces every prior supplemental numerical result and verdict.
In the regression, 15 and 17 kHz fold onto the same 1 kHz output bin.
The reinforcing replay exceeds the allocation and the cancelling replay
passes. Both would pass if their aliases were added as powers. The
97-clock right rotation of the reinforcing replay also fails with the
pinned four-clock CIC register delay and fixed strobes. For a short
periodic replay, fold FIR taps modulo the CIC period before the FFT.
The periodic FFT helpers accept a power-of-two record length of at
least 256 clocks. The 4096-clock regression checks the same filtered
fold as an 8192-clock repetition of that record.
The serial PCM model reads the pre-edge CIC history on each MAC clock.
A direct moving-average and convolution reference checks the
255-tap candidate and a 256-tap timing fixture. The fixture resets on a
would-be strobe and checks every output edge through word 34 (active
edge 8703) after both resets. The impulse test checks the earliest
contributing decision clock (edge 159) at word 34 for 256 taps.
The integrated start-up rule in DR-0002 D7 additionally needs the
circuit settling edge. For the 100 matching streams, the first
4096 clocks beyond each capture are compared with the start of the
replay. All 100 diverge. The free-running fold remains pending. The phase +2 rad
band-edge regression reproduces the former Hann false pass and checks the
exact periodic FAIL. The command above reproduces the numerical results
with the Python standard library. The recorded hashes identify the script
versions used for that run.

## Single-blocker sweep

`python3 -B sim/behavioral/blocker_sweep.py` reproduces the
[blocker record](records/20261220-162643-7df4599.md). It measures bitstream
gain and rounded PCM at five coherent frequencies, two drives and three
sets of ratios. The complete-alias table adds 210 observations at
8062.5 Hz, 8093.75 Hz and 15 kHz with nominal and all four matching-envelope
corners, two phases (three for the 8093.75 Hz counterexample frequency),
two pin levels and wanted input off, DC or a coincident sine.
All these sampled cases pass both the unrounded and rounded grades.
The −6000 dBFS display floor denotes zero estimated PCM amplitude. The 8062.5 Hz case exceeds the −78 dBFS limit at the
isolated-line planning level in two record lengths at the wide-stress corner.
At 150 kHz a corner with unity DC gain exceeds the +1.75 dB allowance.

The sweep uses the isolated-fundamental planning allocation from DR-0002 D3
to choose its drives. Its first table grades rounded PCM and its second table grades
both the unrounded and rounded PCM. `alias_grade.py` grades the complete blocker-only bin, or the
blocker-induced error when a wanted input is present. For the latter,
supply an aligned wanted-only stream (`wanted_only_bits`). It subtracts
the unrounded outputs for one grade and the final signed PCM words for
the other. Both graders skip the D7 start-up words after reset and check
coherence on the remaining measurement interval. The
`CompleteBlockerAlias` regressions in `test_proposal_check.py` exercise
cancellation, a failing unrounded alias concealed by rounding, and
fractional-cycle records near both output endpoints. They also cover a
1 kHz wanted tone coincident with a 15 kHz blocker alias and short
captures that would grade start-up words. The physical pin
mask remains pending.

## Free-running DC and blocker counterexamples

`python3 -B sim/behavioral/dc_alias_check.py` reproduces the
[DC and blocker record](records/20261220-165618-369dc9b.md). It exits 1 for the
current 255-tap candidate. Exact state recurrence at 0.192 V DC allows
the settled serial PCM to be graded over a whole output period. The
second case grades the 8192 Hz blocker with paired wanted-only controls
at two pin levels and two record lengths. The planning level fails before
rounding in both lengths.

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
