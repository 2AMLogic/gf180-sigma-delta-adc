# 0004: Circuit changes for the integrator swing (row 2.9)

- **Status**: proposed
- **Date**: 2026-12-29
- **Decided by**: Loom Builder agent, issue #72
- **Spec lines affected**: none. `spec/target-spec.md` row 2.9 and its 70 %
  limit are unchanged, and so are the committed `design/` netlists.
- **Evidence**: [`20261229-210108-ec1967b-swing_options.md`](../../sim/modulator/options/records/20261229-210108-ec1967b-swing_options.md) (and its `.json`), written by
  [`sim/modulator/swing_options.py`](../../sim/modulator/swing_options.py)

## Context

Row 2.9 fails on the committed circuit (`sim/README.md`, "Row 2.9 grade over
the grid"). This record compares changes on test copies of the netlist, at the
five screening points of issue #72.

## Result

**No simulated option meets row 2.9.** No change is adopted.

Worst fraction over the points run; the limit is 0.70. `cs05` = half the first
sampling capacitance, `rsw` = series resistance in each charge-transfer path,
`cin` = capacitance added at each first-amplifier input.

| Option | Points | Window (clocks) | `x1_vdd` | `x1p` | `x1n` | `x2_vdd` | `x2p` | `x2n` | Settling, max (%) | 125 C noise (V^2, of budget) | SQNR (dB) | Supply (mA) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| committed circuit | 5 | 16384 | 0.925 | 1.860 | 1.891 | 0.248 | 0.770 | 0.772 | 0.0002 | 1.379e-08, 44 % | 98.28 | 0.660 |
| `cs05` | 2 | 384 | 0.774 | 1.564 | 1.580 | 0.226 | 0.706 | 0.758 | 0.0001 | 2.790e-08, 88 % | 98.28 | 0.653 |
| `cs05` + `rsw` 10k | 5 | 384 | 0.349 | 0.759 | 0.759 | 0.226 | 0.764 | 0.764 | 0.0019 | 2.790e-08, 88 % | 98.28 | 0.660 |
| `cs05` + `rsw` 25k | 5 | 384 | 0.169 | 0.590 | 0.590 | 0.226 | 0.768 | 0.768 | 0.527 | 2.790e-08, 88 % | 98.28 | 0.660 |
| `cs05` + `rsw` 60k | 5 | 384 | 0.152 | 0.577 | 0.566 | 0.226 | 0.759 | 0.758 | 9.61 | 2.790e-08, 88 % | 98.28 | 0.660 |
| `cs05` + `cin` 4p | 5 | 384 | 0.200 | 0.424 | 0.424 | 0.225 | 0.766 | 0.762 | 0.0059 (2 points) | 3.814e-08, 120 % | 98.28 | 0.660 |

## What blocks the row

- **The second integrator.** Its nodes reach 0.77 of their linear range on the
  committed circuit at the hot 2.97 V points, and stay at 0.76 to 0.77 under
  every change made to the first integrator alone. The row covers both
  integrators, so a change to the first one cannot pass it by itself.
- **Series resistance trades swing against settling.** With half the sampling
  capacitance, 10 kOhm settles to 0.0019 % but leaves the `x1` nodes at 0.759.
  25 kOhm brings them to 0.590 but settles to 0.53 %. No value between the two
  was simulated.
- **Input capacitance trades swing against noise.** With half the sampling
  capacitance, 4 pF at each input brings the `x1` nodes to 0.424. The budgeted
  125 C noise becomes 120 % of the DR >= 78 dB budget.

## Best candidate and its cost

The candidate to carry forward for the **first** integrator is half the first
sampling capacitance (input and DAC, 0.5 pF) with a series resistance of about
10 kOhm to 25 kOhm in each charge-transfer path, and `c1` doubled. It does not
meet the row. Its costs:

- Budgeted 125 C noise rises from 44 % to 88 % of the budget. The first OTA's
  thermal estimate alone is 61 %, against DR-0001's 25 % allocation.
- `b1 = a1 = 1/32` and `c1 = 3/16`. The ideal loop's bitstream, and so its
  SQNR (98.28 dB at -2 dBFS), do not change.
- The series resistance must be chosen against the 0.01 % settling target.
- Supply current is about unchanged (0.66 mA).

## Not established

- Nothing here passes: every option run used a window far shorter than 2^14
  clocks, which can only reject.
- The options were run from the two exact peaks only, not from the rising
  zero crossing. The worst start phase of an option is therefore not
  established, and on the committed circuit the zero crossing is the worst for
  `x2` at some points.
- The comparison issue #72 asks for is incomplete. The batch fleet refused the
  other jobs for capacity. Series resistance and input capacitance were
  simulated only on top of the halved sampling capacitor, never alone. Halving
  alone has two of five points. `C_I1` doubling was not simulated.
- Changes to the second integrator (scaling `C_I2`, or resistance in its
  transfer paths) are defined in the script but were not simulated.
- The series resistor is an ideal element standing in for a smaller switch.
  Its corner spread, charge injection and layout were not modelled. Slower
  clock edges were not tried.
- The difference between the reduced deck and `sd_mod` was measured on the
  unchanged circuit and may not carry over to an option.
- The noise figures are the DR-0001 first-order formulas and allocations.
  Flicker noise is carried over, although more noise gain would raise it.

## Next

Simulate the second-integrator options and a resistance between 10 kOhm and
25 kOhm from all three start phases, then take any option that stays within
70 % to a 2^14-clock window. Adoption and the 135-point rerun follow that.
