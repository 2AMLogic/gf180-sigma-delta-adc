# behavioral

Behavioral model of the ideal modulator loop: `modulator_check.py`, the
testbench behind `spec/decision-records/0001-…` and `0002-…`, and its
records under `records/` (append-only). Standard-library Python only, so it
runs in a fresh agent container with no third-party package.

## What it checks

```
python3 -IB -m unittest discover -s sim/behavioral      # FFT edge and endpoint regressions
python3 -I sim/behavioral/modulator_check.py            # full run, about 20 s
python3 -I sim/behavioral/modulator_check.py --quick    # short records, smoke only
python3 -I sim/behavioral/modulator_check.py --write-record sim/behavioral/records
```

Exit status 0 when every gate passes, 1 otherwise. The report printed on
stdout is the record's body.

| Gate | Limit |
|---|---|
| Estimator self-test: 1 kHz tone in white noise | SQNR within ±1.0 dB of the closed-form value |
| Loop invariance: two coefficient sets with the same `a1·c1/a2` | bit-for-bit identical bitstreams |
| Integrator swing at −2 dBFS (±1.60 V differential), 1 kHz | Each integrator uses ≤ 70 % of the rail (differential envelope) and ≤ 70 % of the assumed 1.40 Vpp linear range about VCM (per-node envelope) |
| Swing in every ±10 % single-coefficient corner | both limits |
| Swing at every DC level in `±0.8·V_REF`, steady state | both limits |
| Ideal quantization-limited SQNR, 0–8 kHz, Hann window, coherent tone | `> 82 dB` at −3 dBFS and at −2 dBFS |

The same run prints the amplitude sweep, the noise budget of decision
record 0001 (`kT/C` floor and planning values at 125 °C) and the folded-noise
arithmetic of decision record 0002, so every number in those records is
reproduced by one command. The SQNR figures are quantization-only: the
loop is ideal, has no thermal noise and no non-ideality, and they are never
to be quoted as SNDR.

## Records

`records/<YYYYMMDD>-<HHMMSS>-<git short sha>.md`, the same id shape as
`sim/harness/` mints, with the script's own SHA-256 and the run conditions
in the header and a JSON block at the end. `--write-record` never
overwrites an existing record; a later record supersedes an earlier one by
saying why, never by editing it. The record cited by the spec is
[`records/20261220-091110-48c07a3.md`](records/20261220-091110-48c07a3.md).

When the script changes, commit it first and then run with
`--write-record`, so the id's short SHA names a commit that contains the
exact script; the SHA-256 in the record is the binding provenance either
way.

## Model

Second-order single-bit loop, two delaying integrators, DAC fed back into
both, coefficients `b1 = a1 = a2 = 1/8`, `c1 = 3/8` in units of
`V_REF = V_REFP − V_REFN = 2.0 V`; the equations and the coefficient
convention are in the script's docstring and in
[`spec/decision-records/0001`](../../spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md).
The FFT is an iterative radix-2 with a packed real input; the window is
Hann with coherent sampling, so the tone's leakage is confined to ±1 bin.
