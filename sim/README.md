# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, coherent SNDR/ENOB/SFDR (DR-0001 §4) |
| `clkgen/`, `comparator/`, `ota/` | transistor-level benches (`testbench/`) and append-only 45-point records (`records/`) |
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

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: only `mimcap_typical` is simulated. The `ff` and `ss` MIM sections that
  spec row 1.4 asks for in loaded swing and settling are not swept yet.
- No mismatch: comparator offset and hysteresis are systematic values only.
- No noise, no layout parasitics, no loaded linear-range characterization and
  no integrator swing (row 2.9).
- Ideal references, common-mode voltage, supply and bias current.
- No assembled modulator: no DAC sign check (row 3.6) and no FFT records.
  Spec rows 1.x and 2.x stay pending.
