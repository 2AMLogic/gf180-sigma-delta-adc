# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, closed-loop DAC step, coherent SNDR/ENOB/SFDR (DR-0001 §4) |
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

`<bench>` is `clkgen`, `comparator`, `ota_ac`, `ota_slew` or `ota_settle`.

## Running the DAC step sign bench

One nominal point (about 5 minutes), so it runs locally:

```
klt sim sim/modulator/testbench/dac_sign.request.json --backend local \
    --portable-paths -o <scratch> --report-out <scratch>/report.json
python3 sim/record_subblocks.py dac_sign <scratch>/report.json
```

It holds the input at zero and checks, at every clock after reset, that both
integrators step by `-y` times their DAC coefficient (spec row 3.6).

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: only `mimcap_typical` is simulated. The `ff` and `ss` MIM sections that
  spec row 1.4 asks for in loaded swing and settling are not swept yet.
- No mismatch: comparator offset and hysteresis are systematic values only.
- No noise, no layout parasitics, no loaded linear-range characterization and
  no integrator swing (row 2.9).
- Ideal references, common-mode voltage, supply and bias current.
- The assembled modulator has only the DAC step sign check, at one nominal
  point with zero input: no integrator swing and no FFT records.
  Spec rows 1.x and 2.x stay pending.
