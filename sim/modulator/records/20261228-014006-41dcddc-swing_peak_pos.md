# swing_peak_pos PVT x MIM record 20261228-014006-41dcddc-swing_peak_pos

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the positive peak (+1.6 V differential, phase 90 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 8 without, 0 with, 127 unmeasured or incomplete
- **Verdict**: FAIL (8/135 points, 8 with a missed limit, 127 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.14.dev1513+gb59cebbb0021`
- **Batch job**: `klt-sim-cfa07003e968`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_pos.spice` sha256 `a6bda250b5c88defae5bdaec8df22d3c967c9e76825943e46b4e68be2a690f94`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_pos.request.json` sha256 `f7c7903bcec7d2893285c1da80889ae1c816e9ce270d90d93206715340fa4bc3`; run request `sim/modulator/testbench/swing_peak_pos_2v97_125c_b.request.json` sha256 `f602473c982e11855dc2d293b6b2018a1e490c32e3346b4a2467a6350b5a6a48` (batch and corners differ only)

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
| x1p_min_v | V | 0.9604 (ss/-40C/2.97V) | 0.9783 (typical_mimff/125C/2.97V) |
| x1p_max_v | V | 2.257 (ss/-40C/2.97V) | 2.297 (ff_mimss/125C/2.97V) |
| x1n_min_v | V | 1.034 (ss/-40C/2.97V) | 1.07 (typical_mimff/125C/2.97V) |
| x1n_max_v | V | 2.309 (typical_mimff/125C/2.97V) | 2.331 (ss/-40C/2.97V) |
| x2p_min_v | V | 1.466 (typical_mimss/125C/2.97V) | 1.477 (ff/125C/2.97V) |
| x2p_max_v | V | 1.868 (ss/-40C/2.97V) | 1.963 (ff_mimff/125C/2.97V) |
| x2n_min_v | V | 1.473 (ss/-40C/2.97V) | 1.494 (ff_mimff/125C/2.97V) |
| x2n_max_v | V | 1.868 (ss/-40C/2.97V) | 1.963 (ff_mimff/125C/2.97V) |
| x1p_range_frac |  | 1.207 (ss/-40C/2.97V) | 1.804 (typical_mimss/125C/2.97V) |
| x1n_range_frac |  | 1.192 (ss/-40C/2.97V) | 1.763 (typical_mimss/125C/2.97V) |
| x2p_range_frac |  | 0.3819 (ss/-40C/2.97V) | 0.7742 (ff_mimff/125C/2.97V) |
| x2n_range_frac |  | 0.3807 (ss/-40C/2.97V) | 0.7728 (ff_mimff/125C/2.97V) |
| x1_min_v | V | -1.371 (ss/-40C/2.97V) | -1.33 (typical_mimff/125C/2.97V) |
| x2_min_v | V | -0.3758 (ff_mimss/125C/2.97V) | -0.3386 (ss/-40C/2.97V) |
| x1_max_v | V | 1.19 (typical_mimff/125C/2.97V) | 1.249 (ff_mimss/125C/2.97V) |
| x2_max_v | V | 0.3359 (ss/-40C/2.97V) | 0.3758 (ff_mimss/125C/2.97V) |
| x1_vdd_frac |  | 0.8959 (typical_mimff/125C/2.97V) | 0.9231 (ss/-40C/2.97V) |
| x2_vdd_frac |  | 0.228 (ss/-40C/2.97V) | 0.2531 (ff_mimss/125C/2.97V) |
| idd_avg | mA | -0.6531 (ff_mimff/125C/2.97V) | -0.6385 (ss/-40C/2.97V) |
| capture_end_s | ms | 4.01 (ff/125C/2.97V) | 4.01 (typical_mimss/125C/2.97V) |
| decision_error_flag |  | 0 (ff/125C/2.97V) | 0 (typical_mimss/125C/2.97V) |
| decision_error_max_abs_x2_v | mV | 0 (ff/125C/2.97V) | 0 (typical_mimss/125C/2.97V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | MISSING |
| typical/-40C/3.63V | MISSING |
| typical/27C/2.97V | MISSING |
| typical/27C/3.30V | MISSING |
| typical/27C/3.63V | MISSING |
| typical/125C/2.97V | 0.9701 | 2.265 | 1.063 | 2.315 | 1.469 | 1.929 | 1.487 | 1.926 | 1.786 | 1.748 | 0.734 | 0.7252 | -1.345 | -0.3541 | 1.202 | 0.353 | 0.9058 | 0.2385 | -0.648 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| typical/125C/3.30V | MISSING |
| typical/125C/3.63V | MISSING |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | MISSING |
| typical_mimff/-40C/3.63V | MISSING |
| typical_mimff/27C/2.97V | MISSING |
| typical_mimff/27C/3.30V | MISSING |
| typical_mimff/27C/3.63V | MISSING |
| typical_mimff/125C/2.97V | 0.9783 | 2.26 | 1.07 | 2.309 | 1.473 | 1.932 | 1.49 | 1.93 | 1.765 | 1.731 | 0.7399 | 0.7366 | -1.33 | -0.346 | 1.19 | 0.3475 | 0.8959 | 0.234 | -0.648 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| typical_mimff/125C/3.30V | MISSING |
| typical_mimff/125C/3.63V | MISSING |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | MISSING |
| typical_mimss/-40C/3.63V | MISSING |
| typical_mimss/27C/2.97V | MISSING |
| typical_mimss/27C/3.30V | MISSING |
| typical_mimss/27C/3.63V | MISSING |
| typical_mimss/125C/2.97V | 0.9636 | 2.271 | 1.055 | 2.321 | 1.466 | 1.927 | 1.483 | 1.925 | 1.804 | 1.763 | 0.7288 | 0.7235 | -1.357 | -0.3616 | 1.216 | 0.3615 | 0.9139 | 0.2435 | -0.648 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| typical_mimss/125C/3.30V | MISSING |
| typical_mimss/125C/3.63V | MISSING |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | MISSING |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | MISSING |
| ff/125C/2.97V | 0.9704 | 2.292 | 1.057 | 2.32 | 1.477 | 1.957 | 1.492 | 1.961 | 1.68 | 1.657 | 0.7601 | 0.7682 | -1.35 | -0.3678 | 1.236 | 0.3663 | 0.9091 | 0.2477 | -0.6531 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | MISSING |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | MISSING |
| ff_mimff/-40C/3.63V | MISSING |
| ff_mimff/27C/2.97V | MISSING |
| ff_mimff/27C/3.30V | MISSING |
| ff_mimff/27C/3.63V | MISSING |
| ff_mimff/125C/2.97V | 0.9689 | 2.289 | 1.064 | 2.327 | 1.47 | 1.963 | 1.494 | 1.963 | 1.684 | 1.673 | 0.7742 | 0.7728 | -1.358 | -0.3545 | 1.225 | 0.3548 | 0.9145 | 0.2389 | -0.6531 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| ff_mimff/125C/3.30V | MISSING |
| ff_mimff/125C/3.63V | MISSING |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | MISSING |
| ff_mimss/-40C/3.63V | MISSING |
| ff_mimss/27C/2.97V | MISSING |
| ff_mimss/27C/3.30V | MISSING |
| ff_mimss/27C/3.63V | MISSING |
| ff_mimss/125C/2.97V | 0.9633 | 2.297 | 1.049 | 2.326 | 1.472 | 1.959 | 1.486 | 1.958 | 1.697 | 1.672 | 0.7628 | 0.7612 | -1.363 | -0.3758 | 1.249 | 0.3758 | 0.9178 | 0.2531 | -0.6531 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x2n_range_frac, x1_vdd_frac |  |
| ff_mimss/125C/3.30V | MISSING |
| ff_mimss/125C/3.63V | MISSING |
| ss/-40C/2.97V | 0.9604 | 2.257 | 1.034 | 2.331 | 1.472 | 1.868 | 1.473 | 1.868 | 1.207 | 1.192 | 0.3819 | 0.3807 | -1.371 | -0.3386 | 1.224 | 0.3359 | 0.9231 | 0.228 | -0.6385 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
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
| ss_mimff/27C/2.97V | MISSING |
| ss_mimff/27C/3.30V | MISSING |
| ss_mimff/27C/3.63V | MISSING |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | MISSING |
| ss_mimff/125C/3.63V | MISSING |
| ss_mimss/-40C/2.97V | MISSING |
| ss_mimss/-40C/3.30V | MISSING |
| ss_mimss/-40C/3.63V | MISSING |
| ss_mimss/27C/2.97V | MISSING |
| ss_mimss/27C/3.30V | MISSING |
| ss_mimss/27C/3.63V | MISSING |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | MISSING |
| ss_mimss/125C/3.63V | MISSING |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | MISSING |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | MISSING |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | MISSING |
| fs_mimff/-40C/2.97V | MISSING |
| fs_mimff/-40C/3.30V | MISSING |
| fs_mimff/-40C/3.63V | MISSING |
| fs_mimff/27C/2.97V | MISSING |
| fs_mimff/27C/3.30V | MISSING |
| fs_mimff/27C/3.63V | MISSING |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | MISSING |
| fs_mimff/125C/3.63V | MISSING |
| fs_mimss/-40C/2.97V | MISSING |
| fs_mimss/-40C/3.30V | MISSING |
| fs_mimss/-40C/3.63V | MISSING |
| fs_mimss/27C/2.97V | MISSING |
| fs_mimss/27C/3.30V | MISSING |
| fs_mimss/27C/3.63V | MISSING |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | MISSING |
| fs_mimss/125C/3.63V | MISSING |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | MISSING |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | MISSING |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | MISSING |
| sf_mimff/-40C/2.97V | MISSING |
| sf_mimff/-40C/3.30V | MISSING |
| sf_mimff/-40C/3.63V | MISSING |
| sf_mimff/27C/2.97V | MISSING |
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
| sf_mimss/125C/2.97V | 0.9758 | 2.275 | 1.053 | 2.314 | 1.475 | 1.93 | 1.485 | 1.927 | 1.698 | 1.672 | 0.7046 | 0.6983 | -1.338 | -0.3609 | 1.222 | 0.3603 | 0.9011 | 0.243 | -0.6484 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x2p_range_frac, x1_vdd_frac |  |
| sf_mimss/125C/3.30V | MISSING |
| sf_mimss/125C/3.63V | MISSING |

## Run problems

- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.3)
- missing point ('typical', -40, 3.63)
- missing point ('typical', 27, 2.97)
- missing point ('typical', 27, 3.3)
- missing point ('typical', 27, 3.63)
- missing point ('typical', 125, 3.3)
- missing point ('typical', 125, 3.63)
- missing point ('typical_mimff', -40, 2.97)
- missing point ('typical_mimff', -40, 3.3)
- missing point ('typical_mimff', -40, 3.63)
- missing point ('typical_mimff', 27, 2.97)
- missing point ('typical_mimff', 27, 3.3)
- missing point ('typical_mimff', 27, 3.63)
- missing point ('typical_mimff', 125, 3.3)
- missing point ('typical_mimff', 125, 3.63)
- missing point ('typical_mimss', -40, 2.97)
- missing point ('typical_mimss', -40, 3.3)
- missing point ('typical_mimss', -40, 3.63)
- missing point ('typical_mimss', 27, 2.97)
- missing point ('typical_mimss', 27, 3.3)
- missing point ('typical_mimss', 27, 3.63)
- missing point ('typical_mimss', 125, 3.3)
- missing point ('typical_mimss', 125, 3.63)
- missing point ('ff', -40, 2.97)
- missing point ('ff', -40, 3.3)
- missing point ('ff', -40, 3.63)
- missing point ('ff', 27, 2.97)
- missing point ('ff', 27, 3.3)
- missing point ('ff', 27, 3.63)
- missing point ('ff', 125, 3.3)
- missing point ('ff', 125, 3.63)
- missing point ('ff_mimff', -40, 2.97)
- missing point ('ff_mimff', -40, 3.3)
- missing point ('ff_mimff', -40, 3.63)
- missing point ('ff_mimff', 27, 2.97)
- missing point ('ff_mimff', 27, 3.3)
- missing point ('ff_mimff', 27, 3.63)
- missing point ('ff_mimff', 125, 3.3)
- missing point ('ff_mimff', 125, 3.63)
- missing point ('ff_mimss', -40, 2.97)
- missing point ('ff_mimss', -40, 3.3)
- missing point ('ff_mimss', -40, 3.63)
- missing point ('ff_mimss', 27, 2.97)
- missing point ('ff_mimss', 27, 3.3)
- missing point ('ff_mimss', 27, 3.63)
- missing point ('ff_mimss', 125, 3.3)
- missing point ('ff_mimss', 125, 3.63)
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
- missing point ('ss_mimff', 27, 2.97)
- missing point ('ss_mimff', 27, 3.3)
- missing point ('ss_mimff', 27, 3.63)
- missing point ('ss_mimff', 125, 2.97)
- missing point ('ss_mimff', 125, 3.3)
- missing point ('ss_mimff', 125, 3.63)
- missing point ('ss_mimss', -40, 2.97)
- missing point ('ss_mimss', -40, 3.3)
- missing point ('ss_mimss', -40, 3.63)
- missing point ('ss_mimss', 27, 2.97)
- missing point ('ss_mimss', 27, 3.3)
- missing point ('ss_mimss', 27, 3.63)
- missing point ('ss_mimss', 125, 2.97)
- missing point ('ss_mimss', 125, 3.3)
- missing point ('ss_mimss', 125, 3.63)
- missing point ('fs', -40, 2.97)
- missing point ('fs', -40, 3.3)
- missing point ('fs', -40, 3.63)
- missing point ('fs', 27, 2.97)
- missing point ('fs', 27, 3.3)
- missing point ('fs', 27, 3.63)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.3)
- missing point ('fs', 125, 3.63)
- missing point ('fs_mimff', -40, 2.97)
- missing point ('fs_mimff', -40, 3.3)
- missing point ('fs_mimff', -40, 3.63)
- missing point ('fs_mimff', 27, 2.97)
- missing point ('fs_mimff', 27, 3.3)
- missing point ('fs_mimff', 27, 3.63)
- missing point ('fs_mimff', 125, 2.97)
- missing point ('fs_mimff', 125, 3.3)
- missing point ('fs_mimff', 125, 3.63)
- missing point ('fs_mimss', -40, 2.97)
- missing point ('fs_mimss', -40, 3.3)
- missing point ('fs_mimss', -40, 3.63)
- missing point ('fs_mimss', 27, 2.97)
- missing point ('fs_mimss', 27, 3.3)
- missing point ('fs_mimss', 27, 3.63)
- missing point ('fs_mimss', 125, 2.97)
- missing point ('fs_mimss', 125, 3.3)
- missing point ('fs_mimss', 125, 3.63)
- missing point ('sf', -40, 2.97)
- missing point ('sf', -40, 3.3)
- missing point ('sf', -40, 3.63)
- missing point ('sf', 27, 2.97)
- missing point ('sf', 27, 3.3)
- missing point ('sf', 27, 3.63)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.3)
- missing point ('sf', 125, 3.63)
- missing point ('sf_mimff', -40, 2.97)
- missing point ('sf_mimff', -40, 3.3)
- missing point ('sf_mimff', -40, 3.63)
- missing point ('sf_mimff', 27, 2.97)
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
- missing point ('sf_mimss', 125, 3.3)
- missing point ('sf_mimss', 125, 3.63)
