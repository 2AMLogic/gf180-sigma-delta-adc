# swing_peak_neg PVT x MIM record 20261228-012831-41dcddc-swing_peak_neg

- **Deck**: `sd_mod_fast` uses ideal phases, on the row 2.9 drive (a 1 kHz differential sine of 1.6 V peak) starting at the negative peak (-1.6 V differential, phase 270 deg) at the reset release. Its comparison with `sd_mod` at the three typical-MIM anchors is in the `equiv_dc`, `equiv_tone`, `equiv_dc_fine` and, where one is recorded, `equiv_tone_half` records; `sim/README.md` states the windows they cover. Equivalence at other PVT points and at other MIM sections is not established.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 7 without, 0 with, 128 unmeasured or incomplete
- **Verdict**: FAIL (7/135 points, 7 with a missed limit, 128 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.14.dev1513+gb59cebbb0021`
- **Batch job**: `klt-sim-7ae456b574db`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ff`, `mimcap_ss`, `mimcap_typical`
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V x MIM (typical, ff, ss)

- `sim/modulator/testbench/swing_peak_neg.spice` sha256 `91a8abbfcda7a4aa61083680af11922b801005c7d1648ce47b612a2f10a639a7`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/swing_peak_neg.request.json` sha256 `0f1e03588b5fe3eb3469c4a6dd2423c85aa6d2a3318ea24d628e3eb35cad984a`; run request `sim/modulator/testbench/swing_peak_neg_2v97_27c_b.request.json` sha256 `8b8b5476cccd26d3592f4bc671ad602ffe71e3eca7632f15f0ffc7521fd9e4cc` (batch and corners differ only)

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
| x1p_min_v | V | 1.031 (sf_mimss/27C/2.97V) | 1.049 (ff_mimff/27C/2.97V) |
| x1p_max_v | V | 2.32 (typical_mimff/27C/2.97V) | 2.361 (ff_mimss/27C/2.97V) |
| x1n_min_v | V | 0.9438 (ff_mimss/27C/2.97V) | 0.9781 (typical_mimff/27C/2.97V) |
| x1n_max_v | V | 2.279 (typical_mimff/27C/2.97V) | 2.311 (ff_mimss/27C/2.97V) |
| x2p_min_v | V | 1.473 (sf_mimss/27C/2.97V) | 1.486 (ff_mimff/27C/2.97V) |
| x2p_max_v | V | 1.908 (sf_mimss/27C/2.97V) | 1.941 (ff_mimff/27C/2.97V) |
| x2n_min_v | V | 1.46 (ff_mimss/27C/2.97V) | 1.479 (typical_mimff/27C/2.97V) |
| x2n_max_v | V | 1.906 (sf_mimss/27C/2.97V) | 1.943 (ff_mimff/27C/2.97V) |
| x1p_range_frac |  | 1.321 (ff/27C/2.97V) | 1.378 (typical_mimss/27C/2.97V) |
| x1n_range_frac |  | 1.314 (ff/27C/2.97V) | 1.385 (typical_mimss/27C/2.97V) |
| x2p_range_frac |  | 0.4982 (sf_mimss/27C/2.97V) | 0.5562 (ff_mimff/27C/2.97V) |
| x2n_range_frac |  | 0.4948 (sf_mimss/27C/2.97V) | 0.5583 (ff_mimff/27C/2.97V) |
| x1_min_v | V | -1.28 (ff_mimss/27C/2.97V) | -1.231 (typical_mimff/27C/2.97V) |
| x2_min_v | V | -0.3759 (ff_mimss/27C/2.97V) | -0.3502 (typical_mimff/27C/2.97V) |
| x1_max_v | V | 1.342 (typical_mimff/27C/2.97V) | 1.417 (ff_mimss/27C/2.97V) |
| x2_max_v | V | 0.3501 (typical_mimff/27C/2.97V) | 0.3762 (ff_mimss/27C/2.97V) |
| x1_vdd_frac |  | 0.9037 (typical_mimff/27C/2.97V) | 0.954 (ff_mimss/27C/2.97V) |
| x2_vdd_frac |  | 0.2358 (typical_mimff/27C/2.97V) | 0.2533 (ff_mimss/27C/2.97V) |
| idd_avg | mA | -0.6508 (ff/27C/2.97V) | -0.6456 (typical_mimff/27C/2.97V) |
| capture_end_s | ms | 4.01 (ff/27C/2.97V) | 4.01 (typical_mimss/27C/2.97V) |
| decision_error_flag |  | 0 (ff/27C/2.97V) | 0 (typical_mimss/27C/2.97V) |
| decision_error_max_abs_x2_v | mV | 0 (ff/27C/2.97V) | 0 (typical_mimss/27C/2.97V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | MISSING |
| typical/-40C/3.63V | MISSING |
| typical/27C/2.97V | 1.044 | 2.327 | 0.9703 | 2.281 | 1.477 | 1.91 | 1.474 | 1.91 | 1.344 | 1.349 | 0.5156 | 0.5166 | -1.238 | -0.359 | 1.357 | 0.3594 | 0.9135 | 0.242 | -0.6456 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical/27C/3.30V | MISSING |
| typical/27C/3.63V | MISSING |
| typical/125C/2.97V | MISSING |
| typical/125C/3.30V | MISSING |
| typical/125C/3.63V | MISSING |
| typical_mimff/-40C/2.97V | MISSING |
| typical_mimff/-40C/3.30V | MISSING |
| typical_mimff/-40C/3.63V | MISSING |
| typical_mimff/27C/2.97V | 1.048 | 2.32 | 0.9781 | 2.279 | 1.482 | 1.914 | 1.479 | 1.911 | 1.33 | 1.334 | 0.5242 | 0.5172 | -1.231 | -0.3502 | 1.342 | 0.3501 | 0.9037 | 0.2358 | -0.6456 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimff/27C/3.30V | MISSING |
| typical_mimff/27C/3.63V | MISSING |
| typical_mimff/125C/2.97V | MISSING |
| typical_mimff/125C/3.30V | MISSING |
| typical_mimff/125C/3.63V | MISSING |
| typical_mimss/-40C/2.97V | MISSING |
| typical_mimss/-40C/3.30V | MISSING |
| typical_mimss/-40C/3.63V | MISSING |
| typical_mimss/27C/2.97V | 1.032 | 2.344 | 0.9524 | 2.291 | 1.473 | 1.909 | 1.463 | 1.909 | 1.378 | 1.385 | 0.5132 | 0.5137 | -1.258 | -0.3673 | 1.392 | 0.3676 | 0.9372 | 0.2476 | -0.6456 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| typical_mimss/27C/3.30V | MISSING |
| typical_mimss/27C/3.63V | MISSING |
| typical_mimss/125C/2.97V | MISSING |
| typical_mimss/125C/3.30V | MISSING |
| typical_mimss/125C/3.63V | MISSING |
| ff/-40C/2.97V | MISSING |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | MISSING |
| ff/27C/2.97V | 1.039 | 2.342 | 0.9616 | 2.307 | 1.482 | 1.939 | 1.474 | 1.938 | 1.321 | 1.314 | 0.5518 | 0.5503 | -1.267 | -0.3663 | 1.38 | 0.3657 | 0.9295 | 0.2466 | -0.6508 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | MISSING |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | MISSING |
| ff_mimff/-40C/2.97V | MISSING |
| ff_mimff/-40C/3.30V | MISSING |
| ff_mimff/-40C/3.63V | MISSING |
| ff_mimff/27C/2.97V | 1.049 | 2.349 | 0.9592 | 2.301 | 1.486 | 1.941 | 1.469 | 1.943 | 1.333 | 1.319 | 0.5562 | 0.5583 | -1.252 | -0.3536 | 1.389 | 0.3545 | 0.9356 | 0.2387 | -0.6508 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| ff_mimff/27C/3.30V | MISSING |
| ff_mimff/27C/3.63V | MISSING |
| ff_mimff/125C/2.97V | MISSING |
| ff_mimff/125C/3.30V | MISSING |
| ff_mimff/125C/3.63V | MISSING |
| ff_mimss/-40C/2.97V | MISSING |
| ff_mimss/-40C/3.30V | MISSING |
| ff_mimss/-40C/3.63V | MISSING |
| ff_mimss/27C/2.97V | 1.032 | 2.361 | 0.9438 | 2.311 | 1.478 | 1.936 | 1.46 | 1.938 | 1.356 | 1.348 | 0.5468 | 0.5495 | -1.28 | -0.3759 | 1.417 | 0.3762 | 0.954 | 0.2533 | -0.6508 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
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
| sf_mimss/27C/2.97V | 1.031 | 2.336 | 0.9649 | 2.289 | 1.473 | 1.908 | 1.471 | 1.906 | 1.326 | 1.325 | 0.4982 | 0.4948 | -1.259 | -0.3678 | 1.371 | 0.3691 | 0.9232 | 0.2486 | -0.646 | 4.01 | 0 | 0 | x1p_range_frac, x1n_range_frac, x1_vdd_frac |  |
| sf_mimss/27C/3.30V | MISSING |
| sf_mimss/27C/3.63V | MISSING |
| sf_mimss/125C/2.97V | MISSING |
| sf_mimss/125C/3.30V | MISSING |
| sf_mimss/125C/3.63V | MISSING |

## Run problems

- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.3)
- missing point ('typical', -40, 3.63)
- missing point ('typical', 27, 3.3)
- missing point ('typical', 27, 3.63)
- missing point ('typical', 125, 2.97)
- missing point ('typical', 125, 3.3)
- missing point ('typical', 125, 3.63)
- missing point ('typical_mimff', -40, 2.97)
- missing point ('typical_mimff', -40, 3.3)
- missing point ('typical_mimff', -40, 3.63)
- missing point ('typical_mimff', 27, 3.3)
- missing point ('typical_mimff', 27, 3.63)
- missing point ('typical_mimff', 125, 2.97)
- missing point ('typical_mimff', 125, 3.3)
- missing point ('typical_mimff', 125, 3.63)
- missing point ('typical_mimss', -40, 2.97)
- missing point ('typical_mimss', -40, 3.3)
- missing point ('typical_mimss', -40, 3.63)
- missing point ('typical_mimss', 27, 3.3)
- missing point ('typical_mimss', 27, 3.63)
- missing point ('typical_mimss', 125, 2.97)
- missing point ('typical_mimss', 125, 3.3)
- missing point ('typical_mimss', 125, 3.63)
- missing point ('ff', -40, 2.97)
- missing point ('ff', -40, 3.3)
- missing point ('ff', -40, 3.63)
- missing point ('ff', 27, 3.3)
- missing point ('ff', 27, 3.63)
- missing point ('ff', 125, 2.97)
- missing point ('ff', 125, 3.3)
- missing point ('ff', 125, 3.63)
- missing point ('ff_mimff', -40, 2.97)
- missing point ('ff_mimff', -40, 3.3)
- missing point ('ff_mimff', -40, 3.63)
- missing point ('ff_mimff', 27, 3.3)
- missing point ('ff_mimff', 27, 3.63)
- missing point ('ff_mimff', 125, 2.97)
- missing point ('ff_mimff', 125, 3.3)
- missing point ('ff_mimff', 125, 3.63)
- missing point ('ff_mimss', -40, 2.97)
- missing point ('ff_mimss', -40, 3.3)
- missing point ('ff_mimss', -40, 3.63)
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
- missing point ('sf_mimss', 27, 3.3)
- missing point ('sf_mimss', 27, 3.63)
- missing point ('sf_mimss', 125, 2.97)
- missing point ('sf_mimss', 125, 3.3)
- missing point ('sf_mimss', 125, 3.63)
