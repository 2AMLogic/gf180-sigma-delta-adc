# swing_peak_neg PVT x MIM record 20261228-004246-41dcddc-swing_peak_neg

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the negative peak (-1.6 V differential, phase 270 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 8 without, 0 with, 127 unmeasured or incomplete
- **Verdict**: FAIL (8/135 points, 8 with a missed limit, 127 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.14.dev1513+gb59cebbb0021`
- **Batch job**: `klt-sim-8b9c371f3678`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_neg.spice` sha256 `91a8abbfcda7a4aa61083680af11922b801005c7d1648ce47b612a2f10a639a7`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_neg.request.json` sha256 `0f1e03588b5fe3eb3469c4a6dd2423c85aa6d2a3318ea24d628e3eb35cad984a`; run request `sim/modulator/testbench/swing_peak_neg_2v97_n40c_a.request.json` sha256 `c611d134ca661b8d116cefa64798a3bd21b03aa2d799ab1046e3be604ae321bb` (batch and corners differ only)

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
| x1p_min_v | V | 1.018 (fs_mimss/-40C/2.97V) | 1.037 (ss_mimff/-40C/2.97V) |
| x1p_max_v | V | 2.324 (ss_mimff/-40C/2.97V) | 2.356 (fs_mimss/-40C/2.97V) |
| x1n_min_v | V | 0.9385 (fs_mimss/-40C/2.97V) | 0.9703 (sf_mimff/-40C/2.97V) |
| x1n_max_v | V | 2.254 (ss_mimff/-40C/2.97V) | 2.293 (sf_mimss/-40C/2.97V) |
| x2p_min_v | V | 1.463 (fs_mimss/-40C/2.97V) | 1.477 (sf_mimff/-40C/2.97V) |
| x2p_max_v | V | 1.867 (ss_mimss/-40C/2.97V) | 1.899 (fs_mimff/-40C/2.97V) |
| x2n_min_v | V | 1.459 (fs_mimss/-40C/2.97V) | 1.477 (sf_mimff/-40C/2.97V) |
| x2n_max_v | V | 1.868 (ss_mimss/-40C/2.97V) | 1.901 (fs_mimff/-40C/2.97V) |
| x1p_range_frac |  | 1.14 (sf_mimff/-40C/2.97V) | 1.225 (fs_mimss/-40C/2.97V) |
| x1n_range_frac |  | 1.132 (sf_mimff/-40C/2.97V) | 1.234 (fs_mimss/-40C/2.97V) |
| x2p_range_frac |  | 0.3796 (ss_mimss/-40C/2.97V) | 0.4312 (fs_mimff/-40C/2.97V) |
| x2n_range_frac |  | 0.3813 (ss_mimss/-40C/2.97V) | 0.4352 (fs_mimff/-40C/2.97V) |
| x1_min_v | V | -1.274 (sf_mimss/-40C/2.97V) | -1.217 (ss_mimff/-40C/2.97V) |
| x2_min_v | V | -0.3707 (fs_mimss/-40C/2.97V) | -0.3307 (ss_mimff/-40C/2.97V) |
| x1_max_v | V | 1.356 (ss_mimff/-40C/2.97V) | 1.418 (fs_mimss/-40C/2.97V) |
| x2_max_v | V | 0.3311 (ss_mimff/-40C/2.97V) | 0.3716 (sf_mimss/-40C/2.97V) |
| x1_vdd_frac |  | 0.913 (ss_mimff/-40C/2.97V) | 0.9548 (fs_mimss/-40C/2.97V) |
| x2_vdd_frac |  | 0.223 (ss_mimff/-40C/2.97V) | 0.2503 (sf_mimss/-40C/2.97V) |
| idd_avg | mA | -0.6443 (sf_mimff/-40C/2.97V) | -0.6385 (ss_mimff/-40C/2.97V) |
| capture_end_s | ms | 4.01 (fs/-40C/2.97V) | 4.01 (ss_mimss/-40C/2.97V) |
| decision_error_flag |  | 0 (fs/-40C/2.97V) | 0 (ss_mimss/-40C/2.97V) |
| decision_error_max_abs_x2_v | mV | 0 (fs/-40C/2.97V) | 0 (ss_mimss/-40C/2.97V) |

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
| ss_mimff/-40C/2.97V | 1.037 | 2.324 | 0.9678 | 2.254 | 1.474 | 1.869 | 1.474 | 1.869 | 1.179 | 1.194 | 0.3836 | 0.3832 | -1.217 | -0.3307 | 1.356 | 0.3311 | 0.913 | 0.223 | -0.6385 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimff/-40C/3.30V | MISSING |
| ss_mimff/-40C/3.63V | MISSING |
| ss_mimff/27C/2.97V | MISSING |
| ss_mimff/27C/3.30V | MISSING |
| ss_mimff/27C/3.63V | MISSING |
| ss_mimff/125C/2.97V | MISSING |
| ss_mimff/125C/3.30V | MISSING |
| ss_mimff/125C/3.63V | MISSING |
| ss_mimss/-40C/2.97V | 1.026 | 2.338 | 0.9541 | 2.265 | 1.471 | 1.867 | 1.471 | 1.868 | 1.204 | 1.218 | 0.3796 | 0.3813 | -1.24 | -0.3451 | 1.384 | 0.3458 | 0.9318 | 0.2328 | -0.6385 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ss_mimss/-40C/3.30V | MISSING |
| ss_mimss/-40C/3.63V | MISSING |
| ss_mimss/27C/2.97V | MISSING |
| ss_mimss/27C/3.30V | MISSING |
| ss_mimss/27C/3.63V | MISSING |
| ss_mimss/125C/2.97V | MISSING |
| ss_mimss/125C/3.30V | MISSING |
| ss_mimss/125C/3.63V | MISSING |
| fs/-40C/2.97V | 1.026 | 2.338 | 0.9573 | 2.284 | 1.467 | 1.897 | 1.467 | 1.9 | 1.193 | 1.201 | 0.4291 | 0.4344 | -1.258 | -0.3616 | 1.381 | 0.3624 | 0.9298 | 0.2441 | -0.6435 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | MISSING |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | MISSING |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | MISSING |
| fs_mimff/-40C/2.97V | 1.036 | 2.343 | 0.9528 | 2.276 | 1.472 | 1.899 | 1.468 | 1.901 | 1.202 | 1.209 | 0.4312 | 0.4352 | -1.24 | -0.351 | 1.39 | 0.3507 | 0.9362 | 0.2364 | -0.6434 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimff/-40C/3.30V | MISSING |
| fs_mimff/-40C/3.63V | MISSING |
| fs_mimff/27C/2.97V | MISSING |
| fs_mimff/27C/3.30V | MISSING |
| fs_mimff/27C/3.63V | MISSING |
| fs_mimff/125C/2.97V | MISSING |
| fs_mimff/125C/3.30V | MISSING |
| fs_mimff/125C/3.63V | MISSING |
| fs_mimss/-40C/2.97V | 1.018 | 2.356 | 0.9385 | 2.29 | 1.463 | 1.896 | 1.459 | 1.899 | 1.225 | 1.234 | 0.4267 | 0.431 | -1.272 | -0.3707 | 1.418 | 0.371 | 0.9548 | 0.2498 | -0.6435 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| fs_mimss/-40C/3.30V | MISSING |
| fs_mimss/-40C/3.63V | MISSING |
| fs_mimss/27C/2.97V | MISSING |
| fs_mimss/27C/3.30V | MISSING |
| fs_mimss/27C/3.63V | MISSING |
| fs_mimss/125C/2.97V | MISSING |
| fs_mimss/125C/3.30V | MISSING |
| fs_mimss/125C/3.63V | MISSING |
| sf/-40C/2.97V | 1.024 | 2.342 | 0.9624 | 2.288 | 1.471 | 1.895 | 1.472 | 1.896 | 1.152 | 1.145 | 0.4081 | 0.4098 | -1.264 | -0.3623 | 1.379 | 0.3616 | 0.9288 | 0.244 | -0.6443 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | MISSING |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | MISSING |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | MISSING |
| sf_mimff/-40C/2.97V | 1.034 | 2.334 | 0.9703 | 2.279 | 1.477 | 1.897 | 1.477 | 1.895 | 1.14 | 1.132 | 0.4106 | 0.4075 | -1.244 | -0.3495 | 1.364 | 0.3501 | 0.9185 | 0.2358 | -0.6443 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimff/-40C/3.30V | MISSING |
| sf_mimff/-40C/3.63V | MISSING |
| sf_mimff/27C/2.97V | MISSING |
| sf_mimff/27C/3.30V | MISSING |
| sf_mimff/27C/3.63V | MISSING |
| sf_mimff/125C/2.97V | MISSING |
| sf_mimff/125C/3.30V | MISSING |
| sf_mimff/125C/3.63V | MISSING |
| sf_mimss/-40C/2.97V | 1.019 | 2.348 | 0.9558 | 2.293 | 1.468 | 1.893 | 1.467 | 1.892 | 1.162 | 1.156 | 0.4049 | 0.403 | -1.274 | -0.3702 | 1.392 | 0.3716 | 0.9373 | 0.2503 | -0.6443 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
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
- missing point ('ss_mimff', -40, 3.3)
- missing point ('ss_mimff', -40, 3.63)
- missing point ('ss_mimff', 27, 2.97)
- missing point ('ss_mimff', 27, 3.3)
- missing point ('ss_mimff', 27, 3.63)
- missing point ('ss_mimff', 125, 2.97)
- missing point ('ss_mimff', 125, 3.3)
- missing point ('ss_mimff', 125, 3.63)
- missing point ('ss_mimss', -40, 3.3)
- missing point ('ss_mimss', -40, 3.63)
- missing point ('ss_mimss', 27, 2.97)
- missing point ('ss_mimss', 27, 3.3)
- missing point ('ss_mimss', 27, 3.63)
- missing point ('ss_mimss', 125, 2.97)
- missing point ('ss_mimss', 125, 3.3)
- missing point ('ss_mimss', 125, 3.63)
- missing point ('fs', -40, 3.3)
- missing point ('fs', -40, 3.63)
- missing point ('fs', 27, 2.97)
- missing point ('fs', 27, 3.3)
- missing point ('fs', 27, 3.63)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.3)
- missing point ('fs', 125, 3.63)
- missing point ('fs_mimff', -40, 3.3)
- missing point ('fs_mimff', -40, 3.63)
- missing point ('fs_mimff', 27, 2.97)
- missing point ('fs_mimff', 27, 3.3)
- missing point ('fs_mimff', 27, 3.63)
- missing point ('fs_mimff', 125, 2.97)
- missing point ('fs_mimff', 125, 3.3)
- missing point ('fs_mimff', 125, 3.63)
- missing point ('fs_mimss', -40, 3.3)
- missing point ('fs_mimss', -40, 3.63)
- missing point ('fs_mimss', 27, 2.97)
- missing point ('fs_mimss', 27, 3.3)
- missing point ('fs_mimss', 27, 3.63)
- missing point ('fs_mimss', 125, 2.97)
- missing point ('fs_mimss', 125, 3.3)
- missing point ('fs_mimss', 125, 3.63)
- missing point ('sf', -40, 3.3)
- missing point ('sf', -40, 3.63)
- missing point ('sf', 27, 2.97)
- missing point ('sf', 27, 3.3)
- missing point ('sf', 27, 3.63)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.3)
- missing point ('sf', 125, 3.63)
- missing point ('sf_mimff', -40, 3.3)
- missing point ('sf_mimff', -40, 3.63)
- missing point ('sf_mimff', 27, 2.97)
- missing point ('sf_mimff', 27, 3.3)
- missing point ('sf_mimff', 27, 3.63)
- missing point ('sf_mimff', 125, 2.97)
- missing point ('sf_mimff', 125, 3.3)
- missing point ('sf_mimff', 125, 3.63)
- missing point ('sf_mimss', -40, 3.3)
- missing point ('sf_mimss', -40, 3.63)
- missing point ('sf_mimss', 27, 2.97)
- missing point ('sf_mimss', 27, 3.3)
- missing point ('sf_mimss', 27, 3.63)
- missing point ('sf_mimss', 125, 2.97)
- missing point ('sf_mimss', 125, 3.3)
- missing point ('sf_mimss', 125, 3.63)
