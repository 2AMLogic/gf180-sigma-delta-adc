# REUSE — what this repository takes from other repositories

Every reuse is pinned to a full commit SHA of its source and says whether
the file is used as copied, retargeted, or only read. A pin is a claim about
bytes: the git blob id of the file at the pinned commit is listed so a
later check can prove the copy. Decision records under
[`spec/decision-records/`](spec/decision-records/) say why each item was
taken; this file only says what.

This issue (#1) adds no RTL, no `reuse.lock.json` and nothing under
`scripts/`; issue #2 creates the lock that enforces the pins below.

## 1. `2AMLogic/sky130-sigma-delta-adc` @ `6185d49a3e84e7877945826710365d2f6a8f8e50`

The architecture being ported: a second-order single-bit switched-capacitor
delta-sigma modulator and its CIC-plus-FIR decimation filter, verified on
sky130 at 1.8 V. Decisions:
[DR-0001](spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md),
[DR-0002](spec/decision-records/0002-decimator-architecture.md).
The proposed replacement keeps the upstream registered CIC structure,
strobe and output conventions. It changes the CIC order and replaces
the FIR datapath with the equalizer and parallel recursive sections
specified in DR-0002. Issue #2 implements and enforces these pins.

| File at the pinned commit | Git blob id | Use | Consumer |
|---|---|---|---|
| [`rtl/decimator.v`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/rtl/decimator.v) | `2d997887cafa39c9fb776b472da0aecb48cd70a9` | **retargeted**: five integrators and combs, ÷64, signed 32-bit modular registers, pre-edge comb read, then equalize at 64 kS/s and emit every fourth tick. Replace the FIR MAC with the two-partial-product recursive schedule. Keep single-clock valid, synchronous reset and saturated signed PCM. Implement DR-0002's analog blanking and 17-bit final shift | #2 |
| [`verification/decimator/model.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/verification/decimator/model.py) | `6992525137453ab2f6e7f30ad44602e9a56796ca` | **retargeted**: verify the registered CIC timing and cycle-by-cycle output. Replace the FIR reference with the integer recursive equations and reset schedule in DR-0002. Compare with the independent behavioral model | #2 |
| [`verification/decimator/response.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/verification/decimator/response.py) | `781ba7b47a0b5dc8e47f5c38e1200a3f5038fc5f` | **retargeted**: whole-chain response from the implemented CIC, equalizer and complex quantized recursive response, re-graded against rows 3.3, 3.4 and 3.5 (the alias bands are contiguous here, so the upstream's gap band is dropped) | #2 |
| [`rtl/DESIGN_NOTE.md`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/rtl/DESIGN_NOTE.md) | `bda4d1946d1b33dff231566aecb1485f26eb6822` | **read only**: the timing, reset and overflow policy this port's rows 3.2, 3.7 and 3.8 restate; not copied | #1, #2 |
| [`sim/bmodel/model.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/sim/bmodel/model.py) | `7ed040467c0ff758f2d205913cabb07e9ba1936d` | **read only**: the behavioral loop whose units (`±1` feedback is full scale), coefficient convention (`0.5 / 0.5`) and non-ideality parameters this port's [`sim/behavioral/modulator_check.py`](sim/behavioral/modulator_check.py) follows; the check itself is standard-library Python and copies no code | #1, #3 |
| [`spec/modulator-adc.md`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/spec/modulator-adc.md) and its records `DR-006`, `DR-007` under `spec/decisions/` | `46923d5d…bc2b9` (`modulator-adc.md`) | **read only**: the evidence conventions (record length, window, bin exclusions, "quantization-only is not SNDR") and the stopband reading that [DR-0002](spec/decision-records/0002-decimator-architecture.md) adapts | #1 |

Not taken from that repository, deliberately:

- `rtl/decimator_coef.v` and `verification/decimator/design_fir.py` belong
  to the upstream 41-tap FIR. The replacement uses the equalizer and
  quantized elliptic coefficients in `sim/behavioral/recursive_decimator.py`.
- `design/`, `layout/`, `sim/` testbenches — sky130 devices at 1.8 V; the
  analog side is redrawn on gf180mcuD 3.3 V devices in #3.
- `sim/harness/` — not read; this repository's harness is the scaffolded
  generic core ([`sim/harness/README.md`](sim/harness/README.md)).

## 2. Same-PDK siblings (read only)

| Repository @ commit | What was read | For |
|---|---|---|
| `2AMLogic/gf180-opamp` @ `bd4455bb45629341e95e8c4ed5ee2705a023248b` | `spec/target-spec.md` output-swing row (`≥ 2.3 Vpp` target, `2.46 Vpp` worst measured over 45 PVT points, record `sim/slew-swing-power/records/20261010-161852-0127eb7.md`); decision-record template (`NNNN-<slug>.md`: Status / Context / Decision / Alternatives considered / Consequences) | the headroom statement of [DR-0001](spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md) §4; this repository's record format |
| `2AMLogic/gf180-sar-adc` @ `c2fe001e34695f945c00dcbe25435f7a4a6444fa` | `reuse.lock.json` schema (`schema: 1`, `imports` with `sibling`, `commit`, `decision`); the `SNDR + 6 dB` SFDR convention of its README | the lock file #2 will create; spec row 2.6 |

No file is copied from either.

## 3. PDK

| Source | Pin | What is used |
|---|---|---|
| gf180mcu, variant `gf180mcuD`, installed by ciel from open_pdks | open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` | the MIM capacitor `cap_mim_2f0fF` (xschem symbol with instance property `model=cap_mim_2f0_m4m5_noshield`; subcircuit in `libs.tech/ngspice/sm141064_mim.spice`, section `cap_mim_new`, matching the GF180D M4–M5 extraction rule) whose density, perimeter term, corners and temperature coefficients [DR-0001](spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md) §3 quotes |

The PDK pin is the same open_pdks commit the sibling `gf180-sar-adc` pins
in its `sim/toolchain.json`.

## 4. Enforcement (issue #2)

`reuse.lock.json` at the repository root, schema 1: one `imports` entry per
file taken from `2AMLogic/sky130-sigma-delta-adc` with the `commit` above
and the `decision` that authorizes it, and a hash check that fails when a
retargeted file's upstream base no longer matches the blob id in §1.
