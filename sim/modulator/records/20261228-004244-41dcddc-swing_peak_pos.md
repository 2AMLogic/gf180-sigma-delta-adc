# swing_peak_pos PVT x MIM record 20261228-004244-41dcddc-swing_peak_pos

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the positive peak (+1.6 V differential, phase 90 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 7 without, 0 with, 128 unmeasured or incomplete
- **Verdict**: FAIL (7/135 points, 7 with a missed limit, 128 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.14.dev1513+gb59cebbb0021`
- **Batch job**: `klt-sim-928215768b41`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_pos.spice` sha256 `a6bda250b5c88defae5bdaec8df22d3c967c9e76825943e46b4e68be2a690f94`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_pos.request.json` sha256 `f7c7903bcec7d2893285c1da80889ae1c816e9ce270d90d93206715340fa4bc3`; run request `sim/modulator/testbench/swing_peak_pos_2v97_27c_a.request.json` sha256 `216dfc95fc6be5bf4d3e4848734d8968966d68b65b282588edd5d8240ac56788` (batch and corners differ only)

## Limits

| Figure | Unit | Min | Max |
|---|---|---:|---:|
| x1p_range_frac |  |  | 0.7 |
| x1n_range_frac |  |  | 0.7 |
| x2p_range_frac |  |  | 0.7 |
| x2n_range_frac |  |  | 0.7 |
| x1_vdd_frac |  |  | 0.7 |
| x2_vdd_frac |  |  | 0.7 |
| decision_error_flag |  |  | 0 |
| capture_end_s | ms | 4.00979 |  |

## Range over the grid

| Figure | Unit | Min (point) | Max (point) |
|---|---|---|---|
| x1p_min_v | V | 0.9479 (fs_mimss/27C/2.97V) | 0.9916 (ss_mimff/27C/2.97V) |
| x1p_max_v | V | 2.247 (ss_mimff/27C/2.97V) | 2.284 (fs_mimss/27C/2.97V) |
| x1n_min_v | V | 1.031 (fs_mimss/27C/2.97V) | 1.052 (sf_mimff/27C/2.97V) |
| x1n_max_v | V | 2.298 (ss_mimff/27C/2.97V) | 2.341 (fs_mimss/27C/2.97V) |
| x2p_min_v | V | 1.461 (fs_mimss/27C/2.97V) | 1.481 (ss_mimff/27C/2.97V) |
| x2p_max_v | V | 1.877 (ss_mimss/27C/2.97V) | 1.912 (fs_mimff/27C/2.97V) |
| x2n_min_v | V | 1.469 (fs_mimss/27C/2.97V) | 1.481 (sf_mimff/27C/2.97V) |
| x2n_max_v | V | 1.876 (ss_mimss/27C/2.97V) | 1.914 (fs_mimff/27C/2.97V) |
| x1p_range_frac |  | 1.296 (sf_mimff/27C/2.97V) | 1.435 (fs_mimss/27C/2.97V) |
| x1n_range_frac |  | 1.3 (sf_mimff/27C/2.97V) | 1.413 (fs_mimss/27C/2.97V) |
| x2p_range_frac |  | 0.4703 (ss_mimss/27C/2.97V) | 0.5363 (fs_mimff/27C/2.97V) |
| x2n_range_frac |  | 0.467 (ss_mimss/27C/2.97V) | 0.5401 (fs_mimff/27C/2.97V) |
| x1_min_v | V | -1.393 (fs_mimss/27C/2.97V) | -1.307 (ss_mimff/27C/2.97V) |
| x2_min_v | V | -0.3689 (fs_mimss/27C/2.97V) | -0.3264 (ss_mimff/27C/2.97V) |
| x1_max_v | V | 1.196 (ss_mimff/27C/2.97V) | 1.252 (fs_mimss/27C/2.97V) |
| x2_max_v | V | 0.3274 (ss_mimff/27C/2.97V) | 0.3681 (fs_mimss/27C/2.97V) |
| x1_vdd_frac |  | 0.88 (ss_mimff/27C/2.97V) | 0.9383 (fs_mimss/27C/2.97V) |
| x2_vdd_frac |  | 0.2205 (ss_mimff/27C/2.97V) | 0.2484 (fs_mimss/27C/2.97V) |
| idd_avg | mA | -0.646 (sf/27C/2.97V) | -0.6406 (ss_mimff/27C/2.97V) |
| capture_end_s | ms | 4.01 (fs/27C/2.97V) | 4.01 (ss_mimss/27C/2.97V) |
| decision_error_flag |  | 0 (fs/27C/2.97V) | 0 (ss_mimss/27C/2.97V) |
| decision_error_max_abs_x2_v | mV | 0 (fs/27C/2.97V) | 0 (ss_mimss/27C/2.97V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | MISSING |
| typical/-40C/3.63V | MISSING |
| typical/27C/2.97V | MISSING |
| typical/27C/3.30V | MISSING |
| typical/27C/3.63V | MISSING |
| typical/125C/2.97V | MISSING |
| typical/125C/3.30V | MISSING |
| typical/125C/3.63V | MISSING |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | MISSING |
| typical_mimff/-40C/3.63V | MISSING |
| typical_mimff/27C/2.97V | MISSING |
| typical_mimff/27C/3.30V | MISSING |
| typical_mimff/27C/3.63V | MISSING |
| typical_mimff/125C/2.97V | MISSING |
| typical_mimff/125C/3.30V | MISSING |
| typical_mimff/125C/3.63V | MISSING |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | MISSING |
| typical_mimss/-40C/3.63V | MISSING |
| typical_mimss/27C/2.97V | MISSING |
| typical_mimss/27C/3.30V | MISSING |
| typical_mimss/27C/3.63V | MISSING |
| typical_mimss/125C/2.97V | MISSING |
| typical_mimss/125C/3.30V | MISSING |
| typical_mimss/125C/3.63V | MISSING |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | MISSING |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | MISSING |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | MISSING |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | MISSING |
| ff_mimff/-40C/3.63V | MISSING |
| ff_mimff/27C/2.97V | MISSING |
| ff_mimff/27C/3.30V | MISSING |
| ff_mimff/27C/3.63V | MISSING |
| ff_mimff/125C/2.97V | MISSING |
| ff_mimff/125C/3.30V | MISSING |
| ff_mimff/125C/3.63V | MISSING |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | MISSING |
| ff_mimss/-40C/3.63V | MISSING |
| ff_mimss/27C/2.97V | MISSING |
| ff_mimss/27C/3.30V | MISSING |
| ff_mimss/27C/3.63V | MISSING |
| ff_mimss/125C/2.97V | MISSING |
| ff_mimss/125C/3.30V | MISSING |
| ff_mimss/125C/3.63V | MISSING |
| ss/-40C/2.97V | MISSING |
| ss/-40C/3.30V | MISSING |
| ss/-40C/3.63V | MISSING |
| ss/27C/2.97V | MISSING |
| ss/27C/3.30V | MISSING |
| ss/27C/3.63V | MISSING |
| ss/125C/2.97V | MISSING |
| ss/125C/3.30V | MISSING |
| ss/125C/3.63V | MISSING |
| ss_mimff/-40C/2.97V | MISSING |
| ss_mimff/-40C/3.30V | MISSING |
| ss_mimff/-40C/3.63V | MISSING |
| ss_mimff/27C/2.97V | 0.9916 | 2.247 | 1.052 | 2.298 | 1.481 | 1.88 | 1.481 | 1.88 | 1.363 | 1.342 | 0.4754 | 0.4764 | -1.307 | -0.3264 | 1.196 | 0.3274 | 0.88 | 0.2205 | -0.6406 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/27C/3.30V | MISSING |
| ss_mimff/27C/3.63V | MISSING |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | MISSING |
| ss_mimff/125C/3.63V | MISSING |
| ss_mimss/-40C/2.97V | MISSING |
| ss_mimss/-40C/3.30V | MISSING |
| ss_mimss/-40C/3.63V | MISSING |
| ss_mimss/27C/2.97V | 0.9771 | 2.258 | 1.041 | 2.312 | 1.477 | 1.877 | 1.476 | 1.876 | 1.393 | 1.371 | 0.4703 | 0.467 | -1.335 | -0.3464 | 1.217 | 0.3489 | 0.8991 | 0.235 | -0.6406 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/27C/3.30V | MISSING |
| ss_mimss/27C/3.63V | MISSING |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | MISSING |
| ss_mimss/125C/3.63V | MISSING |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | MISSING |
| fs/27C/2.97V | 0.9545 | 2.278 | 1.039 | 2.336 | 1.464 | 1.912 | 1.473 | 1.913 | 1.421 | 1.401 | 0.5362 | 0.5365 | -1.381 | -0.3592 | 1.238 | 0.3611 | 0.93 | 0.2432 | -0.6452 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | MISSING |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | MISSING |
| fs_mimff/-40C/2.97V | MISSING |
| fs_mimff/-40C/3.30V | MISSING |
| fs_mimff/-40C/3.63V | MISSING |
| fs_mimff/27C/2.97V | 0.9745 | 2.275 | 1.044 | 2.317 | 1.476 | 1.912 | 1.478 | 1.914 | 1.38 | 1.363 | 0.5363 | 0.5401 | -1.342 | -0.3517 | 1.23 | 0.3507 | 0.9038 | 0.2368 | -0.6452 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/27C/3.30V | MISSING |
| fs_mimff/27C/3.63V | MISSING |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | MISSING |
| fs_mimff/125C/3.63V | MISSING |
| fs_mimss/-40C/2.97V | MISSING |
| fs_mimss/-40C/3.30V | MISSING |
| fs_mimss/-40C/3.63V | MISSING |
| fs_mimss/27C/2.97V | 0.9479 | 2.284 | 1.031 | 2.341 | 1.461 | 1.912 | 1.469 | 1.909 | 1.435 | 1.413 | 0.5346 | 0.5291 | -1.393 | -0.3689 | 1.252 | 0.3681 | 0.9383 | 0.2484 | -0.6452 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/27C/3.30V | MISSING |
| fs_mimss/27C/3.63V | MISSING |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | MISSING |
| fs_mimss/125C/3.63V | MISSING |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | MISSING |
| sf/27C/2.97V | 0.9717 | 2.279 | 1.042 | 2.33 | 1.475 | 1.908 | 1.477 | 1.908 | 1.312 | 1.315 | 0.4987 | 0.4994 | -1.358 | -0.3577 | 1.237 | 0.359 | 0.9146 | 0.2417 | -0.646 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | MISSING |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | MISSING |
| sf_mimff/-40C/2.97V | MISSING |
| sf_mimff/-40C/3.30V | MISSING |
| sf_mimff/-40C/3.63V | MISSING |
| sf_mimff/27C/2.97V | 0.98 | 2.272 | 1.052 | 2.322 | 1.48 | 1.909 | 1.481 | 1.909 | 1.296 | 1.3 | 0.4999 | 0.5014 | -1.342 | -0.3484 | 1.219 | 0.35 | 0.9039 | 0.2357 | -0.646 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/27C/3.30V | MISSING |
| sf_mimff/27C/3.63V | MISSING |
| sf_mimff/125C/2.97V | MISSING |
| sf_mimff/125C/3.30V | MISSING |
| sf_mimff/125C/3.63V | MISSING |
| sf_mimss/-40C/2.97V | MISSING |
| sf_mimss/-40C/3.30V | MISSING |
| sf_mimss/-40C/3.63V | MISSING |
| sf_mimss/27C/2.97V | MISSING |
| sf_mimss/27C/3.30V | MISSING |
| sf_mimss/27C/3.63V | MISSING |
| sf_mimss/125C/2.97V | MISSING |
| sf_mimss/125C/3.30V | MISSING |
| sf_mimss/125C/3.63V | MISSING |

## Run problems

- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.3)
- missing point ('typical', -40, 3.63)
- missing point ('typical', 27, 2.97)
- missing point ('typical', 27, 3.3)
- missing point ('typical', 27, 3.63)
- missing point ('typical', 125, 2.97)
- missing point ('typical', 125, 3.3)
- missing point ('typical', 125, 3.63)
- missing point ('typical_mimff', -40, 2.97)
- missing point ('typical_mimff', -40, 3.3)
- missing point ('typical_mimff', -40, 3.63)
- missing point ('typical_mimff', 27, 2.97)
- missing point ('typical_mimff', 27, 3.3)
- missing point ('typical_mimff', 27, 3.63)
- missing point ('typical_mimff', 125, 2.97)
- missing point ('typical_mimff', 125, 3.3)
- missing point ('typical_mimff', 125, 3.63)
- missing point ('typical_mimss', -40, 2.97)
- missing point ('typical_mimss', -40, 3.3)
- missing point ('typical_mimss', -40, 3.63)
- missing point ('typical_mimss', 27, 2.97)
- missing point ('typical_mimss', 27, 3.3)
- missing point ('typical_mimss', 27, 3.63)
- missing point ('typical_mimss', 125, 2.97)
- missing point ('typical_mimss', 125, 3.3)
- missing point ('typical_mimss', 125, 3.63)
- missing point ('ff', -40, 2.97)
- missing point ('ff', -40, 3.3)
- missing point ('ff', -40, 3.63)
- missing point ('ff', 27, 2.97)
- missing point ('ff', 27, 3.3)
- missing point ('ff', 27, 3.63)
- missing point ('ff', 125, 2.97)
- missing point ('ff', 125, 3.3)
- missing point ('ff', 125, 3.63)
- missing point ('ff_mimff', -40, 2.97)
- missing point ('ff_mimff', -40, 3.3)
- missing point ('ff_mimff', -40, 3.63)
- missing point ('ff_mimff', 27, 2.97)
- missing point ('ff_mimff', 27, 3.3)
- missing point ('ff_mimff', 27, 3.63)
- missing point ('ff_mimff', 125, 2.97)
- missing point ('ff_mimff', 125, 3.3)
- missing point ('ff_mimff', 125, 3.63)
- missing point ('ff_mimss', -40, 2.97)
- missing point ('ff_mimss', -40, 3.3)
- missing point ('ff_mimss', -40, 3.63)
- missing point ('ff_mimss', 27, 2.97)
- missing point ('ff_mimss', 27, 3.3)
- missing point ('ff_mimss', 27, 3.63)
- missing point ('ff_mimss', 125, 2.97)
- missing point ('ff_mimss', 125, 3.3)
- missing point ('ff_mimss', 125, 3.63)
- missing point ('ss', -40, 2.97)
- missing point ('ss', -40, 3.3)
- missing point ('ss', -40, 3.63)
- missing point ('ss', 27, 2.97)
- missing point ('ss', 27, 3.3)
- missing point ('ss', 27, 3.63)
- missing point ('ss', 125, 2.97)
- missing point ('ss', 125, 3.3)
- missing point ('ss', 125, 3.63)
- missing point ('ss_mimff', -40, 2.97)
- missing point ('ss_mimff', -40, 3.3)
- missing point ('ss_mimff', -40, 3.63)
- missing point ('ss_mimff', 27, 3.3)
- missing point ('ss_mimff', 27, 3.63)
- missing point ('ss_mimff', 125, 2.97)
- missing point ('ss_mimff', 125, 3.3)
- missing point ('ss_mimff', 125, 3.63)
- missing point ('ss_mimss', -40, 2.97)
- missing point ('ss_mimss', -40, 3.3)
- missing point ('ss_mimss', -40, 3.63)
- missing point ('ss_mimss', 27, 3.3)
- missing point ('ss_mimss', 27, 3.63)
- missing point ('ss_mimss', 125, 2.97)
- missing point ('ss_mimss', 125, 3.3)
- missing point ('ss_mimss', 125, 3.63)
- missing point ('fs', -40, 2.97)
- missing point ('fs', -40, 3.3)
- missing point ('fs', -40, 3.63)
- missing point ('fs', 27, 3.3)
- missing point ('fs', 27, 3.63)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.3)
- missing point ('fs', 125, 3.63)
- missing point ('fs_mimff', -40, 2.97)
- missing point ('fs_mimff', -40, 3.3)
- missing point ('fs_mimff', -40, 3.63)
- missing point ('fs_mimff', 27, 3.3)
- missing point ('fs_mimff', 27, 3.63)
- missing point ('fs_mimff', 125, 2.97)
- missing point ('fs_mimff', 125, 3.3)
- missing point ('fs_mimff', 125, 3.63)
- missing point ('fs_mimss', -40, 2.97)
- missing point ('fs_mimss', -40, 3.3)
- missing point ('fs_mimss', -40, 3.63)
- missing point ('fs_mimss', 27, 3.3)
- missing point ('fs_mimss', 27, 3.63)
- missing point ('fs_mimss', 125, 2.97)
- missing point ('fs_mimss', 125, 3.3)
- missing point ('fs_mimss', 125, 3.63)
- missing point ('sf', -40, 2.97)
- missing point ('sf', -40, 3.3)
- missing point ('sf', -40, 3.63)
- missing point ('sf', 27, 3.3)
- missing point ('sf', 27, 3.63)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.3)
- missing point ('sf', 125, 3.63)
- missing point ('sf_mimff', -40, 2.97)
- missing point ('sf_mimff', -40, 3.3)
- missing point ('sf_mimff', -40, 3.63)
- missing point ('sf_mimff', 27, 3.3)
- missing point ('sf_mimff', 27, 3.63)
- missing point ('sf_mimff', 125, 2.97)
- missing point ('sf_mimff', 125, 3.3)
- missing point ('sf_mimff', 125, 3.63)
- missing point ('sf_mimss', -40, 2.97)
- missing point ('sf_mimss', -40, 3.3)
- missing point ('sf_mimss', -40, 3.63)
- missing point ('sf_mimss', 27, 2.97)
- missing point ('sf_mimss', 27, 3.3)
- missing point ('sf_mimss', 27, 3.63)
- missing point ('sf_mimss', 125, 2.97)
- missing point ('sf_mimss', 125, 3.3)
- missing point ('sf_mimss', 125, 3.63)
