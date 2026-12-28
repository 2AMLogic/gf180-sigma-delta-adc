# swing_peak_pos PVT x MIM record 20261228-050525-c8f5bfe-swing_peak_pos

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the positive peak (+1.6 V differential, phase 90 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 16 without, 0 with, 119 unmeasured or incomplete
- **Verdict**: FAIL (16/135 points graded, 29 incomplete, 16 with a missed limit, 119 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.15.dev36+gd15afcccff04`
- **Batch jobs**: `klt-sim-a8055f27c51e`, `klt-sim-55c4b749fac5` (2 shards)
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_pos.spice` sha256 `a6bda250b5c88defae5bdaec8df22d3c967c9e76825943e46b4e68be2a690f94`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_pos.request.json` sha256 `f7c7903bcec7d2893285c1da80889ae1c816e9ce270d90d93206715340fa4bc3`; run request `sim/modulator/testbench/swing_peak_pos_3v63.request.json` sha256 `5634a9cac7987afc2553e211686c28e36ef356e49c552850725320b001171ee3` (batch and corners differ only)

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
| x1p_min_v | V | 0.9282 (fs_mimss/-40C/3.63V) | 0.9804 (typical_mimff/125C/3.63V) |
| x1p_max_v | V | 2.285 (ss_mimff/-40C/3.63V) | 2.344 (ff_mimss/125C/3.63V) |
| x1n_min_v | V | 1.003 (fs_mimss/-40C/3.63V) | 1.078 (ff_mimff/125C/3.63V) |
| x1n_max_v | V | 2.335 (typical_mimff/125C/3.63V) | 2.374 (fs_mimss/-40C/3.63V) |
| x2p_min_v | V | 1.453 (fs_mimss/-40C/3.63V) | 1.481 (typical_mimff/125C/3.63V) |
| x2p_max_v | V | 1.884 (ss_mimss/-40C/3.63V) | 1.987 (ff_mimff/125C/3.63V) |
| x2n_min_v | V | 1.463 (fs_mimss/-40C/3.63V) | 1.509 (ff_mimff/125C/3.63V) |
| x2n_max_v | V | 1.886 (ss/-40C/3.63V) | 1.987 (ff_mimff/125C/3.63V) |
| x1p_range_frac |  | 0.7963 (ss_mimff/-40C/3.63V) | 0.8733 (sf_mimss/125C/3.63V) |
| x1n_range_frac |  | 0.7918 (ss_mimff/-40C/3.63V) | 0.9027 (sf_mimss/125C/3.63V) |
| x2p_range_frac |  | 0.2705 (ss_mimss/-40C/3.63V) | 0.4105 (ff_mimff/125C/3.63V) |
| x2n_range_frac |  | 0.2723 (ss/-40C/3.63V) | 0.4101 (ff_mimff/125C/3.63V) |
| x1_min_v | V | -1.446 (fs_mimss/-40C/3.63V) | -1.355 (typical_mimff/125C/3.63V) |
| x2_min_v | V | -0.3862 (ff_mimss/125C/3.63V) | -0.353 (ss_mimff/-40C/3.63V) |
| x1_max_v | V | 1.233 (typical_mimff/125C/3.63V) | 1.32 (fs_mimss/-40C/3.63V) |
| x2_max_v | V | 0.3537 (ss_mimff/-40C/3.63V) | 0.3858 (fs_mimss/-40C/3.63V) |
| x1_vdd_frac |  | 0.7464 (typical_mimff/125C/3.63V) | 0.7964 (fs_mimss/-40C/3.63V) |
| x2_vdd_frac |  | 0.1949 (ss_mimff/-40C/3.63V) | 0.2128 (ff_mimss/125C/3.63V) |
| idd_avg | mA | -0.6613 (ff/125C/3.63V) | -0.6481 (ss/-40C/3.63V) |
| capture_end_s | ms | 4.01 (ff/125C/3.63V) | 4.01 (typical_mimss/125C/3.63V) |
| decision_error_flag |  | 0 (ff/125C/3.63V) | 0 (typical_mimss/125C/3.63V) |
| decision_error_max_abs_x2_v | mV | 0 (ff/125C/3.63V) | 0 (typical_mimss/125C/3.63V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | MISSING |
| typical/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical/27C/2.97V | MISSING |
| typical/27C/3.30V | MISSING |
| typical/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical/125C/2.97V | MISSING |
| typical/125C/3.30V | MISSING |
| typical/125C/3.63V | 0.9721 | 2.314 | 1.066 | 2.342 | 1.474 | 1.949 | 1.495 | 1.95 | 0.8433 | 0.8611 | 0.372 | 0.3731 | -1.37 | -0.3708 | 1.248 | 0.3695 | 0.7549 | 0.2043 | -0.6557 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | MISSING |
| typical_mimff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/27C/2.97V | MISSING |
| typical_mimff/27C/3.30V | MISSING |
| typical_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/125C/2.97V | MISSING |
| typical_mimff/125C/3.30V | MISSING |
| typical_mimff/125C/3.63V | 0.9804 | 2.309 | 1.076 | 2.335 | 1.481 | 1.954 | 1.5 | 1.954 | 0.833 | 0.8524 | 0.3779 | 0.3784 | -1.355 | -0.3587 | 1.233 | 0.3595 | 0.7464 | 0.1981 | -0.6557 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | MISSING |
| typical_mimss/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/27C/2.97V | MISSING |
| typical_mimss/27C/3.30V | MISSING |
| typical_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/125C/2.97V | MISSING |
| typical_mimss/125C/3.30V | MISSING |
| typical_mimss/125C/3.63V | 0.9654 | 2.32 | 1.056 | 2.348 | 1.469 | 1.948 | 1.489 | 1.948 | 0.8517 | 0.8683 | 0.3701 | 0.3706 | -1.383 | -0.3784 | 1.263 | 0.3797 | 0.7618 | 0.2092 | -0.6557 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | 0.9657 | 2.336 | 1.072 | 2.354 | 1.476 | 1.979 | 1.504 | 1.983 | 0.8352 | 0.8568 | 0.4004 | 0.4059 | -1.388 | -0.3737 | 1.264 | 0.373 | 0.7647 | 0.2059 | -0.6613 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | MISSING |
| ff_mimff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/27C/2.97V | MISSING |
| ff_mimff/27C/3.30V | MISSING |
| ff_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/125C/2.97V | MISSING |
| ff_mimff/125C/3.30V | MISSING |
| ff_mimff/125C/3.63V | 0.9735 | 2.337 | 1.078 | 2.347 | 1.48 | 1.987 | 1.509 | 1.987 | 0.8371 | 0.8493 | 0.4105 | 0.4101 | -1.374 | -0.3639 | 1.259 | 0.3664 | 0.757 | 0.2019 | -0.6613 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | MISSING |
| ff_mimss/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/27C/2.97V | MISSING |
| ff_mimss/27C/3.30V | MISSING |
| ff_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/125C/2.97V | MISSING |
| ff_mimss/125C/3.30V | MISSING |
| ff_mimss/125C/3.63V | 0.959 | 2.344 | 1.058 | 2.359 | 1.47 | 1.979 | 1.5 | 1.98 | 0.8445 | 0.8629 | 0.4 | 0.4019 | -1.399 | -0.3862 | 1.285 | 0.3817 | 0.7709 | 0.2128 | -0.6613 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss/-40C/2.97V | MISSING |
| ss/-40C/3.30V | MISSING |
| ss/-40C/3.63V | 0.9423 | 2.291 | 1.025 | 2.356 | 1.46 | 1.888 | 1.471 | 1.886 | 0.8178 | 0.816 | 0.2755 | 0.2723 | -1.414 | -0.3642 | 1.267 | 0.3638 | 0.779 | 0.2007 | -0.6481 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss/27C/2.97V | MISSING |
| ss/27C/3.30V | MISSING |
| ss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss/125C/2.97V | MISSING |
| ss/125C/3.30V | MISSING |
| ss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimff/-40C/2.97V | MISSING |
| ss_mimff/-40C/3.30V | MISSING |
| ss_mimff/-40C/3.63V | 0.9609 | 2.285 | 1.032 | 2.335 | 1.475 | 1.89 | 1.475 | 1.889 | 0.7963 | 0.7918 | 0.2769 | 0.2756 | -1.374 | -0.353 | 1.252 | 0.3537 | 0.7572 | 0.1949 | -0.6481 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/27C/2.97V | MISSING |
| ss_mimff/27C/3.30V | MISSING |
| ss_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | MISSING |
| ss_mimff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimss/-40C/2.97V | MISSING |
| ss_mimss/-40C/3.30V | MISSING |
| ss_mimss/-40C/3.63V | 0.9472 | 2.307 | 1.008 | 2.349 | 1.464 | 1.884 | 1.464 | 1.889 | 0.8121 | 0.8075 | 0.2705 | 0.2766 | -1.402 | -0.3751 | 1.299 | 0.377 | 0.7722 | 0.2077 | -0.6481 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/27C/2.97V | MISSING |
| ss_mimss/27C/3.30V | MISSING |
| ss_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | MISSING |
| ss_mimss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | 0.9453 | 2.307 | 1.02 | 2.353 | 1.464 | 1.91 | 1.469 | 1.91 | 0.8278 | 0.8263 | 0.3056 | 0.3052 | -1.408 | -0.3728 | 1.287 | 0.3737 | 0.7757 | 0.2059 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimff/-40C/2.97V | MISSING |
| fs_mimff/-40C/3.30V | MISSING |
| fs_mimff/-40C/3.63V | 0.9416 | 2.312 | 1.017 | 2.36 | 1.46 | 1.915 | 1.472 | 1.919 | 0.8321 | 0.8346 | 0.3113 | 0.3154 | -1.419 | -0.3649 | 1.295 | 0.3693 | 0.7817 | 0.2035 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/27C/2.97V | MISSING |
| fs_mimff/27C/3.30V | MISSING |
| fs_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | MISSING |
| fs_mimff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimss/-40C/2.97V | MISSING |
| fs_mimss/-40C/3.30V | MISSING |
| fs_mimss/-40C/3.63V | 0.9282 | 2.323 | 1.003 | 2.374 | 1.453 | 1.912 | 1.463 | 1.915 | 0.848 | 0.8502 | 0.3079 | 0.3118 | -1.446 | -0.3811 | 1.32 | 0.3858 | 0.7964 | 0.2126 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/27C/2.97V | MISSING |
| fs_mimss/27C/3.30V | MISSING |
| fs_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | MISSING |
| fs_mimss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | 0.9515 | 2.313 | 1.035 | 2.356 | 1.468 | 1.91 | 1.478 | 1.912 | 0.8071 | 0.8159 | 0.3008 | 0.3027 | -1.405 | -0.3748 | 1.278 | 0.3738 | 0.7739 | 0.2065 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimff/-40C/2.97V | MISSING |
| sf_mimff/-40C/3.30V | MISSING |
| sf_mimff/-40C/3.63V | 0.9594 | 2.308 | 1.043 | 2.349 | 1.472 | 1.914 | 1.482 | 1.913 | 0.798 | 0.808 | 0.3055 | 0.3041 | -1.39 | -0.3664 | 1.265 | 0.3658 | 0.7657 | 0.2019 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/27C/2.97V | MISSING |
| sf_mimff/27C/3.30V | MISSING |
| sf_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimff/125C/2.97V | MISSING |
| sf_mimff/125C/3.30V | MISSING |
| sf_mimff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimss/-40C/2.97V | MISSING |
| sf_mimss/-40C/3.30V | MISSING |
| sf_mimss/-40C/3.63V | 0.945 | 2.319 | 1.026 | 2.362 | 1.465 | 1.912 | 1.474 | 1.91 | 0.8147 | 0.8226 | 0.3029 | 0.3006 | -1.417 | -0.3799 | 1.292 | 0.3805 | 0.7806 | 0.2096 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimss/27C/2.97V | MISSING |
| sf_mimss/27C/3.30V | MISSING |
| sf_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimss/125C/2.97V | MISSING |
| sf_mimss/125C/3.30V | MISSING |
| sf_mimss/125C/3.63V | 0.9586 | 2.32 | 1.061 | 2.365 | 1.458 | 1.95 | 1.484 | 1.949 | 0.8733 | 0.9027 | 0.3784 | 0.3771 | -1.406 | -0.3785 | 1.259 | 0.3779 | 0.7747 | 0.2086 | -0.6562 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |

## Run problems

- ss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimff/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimss/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimff/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimss/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss_mimss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- fs_mimss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- sf_mimss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimff/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimss/3.630V/27C: incomplete: invalid decision_error_flag (status=error, value=None)
- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.3)
- missing point ('typical', 27, 2.97)
- missing point ('typical', 27, 3.3)
- missing point ('typical', 125, 2.97)
- missing point ('typical', 125, 3.3)
- missing point ('typical_mimff', -40, 2.97)
- missing point ('typical_mimff', -40, 3.3)
- missing point ('typical_mimff', 27, 2.97)
- missing point ('typical_mimff', 27, 3.3)
- missing point ('typical_mimff', 125, 2.97)
- missing point ('typical_mimff', 125, 3.3)
- missing point ('typical_mimss', -40, 2.97)
- missing point ('typical_mimss', -40, 3.3)
- missing point ('typical_mimss', 27, 2.97)
- missing point ('typical_mimss', 27, 3.3)
- missing point ('typical_mimss', 125, 2.97)
- missing point ('typical_mimss', 125, 3.3)
- missing point ('ff', -40, 2.97)
- missing point ('ff', -40, 3.3)
- missing point ('ff', 27, 2.97)
- missing point ('ff', 27, 3.3)
- missing point ('ff', 125, 2.97)
- missing point ('ff', 125, 3.3)
- missing point ('ff_mimff', -40, 2.97)
- missing point ('ff_mimff', -40, 3.3)
- missing point ('ff_mimff', 27, 2.97)
- missing point ('ff_mimff', 27, 3.3)
- missing point ('ff_mimff', 125, 2.97)
- missing point ('ff_mimff', 125, 3.3)
- missing point ('ff_mimss', -40, 2.97)
- missing point ('ff_mimss', -40, 3.3)
- missing point ('ff_mimss', 27, 2.97)
- missing point ('ff_mimss', 27, 3.3)
- missing point ('ff_mimss', 125, 2.97)
- missing point ('ff_mimss', 125, 3.3)
- missing point ('ss', -40, 2.97)
- missing point ('ss', -40, 3.3)
- missing point ('ss', 27, 2.97)
- missing point ('ss', 27, 3.3)
- missing point ('ss', 125, 2.97)
- missing point ('ss', 125, 3.3)
- missing point ('ss_mimff', -40, 2.97)
- missing point ('ss_mimff', -40, 3.3)
- missing point ('ss_mimff', 27, 2.97)
- missing point ('ss_mimff', 27, 3.3)
- missing point ('ss_mimff', 125, 2.97)
- missing point ('ss_mimff', 125, 3.3)
- missing point ('ss_mimss', -40, 2.97)
- missing point ('ss_mimss', -40, 3.3)
- missing point ('ss_mimss', 27, 2.97)
- missing point ('ss_mimss', 27, 3.3)
- missing point ('ss_mimss', 125, 2.97)
- missing point ('ss_mimss', 125, 3.3)
- missing point ('fs', -40, 2.97)
- missing point ('fs', -40, 3.3)
- missing point ('fs', 27, 2.97)
- missing point ('fs', 27, 3.3)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.3)
- missing point ('fs_mimff', -40, 2.97)
- missing point ('fs_mimff', -40, 3.3)
- missing point ('fs_mimff', 27, 2.97)
- missing point ('fs_mimff', 27, 3.3)
- missing point ('fs_mimff', 125, 2.97)
- missing point ('fs_mimff', 125, 3.3)
- missing point ('fs_mimss', -40, 2.97)
- missing point ('fs_mimss', -40, 3.3)
- missing point ('fs_mimss', 27, 2.97)
- missing point ('fs_mimss', 27, 3.3)
- missing point ('fs_mimss', 125, 2.97)
- missing point ('fs_mimss', 125, 3.3)
- missing point ('sf', -40, 2.97)
- missing point ('sf', -40, 3.3)
- missing point ('sf', 27, 2.97)
- missing point ('sf', 27, 3.3)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.3)
- missing point ('sf_mimff', -40, 2.97)
- missing point ('sf_mimff', -40, 3.3)
- missing point ('sf_mimff', 27, 2.97)
- missing point ('sf_mimff', 27, 3.3)
- missing point ('sf_mimff', 125, 2.97)
- missing point ('sf_mimff', 125, 3.3)
- missing point ('sf_mimss', -40, 2.97)
- missing point ('sf_mimss', -40, 3.3)
- missing point ('sf_mimss', 27, 2.97)
- missing point ('sf_mimss', 27, 3.3)
- missing point ('sf_mimss', 125, 2.97)
- missing point ('sf_mimss', 125, 3.3)
