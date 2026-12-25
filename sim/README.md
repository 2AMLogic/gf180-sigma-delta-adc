# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, closed-loop DAC step, integrator swing (row 2.9), bitstream to PCM through the DR-0003 chain, coherent SNDR/ENOB/SFDR (DR-0001 §4), analytic 125 C noise budget (DR-0001 §3) |
| `clkgen/`, `comparator/`, `ota/` | transistor-level benches (`testbench/`) and append-only 45-point records (`records/`) |
| `modulator/` | closed-loop bench on the assembled modulator (`sd_mod`): DAC step sign, one nominal point |
| `harness/` | generic sim-harness-core scaffold (`harness/README.md`); not used by the benches above, because multi-corner grids go through `klt sim` |

## Running a sub-block bench

Each bench is a `klt sim` request over `tt/ff/ss/fs/sf` x -40/27/125 C x
2.97/3.30/3.63 V. From the repository root:

```
klt sim sim/<dir>/testbench/<bench>.request.json --wait-for-capacity 600 \
    --portable-paths -o <scratch> --report-out <scratch>/report.json
python3 sim/record_subblocks.py <bench> <scratch>/report.json
```

`<bench>` is `clkgen`, `comparator`, `ota_ac`, `ota_slew`, `ota_settle`,
`ota_settle_mimff` or `ota_settle_mimss`. The last two run the `ota_settle`
deck with the `mimcap_ff` and `mimcap_ss` sections (spec row 1.4).

## Running the DAC step sign bench

One nominal point (about 5 minutes), so it runs locally:

```
klt sim sim/modulator/testbench/dac_sign.request.json --backend local \
    --portable-paths -o <scratch> --report-out <scratch>/report.json
python3 sim/record_subblocks.py dac_sign <scratch>/report.json
```

It holds the input at zero and checks, at every clock after reset, that both
integrators step by `-y` times their DAC coefficient (spec row 3.6).

## Reductions that have no bench yet

`analysis/swing_eval.py` (row 2.9) and `analysis/pcm_eval.py` (modulator FFT,
with `analysis/noise_budget.py` beside it) are unit tested on synthetic data
only. No modulator deck drives them, and no OTA linear-range characterization
supplies `swing_eval` with its range, so there is no swing or FFT evidence.
The `sndr_with_noise_budget_db` figure is a simulated quantization+distortion
residual plus analytic estimates and allocations, not a simulated total.
The budget added sums five rows of the DR-0001 §3 table: first-integrator
`kT/C`, first-OTA thermal, first-OTA flicker, second-integrator sampling and
OTA, and the jitter / reference / charge-injection / settling / decimator
rounding and aliasing allocation. The quantization row is not added; the
residual carries it. The last row is taken whole, so settling, charge
injection and rounding/aliasing already in a residual can be counted twice,
which lowers the estimate.

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: `ota_ac` and `ota_slew` select `mimcap_typical` only. `ota_settle` has
  `ff` and `ss` variants; a corner counts as covered only where `records/`
  holds its record. No loaded swing is simulated at any MIM corner.
- No mismatch: comparator offset and hysteresis are systematic values only.
- No noise, no layout parasitics, no loaded linear-range characterization and
  no integrator swing (row 2.9).
- Ideal references, common-mode voltage, supply and bias current.
- The assembled modulator has only the DAC step sign check, at one nominal
  point with zero input: no integrator swing and no FFT records.
  Spec rows 1.x and 2.x stay pending.
