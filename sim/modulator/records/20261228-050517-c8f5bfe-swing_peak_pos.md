# swing_peak_pos PVT x MIM record 20261228-050517-c8f5bfe-swing_peak_pos

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the positive peak (+1.6 V differential, phase 90 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 23 without, 0 with, 112 unmeasured or incomplete
- **Verdict**: FAIL (23/135 points graded, 22 incomplete, 23 with a missed limit, 112 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.15.dev36+gd15afcccff04`
- **Batch jobs**: `klt-sim-1533e214fa34`, `klt-sim-c10a73017d76`, `klt-sim-77c1a7ef9c4b` (3 shards)
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_pos.spice` sha256 `a6bda250b5c88defae5bdaec8df22d3c967c9e76825943e46b4e68be2a690f94`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_pos.request.json` sha256 `f7c7903bcec7d2893285c1da80889ae1c816e9ce270d90d93206715340fa4bc3`; run request `sim/modulator/testbench/swing_peak_pos_3v30.request.json` sha256 `7c94e375d4683ea8f95085dd6f1e73c0f86befc52624c09a49c6990c141a75e8` (batch and corners differ only)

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
| x1p_min_v | V | 0.9332 (ff_mimss/-40C/3.30V) | 0.9897 (ss/125C/3.30V) |
| x1p_max_v | V | 2.27 (ss_mimff/125C/3.30V) | 2.33 (ff_mimss/-40C/3.30V) |
| x1n_min_v | V | 1.022 (ff_mimss/-40C/3.30V) | 1.076 (sf_mimff/125C/3.30V) |
| x1n_max_v | V | 2.317 (ss/125C/3.30V) | 2.38 (ff_mimss/-40C/3.30V) |
| x2p_min_v | V | 1.453 (ff_mimss/-40C/3.30V) | 1.481 (ss/125C/3.30V) |
| x2p_max_v | V | 1.88 (ss/-40C/3.30V) | 1.975 (ff_mimff/125C/3.30V) |
| x2n_min_v | V | 1.468 (typical_mimss/-40C/3.30V) | 1.496 (sf_mimff/125C/3.30V) |
| x2n_max_v | V | 1.881 (ss/-40C/3.30V) | 1.973 (ff_mimff/125C/3.30V) |
| x1p_range_frac |  | 0.8524 (typical_mimff/-40C/3.30V) | 1.047 (fs_mimss/125C/3.30V) |
| x1n_range_frac |  | 0.8535 (ss/-40C/3.30V) | 1.062 (fs_mimss/125C/3.30V) |
| x2p_range_frac |  | 0.2861 (ss/-40C/3.30V) | 0.465 (ff_mimff/125C/3.30V) |
| x2n_range_frac |  | 0.2878 (ss/-40C/3.30V) | 0.4614 (ff_mimff/125C/3.30V) |
| x1_min_v | V | -1.447 (ff_mimss/-40C/3.30V) | -1.327 (ss/125C/3.30V) |
| x2_min_v | V | -0.3863 (ff_mimss/-40C/3.30V) | -0.3414 (ss_mimff/125C/3.30V) |
| x1_max_v | V | 1.198 (ss_mimff/125C/3.30V) | 1.308 (ff_mimss/-40C/3.30V) |
| x2_max_v | V | 0.3408 (ss_mimff/125C/3.30V) | 0.3872 (ff_mimss/-40C/3.30V) |
| x1_vdd_frac |  | 0.8042 (ss/125C/3.30V) | 0.8767 (ff_mimss/-40C/3.30V) |
| x2_vdd_frac |  | 0.2069 (ss_mimff/125C/3.30V) | 0.2347 (ff_mimss/-40C/3.30V) |
| idd_avg | mA | -0.6569 (ff_mimff/125C/3.30V) | -0.6433 (ss/-40C/3.30V) |
| capture_end_s | ms | 4.01 (ff/-40C/3.30V) | 4.01 (typical_mimss/125C/3.30V) |
| decision_error_flag |  | 0 (ff/-40C/3.30V) | 0 (typical_mimss/125C/3.30V) |
| decision_error_max_abs_x2_v | mV | 0 (ff/-40C/3.30V) | 0 (typical_mimss/125C/3.30V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | 0.9432 | 2.301 | 1.029 | 2.362 | 1.462 | 1.908 | 1.473 | 1.904 | 0.8755 | 0.8823 | 0.319 | 0.3146 | -1.419 | -0.366 | 1.272 | 0.3652 | 0.86 | 0.2218 | -0.6488 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical/-40C/3.63V | MISSING |
| typical/27C/2.97V | MISSING |
| typical/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical/27C/3.63V | MISSING |
| typical/125C/2.97V | MISSING |
| typical/125C/3.30V | 0.9684 | 2.3 | 1.066 | 2.349 | 1.464 | 1.941 | 1.489 | 1.938 | 1.007 | 1.033 | 0.4294 | 0.425 | -1.381 | -0.3645 | 1.234 | 0.3661 | 0.8369 | 0.2219 | -0.6518 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical/125C/3.63V | MISSING |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | 0.9619 | 2.294 | 1.038 | 2.341 | 1.472 | 1.91 | 1.477 | 1.907 | 0.8524 | 0.8566 | 0.3218 | 0.318 | -1.38 | -0.3584 | 1.256 | 0.3571 | 0.8361 | 0.2172 | -0.6488 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimff/-40C/3.63V | MISSING |
| typical_mimff/27C/2.97V | MISSING |
| typical_mimff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/27C/3.63V | MISSING |
| typical_mimff/125C/2.97V | MISSING |
| typical_mimff/125C/3.30V | 0.9863 | 2.293 | 1.076 | 2.328 | 1.48 | 1.942 | 1.495 | 1.941 | 0.9805 | 1.001 | 0.4319 | 0.4301 | -1.341 | -0.3535 | 1.218 | 0.3547 | 0.8129 | 0.215 | -0.6518 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimff/125C/3.63V | MISSING |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | 0.9484 | 2.305 | 1.023 | 2.354 | 1.467 | 1.905 | 1.468 | 1.904 | 0.8691 | 0.8722 | 0.3155 | 0.3143 | -1.406 | -0.3763 | 1.282 | 0.3771 | 0.852 | 0.2286 | -0.6488 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimss/-40C/3.63V | MISSING |
| typical_mimss/27C/2.97V | MISSING |
| typical_mimss/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/27C/3.63V | MISSING |
| typical_mimss/125C/2.97V | MISSING |
| typical_mimss/125C/3.30V | 0.9616 | 2.306 | 1.056 | 2.355 | 1.461 | 1.938 | 1.486 | 1.938 | 1.017 | 1.041 | 0.4256 | 0.4262 | -1.393 | -0.3722 | 1.251 | 0.3721 | 0.8444 | 0.2256 | -0.6518 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimss/125C/3.63V | MISSING |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | 0.9496 | 2.326 | 1.03 | 2.36 | 1.466 | 1.933 | 1.477 | 1.936 | 0.8668 | 0.8787 | 0.3501 | 0.354 | -1.41 | -0.3782 | 1.296 | 0.3788 | 0.8548 | 0.2296 | -0.6547 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff/-40C/3.63V | MISSING |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/27C/3.63V | MISSING |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | 0.9603 | 2.324 | 1.064 | 2.364 | 1.462 | 1.971 | 1.487 | 1.972 | 0.9866 | 1.021 | 0.4592 | 0.4601 | -1.403 | -0.373 | 1.26 | 0.3715 | 0.8506 | 0.2261 | -0.6569 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff/125C/3.63V | MISSING |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | 0.9474 | 2.321 | 1.039 | 2.368 | 1.462 | 1.938 | 1.483 | 1.94 | 0.8696 | 0.8892 | 0.3569 | 0.3587 | -1.421 | -0.3684 | 1.282 | 0.3687 | 0.8613 | 0.2235 | -0.6547 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimff/-40C/3.63V | MISSING |
| ff_mimff/27C/2.97V | MISSING |
| ff_mimff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/27C/3.63V | MISSING |
| ff_mimff/125C/2.97V | MISSING |
| ff_mimff/125C/3.30V | 0.9689 | 2.322 | 1.072 | 2.357 | 1.467 | 1.975 | 1.49 | 1.973 | 0.9743 | 1.012 | 0.465 | 0.4614 | -1.388 | -0.3614 | 1.25 | 0.3627 | 0.8415 | 0.2198 | -0.6569 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimff/125C/3.63V | MISSING |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | 0.9332 | 2.33 | 1.022 | 2.38 | 1.453 | 1.934 | 1.472 | 1.934 | 0.8871 | 0.9031 | 0.3518 | 0.3516 | -1.447 | -0.3863 | 1.308 | 0.3872 | 0.8767 | 0.2347 | -0.6547 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimss/-40C/3.63V | MISSING |
| ff_mimss/27C/2.97V | MISSING |
| ff_mimss/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/27C/3.63V | MISSING |
| ff_mimss/125C/2.97V | MISSING |
| ff_mimss/125C/3.30V | 0.9624 | 2.327 | 1.057 | 2.353 | 1.47 | 1.967 | 1.49 | 1.966 | 0.9835 | 1.006 | 0.4534 | 0.4519 | -1.391 | -0.3819 | 1.271 | 0.3825 | 0.8428 | 0.2318 | -0.6569 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimss/125C/3.63V | MISSING |
| ss/-40C/2.97V | MISSING |
| ss/-40C/3.30V | 0.9613 | 2.28 | 1.027 | 2.335 | 1.469 | 1.88 | 1.47 | 1.881 | 0.8583 | 0.8535 | 0.2861 | 0.2878 | -1.374 | -0.3591 | 1.253 | 0.3578 | 0.8324 | 0.2177 | -0.6433 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss/-40C/3.63V | MISSING |
| ss/27C/2.97V | MISSING |
| ss/27C/3.30V | 0.9742 | 2.274 | 1.044 | 2.326 | 1.474 | 1.889 | 1.476 | 1.892 | 0.8877 | 0.8876 | 0.3137 | 0.3181 | -1.351 | -0.3543 | 1.23 | 0.356 | 0.819 | 0.2157 | -0.6448 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss/27C/3.63V | MISSING |
| ss/125C/2.97V | MISSING |
| ss/125C/3.30V | 0.9897 | 2.272 | 1.068 | 2.317 | 1.481 | 1.916 | 1.49 | 1.912 | 1.011 | 1.02 | 0.4075 | 0.401 | -1.327 | -0.3483 | 1.204 | 0.3486 | 0.8042 | 0.2113 | -0.647 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss/125C/3.63V | MISSING |
| ss_mimff/-40C/2.97V | MISSING |
| ss_mimff/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimff/-40C/3.63V | MISSING |
| ss_mimff/27C/2.97V | MISSING |
| ss_mimff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimff/27C/3.63V | MISSING |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | 0.9872 | 2.27 | 1.073 | 2.323 | 1.476 | 1.917 | 1.493 | 1.919 | 1.014 | 1.03 | 0.4088 | 0.4115 | -1.336 | -0.3414 | 1.198 | 0.3408 | 0.8097 | 0.2069 | -0.647 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/125C/3.63V | MISSING |
| ss_mimss/-40C/2.97V | MISSING |
| ss_mimss/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimss/-40C/3.63V | MISSING |
| ss_mimss/27C/2.97V | MISSING |
| ss_mimss/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimss/27C/3.63V | MISSING |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | 0.983 | 2.28 | 1.059 | 2.323 | 1.478 | 1.912 | 1.486 | 1.912 | 1.021 | 1.029 | 0.4014 | 0.4016 | -1.34 | -0.356 | 1.222 | 0.3554 | 0.8119 | 0.2158 | -0.647 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/125C/3.63V | MISSING |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs/-40C/3.63V | MISSING |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs/27C/3.63V | MISSING |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | 0.9641 | 2.297 | 1.057 | 2.347 | 1.462 | 1.94 | 1.483 | 1.94 | 1.036 | 1.053 | 0.4388 | 0.4389 | -1.383 | -0.3649 | 1.24 | 0.3657 | 0.8383 | 0.2217 | -0.6515 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/125C/3.63V | MISSING |
| fs_mimff/-40C/2.97V | MISSING |
| fs_mimff/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimff/-40C/3.63V | MISSING |
| fs_mimff/27C/2.97V | MISSING |
| fs_mimff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimff/27C/3.63V | MISSING |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | 0.9826 | 2.291 | 1.066 | 2.326 | 1.477 | 1.941 | 1.489 | 1.943 | 1.008 | 1.021 | 0.4399 | 0.4429 | -1.343 | -0.3549 | 1.225 | 0.3555 | 0.8139 | 0.2155 | -0.6515 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/125C/3.63V | MISSING |
| fs_mimss/-40C/2.97V | MISSING |
| fs_mimss/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimss/-40C/3.63V | MISSING |
| fs_mimss/27C/2.97V | MISSING |
| fs_mimss/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimss/27C/3.63V | MISSING |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | 0.9572 | 2.298 | 1.052 | 2.353 | 1.458 | 1.94 | 1.48 | 1.936 | 1.047 | 1.062 | 0.4376 | 0.4326 | -1.396 | -0.3727 | 1.246 | 0.3718 | 0.8459 | 0.2259 | -0.6515 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/125C/3.63V | MISSING |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf/-40C/3.63V | MISSING |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf/27C/3.63V | MISSING |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | 0.9699 | 2.299 | 1.067 | 2.351 | 1.465 | 1.943 | 1.491 | 1.941 | 0.9871 | 1.017 | 0.4251 | 0.423 | -1.381 | -0.3659 | 1.232 | 0.3651 | 0.8369 | 0.2217 | -0.6522 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/125C/3.63V | MISSING |
| sf_mimff/-40C/2.97V | MISSING |
| sf_mimff/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimff/-40C/3.63V | MISSING |
| sf_mimff/27C/2.97V | MISSING |
| sf_mimff/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimff/27C/3.63V | MISSING |
| sf_mimff/125C/2.97V | MISSING |
| sf_mimff/125C/3.30V | 0.9784 | 2.293 | 1.076 | 2.343 | 1.47 | 1.945 | 1.496 | 1.942 | 0.9747 | 1.006 | 0.4288 | 0.4242 | -1.365 | -0.3557 | 1.216 | 0.3558 | 0.8273 | 0.2156 | -0.6522 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/125C/3.63V | MISSING |
| sf_mimss/-40C/2.97V | MISSING |
| sf_mimss/-40C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimss/-40C/3.63V | MISSING |
| sf_mimss/27C/2.97V | MISSING |
| sf_mimss/27C/3.30V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimss/27C/3.63V | MISSING |
| sf_mimss/125C/2.97V | MISSING |
| sf_mimss/125C/3.30V | 0.973 | 2.304 | 1.059 | 2.342 | 1.472 | 1.94 | 1.488 | 1.937 | 0.9826 | 1.004 | 0.421 | 0.4168 | -1.369 | -0.3722 | 1.245 | 0.3722 | 0.8295 | 0.2256 | -0.6522 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimss/125C/3.63V | MISSING |

## Run problems

- ss_mimff/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimss/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimff/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimss/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimff/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimss/3.300V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimss/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimss/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimss/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimss/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimff/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimss/3.300V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.63)
- missing point ('typical', 27, 2.97)
- missing point ('typical', 27, 3.63)
- missing point ('typical', 125, 2.97)
- missing point ('typical', 125, 3.63)
- missing point ('typical_mimff', -40, 2.97)
- missing point ('typical_mimff', -40, 3.63)
- missing point ('typical_mimff', 27, 2.97)
- missing point ('typical_mimff', 27, 3.63)
- missing point ('typical_mimff', 125, 2.97)
- missing point ('typical_mimff', 125, 3.63)
- missing point ('typical_mimss', -40, 2.97)
- missing point ('typical_mimss', -40, 3.63)
- missing point ('typical_mimss', 27, 2.97)
- missing point ('typical_mimss', 27, 3.63)
- missing point ('typical_mimss', 125, 2.97)
- missing point ('typical_mimss', 125, 3.63)
- missing point ('ff', -40, 2.97)
- missing point ('ff', -40, 3.63)
- missing point ('ff', 27, 2.97)
- missing point ('ff', 27, 3.63)
- missing point ('ff', 125, 2.97)
- missing point ('ff', 125, 3.63)
- missing point ('ff_mimff', -40, 2.97)
- missing point ('ff_mimff', -40, 3.63)
- missing point ('ff_mimff', 27, 2.97)
- missing point ('ff_mimff', 27, 3.63)
- missing point ('ff_mimff', 125, 2.97)
- missing point ('ff_mimff', 125, 3.63)
- missing point ('ff_mimss', -40, 2.97)
- missing point ('ff_mimss', -40, 3.63)
- missing point ('ff_mimss', 27, 2.97)
- missing point ('ff_mimss', 27, 3.63)
- missing point ('ff_mimss', 125, 2.97)
- missing point ('ff_mimss', 125, 3.63)
- missing point ('ss', -40, 2.97)
- missing point ('ss', -40, 3.63)
- missing point ('ss', 27, 2.97)
- missing point ('ss', 27, 3.63)
- missing point ('ss', 125, 2.97)
- missing point ('ss', 125, 3.63)
- missing point ('ss_mimff', -40, 2.97)
- missing point ('ss_mimff', -40, 3.63)
- missing point ('ss_mimff', 27, 2.97)
- missing point ('ss_mimff', 27, 3.63)
- missing point ('ss_mimff', 125, 2.97)
- missing point ('ss_mimff', 125, 3.63)
- missing point ('ss_mimss', -40, 2.97)
- missing point ('ss_mimss', -40, 3.63)
- missing point ('ss_mimss', 27, 2.97)
- missing point ('ss_mimss', 27, 3.63)
- missing point ('ss_mimss', 125, 2.97)
- missing point ('ss_mimss', 125, 3.63)
- missing point ('fs', -40, 2.97)
- missing point ('fs', -40, 3.63)
- missing point ('fs', 27, 2.97)
- missing point ('fs', 27, 3.63)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.63)
- missing point ('fs_mimff', -40, 2.97)
- missing point ('fs_mimff', -40, 3.63)
- missing point ('fs_mimff', 27, 2.97)
- missing point ('fs_mimff', 27, 3.63)
- missing point ('fs_mimff', 125, 2.97)
- missing point ('fs_mimff', 125, 3.63)
- missing point ('fs_mimss', -40, 2.97)
- missing point ('fs_mimss', -40, 3.63)
- missing point ('fs_mimss', 27, 2.97)
- missing point ('fs_mimss', 27, 3.63)
- missing point ('fs_mimss', 125, 2.97)
- missing point ('fs_mimss', 125, 3.63)
- missing point ('sf', -40, 2.97)
- missing point ('sf', -40, 3.63)
- missing point ('sf', 27, 2.97)
- missing point ('sf', 27, 3.63)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.63)
- missing point ('sf_mimff', -40, 2.97)
- missing point ('sf_mimff', -40, 3.63)
- missing point ('sf_mimff', 27, 2.97)
- missing point ('sf_mimff', 27, 3.63)
- missing point ('sf_mimff', 125, 2.97)
- missing point ('sf_mimff', 125, 3.63)
- missing point ('sf_mimss', -40, 2.97)
- missing point ('sf_mimss', -40, 3.63)
- missing point ('sf_mimss', 27, 2.97)
- missing point ('sf_mimss', 27, 3.63)
- missing point ('sf_mimss', 125, 2.97)
- missing point ('sf_mimss', 125, 3.63)
