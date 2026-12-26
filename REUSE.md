# REUSE — what this repository takes from other repositories

Every reuse is pinned to a full commit SHA of its source and says whether
the file is used as copied, retargeted, or only read. A pin is a claim about
bytes: the git blob id of the file at the pinned commit is listed so a
later check can prove the copy. Decision records under
[`spec/decision-records/`](spec/decision-records/) say why each item was
taken; this file only says what.

Issue #2 adds the RTL retargeted below, `reuse.lock.json` and
`scripts/reuse-check.py`, which enforce the pins in §4.

## 1. `2AMLogic/sky130-sigma-delta-adc` @ `6185d49a3e84e7877945826710365d2f6a8f8e50`

The architecture being ported: a second-order single-bit switched-capacitor
delta-sigma modulator and its CIC-plus-FIR decimation filter, verified on
sky130 at 1.8 V. Decisions:
[DR-0001](spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md),
[DR-0002](spec/decision-records/0002-decimator-architecture.md),
[DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md).
DR-0003 selects the upstream CIC-plus-FIR chain retargeted to a 32 kS/s
output (`CIC_LOG2R = 5`, `FIR_LOG2D = 2`, `N_TAPS = 53`, `COEF_W = 18`).
The rejected recursive candidates used the upstream registered CIC
structure, strobe and output conventions as references. Issue #2 retargets
the files marked retargeted below and enforces those pins.

| File at the pinned commit | Git blob id | Use | Consumer |
|---|---|---|---|
| [`rtl/decimator.v`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/rtl/decimator.v) | `2d997887cafa39c9fb776b472da0aecb48cd70a9` | **retargeted**: the registered CIC, serial single-tap FIR schedule, single-clock valid, synchronous reset and saturated signed PCM, with `CIC_LOG2R = 5`, `FIR_LOG2D = 2` (unchanged), `N_TAPS = 53`, `COEF_W = 18`, `COEF_FRAC = 22` (used only as the output shift and rounding constant) and `ACC_W` sized by #2 (39 bits suffice). The upstream strobe at `fc = N_TAPS` is kept. Parameters alone are not enough: #2 changes one thing in the source, taking the 6-bit coefficient index from the 7-bit frame counter ([DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md) D2, D5) | #2 |
| [`verification/decimator/model.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/verification/decimator/model.py) | `6992525137453ab2f6e7f30ad44602e9a56796ca` | **reference** for checks of registered CIC timing and cycle-by-cycle output; constants updated for the 53-tap, ÷4 chain | #2 |
| [`verification/decimator/response.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/verification/decimator/response.py) | `781ba7b47a0b5dc8e47f5c38e1200a3f5038fc5f` | **reference** for whole-chain response checks. At 32 kS/s the graded frequencies are those within 8 kHz of each multiple of 32 kHz ([DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md) D2) | #2 |
| [`rtl/decimator_coef.v`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/rtl/decimator_coef.v) | `2150391ce1710943aa6dabb01cb56f0ae4522fcb` | **retargeted**: replaced by the 53 symmetric 18-bit coefficients at scale `2⁻¹⁸` committed in [`sim/behavioral/decimator_selection.py`](sim/behavioral/decimator_selection.py) (sum `2¹⁸`), keeping the file's role and include convention ([DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md) D2) | #2 |
| [`verification/decimator/design_fir.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/verification/decimator/design_fir.py) | `b924d6a8b6a2ca30163484a3a48d34241f5fd30b` | **reference** for the coefficient conventions only: symmetric integer taps, scale `2⁻¹⁸`, exact sum `2¹⁸`. The selected coefficients come from the least-squares design in `decimator_selection.py`, not from this minimax script | #1, #2 |
| [`rtl/DESIGN_NOTE.md`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/rtl/DESIGN_NOTE.md) | `bda4d1946d1b33dff231566aecb1485f26eb6822` | **read only**: the timing, reset and overflow policy this port's rows 3.2, 3.7 and 3.8 restate; not copied | #1, #2 |
| [`sim/bmodel/model.py`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/sim/bmodel/model.py) | `7ed040467c0ff758f2d205913cabb07e9ba1936d` | **read only**: the behavioral loop whose units (`±1` feedback is full scale), coefficient convention (`0.5 / 0.5`) and non-ideality parameters this port's [`sim/behavioral/modulator_check.py`](sim/behavioral/modulator_check.py) follows; the check itself is standard-library Python and copies no code | #1, #3 |
| [`spec/modulator-adc.md`](https://github.com/2AMLogic/sky130-sigma-delta-adc/blob/6185d49a3e84e7877945826710365d2f6a8f8e50/spec/modulator-adc.md) and its records `DR-006`, `DR-007` under `spec/decisions/` | `46923d5d87415d8e5f0c8a81beffa33a556bc2b9` | **read only**: the evidence conventions (record length, window, bin exclusions, "quantization-only is not SNDR") and the stopband reading that [DR-0002](spec/decision-records/0002-decimator-architecture.md) adapts | #1 |

Not taken from that repository, deliberately:

- The upstream 41-tap coefficients themselves: the retargeted
  `rtl/decimator_coef.v` carries the 53 coefficients of DR-0003. The
  rejected recursive regression model stores its own equalizer and
  elliptic coefficients in `sim/behavioral/recursive_decimator.py`.
- `design/`, `layout/`, `sim/` testbenches — sky130 devices at 1.8 V; the
  analog side is redrawn on gf180mcuD 3.3 V devices in #3.
- `sim/harness/` — not read. This repository keeps no simulation-harness
  package: its benches run as `klt sim` requests
  ([`sim/README.md`](sim/README.md)), and
  [DR-0001](spec/decision-records/0001-modulator-coefficients-and-ktc-budget.md)
  §4 states how a request and report pin and record their inputs (#17).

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

`reuse.lock.json` at the repository root, schema 1: the source repository and
full commit, one `imports` entry per file taken from it with its upstream path,
git blob id, use (`retargeted`, `reference` or `read-only`), the decision that
authorizes it and, for the two retargeted RTL files, the local path, the
SHA-256 of the in-tree file and the exact patch from the pinned base.

- `python3 -I scripts/reuse-check.py` (offline, what CI runs): the lock is well
  formed, every retargeted file exists with its locked SHA-256, and its source
  commit, paths and blob IDs agree with the table in §1. A changed byte,
  removed file or inconsistent pin is reported against its path.
- `python3 -I scripts/reuse-check.py --upstream <clone or URL>`: recomputes
  every blob id from the file at the pinned commit (a changed pin or declared
  base is reported against its path) and applies each declared patch to that
  base, requiring the result to equal the in-tree file (an undeclared local
  edit is reported against its path). Reproduce with
  `git clone https://github.com/2AMLogic/sky130-sigma-delta-adc` and the clone
  path, or pass the URL and let the script make a temporary blob-less clone.

The retarget changes themselves (parameters, coefficient index, sized `MID`)
are listed in the lock and in
[`verification/decimator/README.md`](verification/decimator/README.md).
