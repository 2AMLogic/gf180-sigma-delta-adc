# swing_peak_neg PVT x MIM record 20261228-050517-c8f5bfe-swing_peak_neg

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the negative peak (-1.6 V differential, phase 270 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 16 without, 0 with, 119 unmeasured or incomplete
- **Verdict**: FAIL (16/135 points graded, 29 incomplete, 16 with a missed limit, 119 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.15.dev36+gd15afcccff04`
- **Batch jobs**: `klt-sim-2b96644cb203`, `klt-sim-9cb27d0efe2f` (2 shards)
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_neg.spice` sha256 `91a8abbfcda7a4aa61083680af11922b801005c7d1648ce47b612a2f10a639a7`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_neg.request.json` sha256 `0f1e03588b5fe3eb3469c4a6dd2423c85aa6d2a3318ea24d628e3eb35cad984a`; run request `sim/modulator/testbench/swing_peak_neg_3v63.request.json` sha256 `a9f999caf58349a260baa777eb52ada8cce9697f7aac8b2ce80665d27784d5eb` (batch and corners differ only)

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
| x1p_min_v | V | 1.003 (fs_mimss/-40C/3.63V) | 1.075 (ss_mimff/125C/3.63V) |
| x1p_max_v | V | 2.32 (ss_mimff/125C/3.63V) | 2.362 (fs_mimss/125C/3.63V) |
| x1n_min_v | V | 0.9392 (fs_mimss/-40C/3.63V) | 0.9896 (ss_mimff/125C/3.63V) |
| x1n_max_v | V | 2.282 (ss_mimff/125C/3.63V) | 2.323 (fs_mimss/-40C/3.63V) |
| x2p_min_v | V | 1.463 (fs_mimss/-40C/3.63V) | 1.502 (sf_mimff/125C/3.63V) |
| x2p_max_v | V | 1.888 (ss_mimff/-40C/3.63V) | 1.956 (sf_mimff/125C/3.63V) |
| x2n_min_v | V | 1.455 (fs_mimss/125C/3.63V) | 1.482 (sf_mimff/125C/3.63V) |
| x2n_max_v | V | 1.885 (ss_mimss/-40C/3.63V) | 1.954 (sf/125C/3.63V) |
| x1p_range_frac |  | 0.8075 (ss_mimss/-40C/3.63V) | 0.8829 (ss/125C/3.63V) |
| x1n_range_frac |  | 0.798 (sf_mimff/-40C/3.63V) | 0.8658 (ss/125C/3.63V) |
| x2p_range_frac |  | 0.275 (ss_mimff/-40C/3.63V) | 0.3865 (sf_mimff/125C/3.63V) |
| x2n_range_frac |  | 0.2719 (ss_mimss/-40C/3.63V) | 0.3836 (sf/125C/3.63V) |
| x1_min_v | V | -1.32 (fs_mimss/-40C/3.63V) | -1.207 (ss_mimff/125C/3.63V) |
| x2_min_v | V | -0.386 (fs_mimss/-40C/3.63V) | -0.3513 (ss_mimff/125C/3.63V) |
| x1_max_v | V | 1.33 (ss_mimff/125C/3.63V) | 1.42 (fs_mimss/-40C/3.63V) |
| x2_max_v | V | 0.3512 (ss_mimff/125C/3.63V) | 0.3799 (sf_mimss/-40C/3.63V) |
| x1_vdd_frac |  | 0.7328 (ss_mimff/125C/3.63V) | 0.7825 (fs_mimss/-40C/3.63V) |
| x2_vdd_frac |  | 0.1936 (ss_mimff/125C/3.63V) | 0.2127 (fs_mimss/-40C/3.63V) |
| idd_avg | mA | -0.6562 (sf_mimff/125C/3.63V) | -0.6481 (ss_mimff/-40C/3.63V) |
| capture_end_s | ms | 4.01 (fs/-40C/3.63V) | 4.01 (ss_mimss/125C/3.63V) |
| decision_error_flag |  | 0 (fs/-40C/3.63V) | 0 (ss_mimss/125C/3.63V) |
| decision_error_max_abs_x2_v | mV | 0 (fs/-40C/3.63V) | 0 (ss_mimss/125C/3.63V) |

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
| typical/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | MISSING |
| typical_mimff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/27C/2.97V | MISSING |
| typical_mimff/27C/3.30V | MISSING |
| typical_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimff/125C/2.97V | MISSING |
| typical_mimff/125C/3.30V | MISSING |
| typical_mimff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | MISSING |
| typical_mimss/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/27C/2.97V | MISSING |
| typical_mimss/27C/3.30V | MISSING |
| typical_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| typical_mimss/125C/2.97V | MISSING |
| typical_mimss/125C/3.30V | MISSING |
| typical_mimss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | MISSING |
| ff_mimff/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/27C/2.97V | MISSING |
| ff_mimff/27C/3.30V | MISSING |
| ff_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimff/125C/2.97V | MISSING |
| ff_mimff/125C/3.30V | MISSING |
| ff_mimff/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | MISSING |
| ff_mimss/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/27C/2.97V | MISSING |
| ff_mimss/27C/3.30V | MISSING |
| ff_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ff_mimss/125C/2.97V | MISSING |
| ff_mimss/125C/3.30V | MISSING |
| ff_mimss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss/-40C/2.97V | MISSING |
| ss/-40C/3.30V | MISSING |
| ss/-40C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss/27C/2.97V | MISSING |
| ss/27C/3.30V | MISSING |
| ss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss/125C/2.97V | MISSING |
| ss/125C/3.30V | MISSING |
| ss/125C/3.63V | 1.067 | 2.342 | 0.9711 | 2.288 | 1.49 | 1.92 | 1.468 | 1.923 | 0.8829 | 0.8658 | 0.344 | 0.3482 | -1.222 | -0.3588 | 1.371 | 0.3578 | 0.7555 | 0.1977 | -0.6506 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/-40C/2.97V | MISSING |
| ss_mimff/-40C/3.30V | MISSING |
| ss_mimff/-40C/3.63V | 1.032 | 2.349 | 0.9497 | 2.285 | 1.475 | 1.888 | 1.466 | 1.89 | 0.8076 | 0.8092 | 0.275 | 0.2769 | -1.252 | -0.3537 | 1.399 | 0.3529 | 0.7709 | 0.1949 | -0.6481 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/27C/2.97V | MISSING |
| ss_mimff/27C/3.30V | MISSING |
| ss_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | MISSING |
| ss_mimff/125C/3.63V | 1.075 | 2.32 | 0.9896 | 2.282 | 1.494 | 1.924 | 1.482 | 1.924 | 0.854 | 0.8422 | 0.3489 | 0.3492 | -1.207 | -0.3513 | 1.33 | 0.3512 | 0.7328 | 0.1936 | -0.6506 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/-40C/2.97V | MISSING |
| ss_mimss/-40C/3.30V | MISSING |
| ss_mimss/-40C/3.63V | 1.008 | 2.349 | 0.9472 | 2.307 | 1.464 | 1.889 | 1.464 | 1.885 | 0.8075 | 0.8121 | 0.2767 | 0.2719 | -1.299 | -0.377 | 1.402 | 0.3762 | 0.7722 | 0.2077 | -0.6482 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/27C/2.97V | MISSING |
| ss_mimss/27C/3.30V | MISSING |
| ss_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | MISSING |
| ss_mimss/125C/3.63V | 1.056 | 2.333 | 0.9744 | 2.296 | 1.486 | 1.921 | 1.474 | 1.92 | 0.8713 | 0.8616 | 0.3462 | 0.3444 | -1.24 | -0.3669 | 1.359 | 0.3672 | 0.7486 | 0.2023 | -0.6506 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | 1.02 | 2.353 | 0.9453 | 2.307 | 1.469 | 1.91 | 1.464 | 1.911 | 0.8263 | 0.8278 | 0.3053 | 0.3068 | -1.287 | -0.3738 | 1.408 | 0.3727 | 0.7757 | 0.2059 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | 1.058 | 2.356 | 0.9595 | 2.309 | 1.487 | 1.946 | 1.46 | 1.949 | 0.8684 | 0.8488 | 0.3635 | 0.3677 | -1.25 | -0.37 | 1.397 | 0.3694 | 0.7697 | 0.2038 | -0.6554 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/-40C/2.97V | MISSING |
| fs_mimff/-40C/3.30V | MISSING |
| fs_mimff/-40C/3.63V | 1.017 | 2.36 | 0.9416 | 2.312 | 1.472 | 1.919 | 1.46 | 1.915 | 0.8346 | 0.8321 | 0.3154 | 0.3113 | -1.295 | -0.3693 | 1.419 | 0.3649 | 0.7817 | 0.2035 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/27C/2.97V | MISSING |
| fs_mimff/27C/3.30V | MISSING |
| fs_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | MISSING |
| fs_mimff/125C/3.63V | 1.068 | 2.349 | 0.9679 | 2.303 | 1.493 | 1.948 | 1.465 | 1.951 | 0.8596 | 0.8384 | 0.3663 | 0.3704 | -1.235 | -0.3582 | 1.381 | 0.3584 | 0.7611 | 0.1975 | -0.6554 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/-40C/2.97V | MISSING |
| fs_mimss/-40C/3.30V | MISSING |
| fs_mimss/-40C/3.63V | 1.003 | 2.359 | 0.9392 | 2.323 | 1.463 | 1.915 | 1.462 | 1.911 | 0.8334 | 0.835 | 0.3117 | 0.3061 | -1.32 | -0.386 | 1.42 | 0.3792 | 0.7825 | 0.2127 | -0.6537 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/27C/2.97V | MISSING |
| fs_mimss/27C/3.30V | MISSING |
| fs_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | MISSING |
| fs_mimss/125C/3.63V | 1.05 | 2.362 | 0.9525 | 2.314 | 1.482 | 1.947 | 1.455 | 1.947 | 0.8756 | 0.8574 | 0.3647 | 0.3646 | -1.265 | -0.3767 | 1.41 | 0.3789 | 0.7767 | 0.2088 | -0.6554 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | 1.035 | 2.356 | 0.9515 | 2.313 | 1.478 | 1.912 | 1.468 | 1.91 | 0.8159 | 0.8071 | 0.3027 | 0.3008 | -1.278 | -0.3741 | 1.405 | 0.3748 | 0.7739 | 0.2065 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | 1.069 | 2.343 | 0.9747 | 2.315 | 1.497 | 1.951 | 1.476 | 1.954 | 0.875 | 0.8529 | 0.3797 | 0.3836 | -1.246 | -0.3697 | 1.368 | 0.3692 | 0.7537 | 0.2037 | -0.6562 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/-40C/2.97V | MISSING |
| sf_mimff/-40C/3.30V | MISSING |
| sf_mimff/-40C/3.63V | 1.043 | 2.349 | 0.9594 | 2.308 | 1.482 | 1.913 | 1.472 | 1.914 | 0.808 | 0.798 | 0.3041 | 0.3055 | -1.265 | -0.3658 | 1.39 | 0.3664 | 0.7657 | 0.2019 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/27C/2.97V | MISSING |
| sf_mimff/27C/3.30V | MISSING |
| sf_mimff/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimff/125C/2.97V | MISSING |
| sf_mimff/125C/3.30V | MISSING |
| sf_mimff/125C/3.63V | 1.075 | 2.337 | 0.9834 | 2.314 | 1.502 | 1.956 | 1.482 | 1.953 | 0.8673 | 0.842 | 0.3865 | 0.3832 | -1.239 | -0.361 | 1.353 | 0.3589 | 0.7456 | 0.1989 | -0.6562 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimss/-40C/2.97V | MISSING |
| sf_mimss/-40C/3.30V | MISSING |
| sf_mimss/-40C/3.63V | 1.026 | 2.362 | 0.945 | 2.319 | 1.474 | 1.911 | 1.465 | 1.911 | 0.8226 | 0.8147 | 0.302 | 0.3018 | -1.292 | -0.3805 | 1.417 | 0.3799 | 0.7806 | 0.2096 | -0.6545 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimss/27C/2.97V | MISSING |
| sf_mimss/27C/3.30V | MISSING |
| sf_mimss/27C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |
| sf_mimss/125C/2.97V | MISSING |
| sf_mimss/125C/3.30V | MISSING |
| sf_mimss/125C/3.63V | INCOMPLETE (invalid decision_error_flag (status=error, value=None)) |

## Run problems

- sf_mimss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ff_mimss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimff/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- typical_mimss/3.630V/125C: incomplete: invalid decision_error_flag (status=error, value=None)
- ss/3.630V/-40C: incomplete: invalid decision_error_flag (status=error, value=None)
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
