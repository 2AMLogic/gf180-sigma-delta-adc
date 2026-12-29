# ref_swing_tone reference-window record 20261229-234235-fefcb70-ref_swing_tone

- **Deck**: `sd_mod`, the reference modulator with its transistor clock generator, on the `swing_tone` drive over the first 2048 clocks from reset at a 0.25 ns largest step. An envelope over part of a capture can only be smaller than over all of it: a fraction over the limit here is a miss of `sd_mod` itself, and a point with no missed fraction is **not** a pass.
- **OTA range input**: `20261226-065003-bd63c20-ota_range.report.json.gz` sha256 `926eff934ccfff3ce344a13bb01e9475b4a79544a18041f05cc1c78d95cf7043`
- **Decision probe**: the probe compares `q > VDD/2` with the sign of `x2` from 100 to 140 ns of each clock when `|x2|` exceeds 5 mV. A resolved decision requires a separate rail validity check and the input at the strobe. `decision_error_flag` is the maximum windowed disagreement and `decision_error_max_abs_x2_v` is the maximum of that signal times `|x2|`. These maxima give no count of individual clocks.
- **Late-window threshold disagreements by point**: 4 without, 0 with, 15 unmeasured or incomplete
- **Verdict**: FAIL (4/19 points, 4 with a missed limit, 15 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner mismatch, binary mismatch); klt `0.10.16.dev523+ga2ac7af09349`
- **Batch job**: `klt-sim-10766958a410`
- **Requested model sections**: MOS `ss` / `fs` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_ss`, `mimcap_typical`
- **Grid**: the 19 points of the request, where `reduced_deck_bound` leaves the reduced deck's verdict open; not the 135-point grid

- `sim/modulator/testbench/ref_swing_tone.spice` sha256 `b56a6dc9c2d97bdcec9583663173826a8053ca03db27d6f46a363f99d83b95da`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/ref_swing_tone.request.json` sha256 `446f5a3fcc5751e665f712b701203b794c1c0c7d0df8352abbd44ce23031b479`; run request `sim/modulator/testbench/ref_swing_tone_ssfs4.request.json` sha256 `a54fe34fadea9a70ecf11094686cfed7950bb9bc45696bcb372fe132ef855b3f` (batch and corners differ only)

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
| capture_end_s | ms | 0.509786 |  |

## Range over the grid

| Figure | Unit | Min (point) | Max (point) |
|---|---|---|---|
| x1p_min_v | V | 0.9903 (fs/-40C/3.63V) | 1.056 (fs/27C/3.63V) |
| x1p_max_v | V | 2.074 (fs/-40C/3.63V) | 2.137 (fs/27C/3.63V) |
| x1n_min_v | V | 1.181 (ss_mimss/-40C/3.63V) | 1.231 (fs/27C/3.63V) |
| x1n_max_v | V | 2.266 (fs/-40C/3.63V) | 2.338 (fs/27C/3.63V) |
| x2p_min_v | V | 1.425 (fs/-40C/3.63V) | 1.485 (fs/27C/3.63V) |
| x2p_max_v | V | 1.864 (ss_mimss/-40C/3.63V) | 1.948 (fs/27C/3.63V) |
| x2n_min_v | V | 1.454 (fs/-40C/3.63V) | 1.49 (fs/27C/3.63V) |
| x2n_max_v | V | 1.851 (ss_mimss/-40C/3.63V) | 1.928 (fs/27C/3.63V) |
| x1p_range_frac |  | 0.6781 (fs/27C/3.63V) | 0.7749 (fs/-40C/3.63V) |
| x1n_range_frac |  | 0.7075 (ss_mimss/27C/3.63V) | 0.7855 (fs/27C/3.63V) |
| x2p_range_frac |  | 0.2555 (ss_mimss/27C/3.63V) | 0.3399 (fs/27C/3.63V) |
| x2n_range_frac |  | 0.2325 (ss_mimss/-40C/3.63V) | 0.3175 (fs/27C/3.63V) |
| x1_min_v | V | -1.28 (fs/27C/3.63V) | -1.243 (ss_mimss/27C/3.63V) |
| x2_min_v | V | -0.3676 (ss_mimss/-40C/3.63V) | -0.3526 (ss_mimss/27C/3.63V) |
| x1_max_v | V | 0.884 (ss_mimss/27C/3.63V) | 0.9092 (ss_mimss/-40C/3.63V) |
| x2_max_v | V | 0.3015 (ss_mimss/27C/3.63V) | 0.3099 (ss_mimss/-40C/3.63V) |
| x1_vdd_frac |  | 0.6846 (ss_mimss/27C/3.63V) | 0.7051 (fs/27C/3.63V) |
| x2_vdd_frac |  | 0.1943 (ss_mimss/27C/3.63V) | 0.2025 (ss_mimss/-40C/3.63V) |
| idd_avg | mA | -0.7086 (fs/27C/3.63V) | -0.699 (ss_mimss/-40C/3.63V) |
| capture_end_s | ms | 0.5098 (fs/-40C/3.63V) | 0.5098 (ss_mimss/27C/3.63V) |
| decision_error_flag |  | 0 (fs/-40C/3.63V) | 0 (ss_mimss/27C/3.63V) |
| decision_error_max_abs_x2_v | mV | 0 (fs/-40C/3.63V) | 0 (ss_mimss/27C/3.63V) |

## Every point

| Point | x1p_min_v (V) | x1p_max_v (V) | x1n_min_v (V) | x1n_max_v (V) | x2p_min_v (V) | x2p_max_v (V) | x2n_min_v (V) | x2n_max_v (V) | x1p_range_frac | x1n_range_frac | x2p_range_frac | x2n_range_frac | x1_min_v (V) | x2_min_v (V) | x1_max_v (V) | x2_max_v (V) | x1_vdd_frac | x2_vdd_frac | idd_avg (mA) | capture_end_s (ms) | decision_error_flag | decision_error_max_abs_x2_v (mV) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/27C/3.63V | MISSING |
| typical_mimff/-40C/3.63V | MISSING |
| typical_mimff/27C/3.63V | MISSING |
| typical_mimss/27C/3.63V | MISSING |
| ss/-40C/3.63V | MISSING |
| ss/27C/3.63V | MISSING |
| ss_mimff/-40C/3.63V | MISSING |
| ss_mimff/27C/3.63V | MISSING |
| ss_mimss/-40C/3.63V | 0.9952 | 2.091 | 1.181 | 2.272 | 1.426 | 1.864 | 1.457 | 1.851 | 0.7566 | 0.7187 | 0.259 | 0.2325 | -1.26 | -0.3676 | 0.9092 | 0.3099 | 0.6941 | 0.2025 | -0.699 | 0.5098 | 0 | 0 | x1p_range_frac, x1n_range_frac | nonconvergence, dc_homotopy_recovery |
| ss_mimss/27C/3.63V | 1.022 | 2.088 | 1.204 | 2.269 | 1.452 | 1.874 | 1.48 | 1.86 | 0.717 | 0.7075 | 0.2555 | 0.2396 | -1.243 | -0.3526 | 0.884 | 0.3015 | 0.6846 | 0.1943 | -0.7018 | 0.5098 | 0 | 0 | x1p_range_frac, x1n_range_frac | nonconvergence, dc_homotopy_recovery |
| fs/-40C/3.63V | 0.9903 | 2.074 | 1.183 | 2.266 | 1.425 | 1.875 | 1.454 | 1.862 | 0.7749 | 0.7234 | 0.2644 | 0.249 | -1.27 | -0.367 | 0.8893 | 0.3076 | 0.6996 | 0.2022 | -0.7064 | 0.5098 | 0 | 0 | x1p_range_frac, x1n_range_frac | nonconvergence, dc_homotopy_recovery |
| fs/27C/3.63V | 1.056 | 2.137 | 1.231 | 2.338 | 1.485 | 1.948 | 1.49 | 1.928 | 0.6781 | 0.7855 | 0.3399 | 0.3175 | -1.28 | -0.3634 | 0.889 | 0.3062 | 0.7051 | 0.2002 | -0.7086 | 0.5098 | 0 | 0 | x1n_range_frac, x1_vdd_frac | nonconvergence, dc_homotopy_recovery |
| fs_mimff/-40C/3.63V | MISSING |
| fs_mimff/27C/3.63V | MISSING |
| fs_mimss/27C/3.63V | MISSING |
| sf/27C/3.63V | MISSING |
| sf_mimff/-40C/3.63V | MISSING |
| sf_mimff/27C/3.63V | MISSING |
| sf_mimss/27C/3.63V | MISSING |

## Run problems

- missing point ('typical', 27, 3.63)
- missing point ('typical_mimff', -40, 3.63)
- missing point ('typical_mimff', 27, 3.63)
- missing point ('typical_mimss', 27, 3.63)
- missing point ('ss', -40, 3.63)
- missing point ('ss', 27, 3.63)
- missing point ('ss_mimff', -40, 3.63)
- missing point ('ss_mimff', 27, 3.63)
- missing point ('fs_mimff', -40, 3.63)
- missing point ('fs_mimff', 27, 3.63)
- missing point ('fs_mimss', 27, 3.63)
- missing point ('sf', 27, 3.63)
- missing point ('sf_mimff', -40, 3.63)
- missing point ('sf_mimff', 27, 3.63)
- missing point ('sf_mimss', 27, 3.63)
