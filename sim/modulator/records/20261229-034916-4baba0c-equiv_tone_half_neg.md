# equiv_tone_half_neg anchor-points record 20261229-034916-4baba0c-equiv_tone_half_neg

- **Deck**: `sd_mod` (reference, transistor clock generator) beside `sd_mod_fast` (ideal phases) in one transient on the row 2.9 drive, a 1 kHz differential sine of 1.6 V peak from a falling zero crossing at the reset release, for the tone's first half-wave, the negative one: 2048 clocks (500 µs) from reset through the -1.6 V peak to the next zero crossing. This is the drive of `equiv_tone_half` at a 180 deg start phase from reset, not its second half-wave, which follows 2048 clocks of the loop's history. The waveform is decimated by 2: every 2-th solver sample (largest step 0.25 ns) leaves the fleet, so the envelopes, the strobe timing and the `x2` samples about each strobe are taken at 0.5 ns resolution; of the comparators' internal nodes only the tail nodes are exported.
- **Verdict**: FAIL (3/3 points, 3 with a missed limit, 0 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: not_comparable)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner match, binary mismatch); klt `0.10.15.dev766+gf8010b904faa`
- **Batch job**: `klt-sim-5d8e8fc79b8d`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: `mimcap_typical`
- **Grid**: three anchor points (typical/27C/3.30V, ss/125C/2.97V, ff/-40C/3.63V); not the 45-point grid

- `sim/modulator/testbench/equiv_tone_neg.spice` sha256 `493b8a5ac43ea0ad95f19a5b423392420d9340c9f4669507daaa569edeebab9d`
- `sim/modulator/testbench/sd_mod_ideal_clk.spice` sha256 `4417eecbd65cb1d3629fe6e1ffd12f3990e5b8184e688e970119ecb2e83f8623`
- `design/netlist/sd_mod.spice` sha256 `a0d0b87eb43c458f5beae54b575e5676f38dca5a6fb67035dad67c5e811da6b8`
- Grading request `sim/modulator/testbench/equiv_tone_half_neg.request.json` sha256 `f987102886def4417092738fb5ff30c540d3c817e9c4528942755eb6b42f7457`

## Limits

| Figure | Unit | Min | Max |
|---|---|---:|---:|
| clocks |  | 2048 | 2048 |
| x1_diff_max_v | mV |  | 1 |
| x2_diff_max_v | mV |  | 1 |
| ref_unresolved |  |  | 0 |
| fast_unresolved |  |  | 0 |
| ref_decision_errors |  |  | 0 |
| fast_decision_errors |  |  | 0 |
| first_mismatch_abs_x2_v | mV |  | 5 |
| x1p_envelope_diff_frac |  |  | 0.05 |
| x1n_envelope_diff_frac |  |  | 0.05 |
| x2p_envelope_diff_frac |  |  | 0.05 |
| x2n_envelope_diff_frac |  |  | 0.05 |
| x1_envelope_diff_frac |  |  | 0.05 |
| x2_envelope_diff_frac |  |  | 0.05 |

## Range over the grid

| Figure | Unit | Min (point) | Max (point) |
|---|---|---|---|
| clocks |  | 2048 (ff/-40C/3.63V) | 2048 (typical/27C/3.30V) |
| matched_clocks |  | 39 (ss/125C/2.97V) | 306 (typical/27C/3.30V) |
| x1_diff_max_v | mV | 0.142 (typical/27C/3.30V) | 0.6423 (ss/125C/2.97V) |
| x2_diff_max_v | mV | 0.4854 (ff/-40C/3.63V) | 2.246 (ss/125C/2.97V) |
| decision_mismatches |  | 351 (typical/27C/3.30V) | 428 (ss/125C/2.97V) |
| ref_unresolved |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| fast_unresolved |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_decision_errors |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| fast_decision_errors |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| first_mismatch_abs_x2_v | mV | 0.444 (ff/-40C/3.63V) | 1.436 (ss/125C/2.97V) |
| ref_error_max_abs_x2_v | mV | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_error_repeats |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_error_reversals |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_error_unclassified |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_reversal_min_abs_x2_v | mV | 5.012 (typical/27C/3.30V) | 5.037 (ss/125C/2.97V) |
| strobe_lag_min_s | ns | -2.73 (ff/-40C/3.63V) | 4.853 (ss/125C/2.97V) |
| strobe_lag_max_s | ns | -2.563 (ff/-40C/3.63V) | 5.096 (ss/125C/2.97V) |
| ref_errors_at_m4ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_m2ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_m1ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_0ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_p1ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_p2ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_p4ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_errors_at_p8ns |  | 0 (ff/-40C/3.63V) | 0 (typical/27C/3.30V) |
| ref_x2_move_max_v | mV | 11.33 (ss/125C/2.97V) | 13.04 (ff/-40C/3.63V) |
| fast_x2_move_max_v | mV | 11.72 (ss/125C/2.97V) | 12.75 (ff/-40C/3.63V) |
| ref_x2_cm_min_v | V | 1.598 (ff/-40C/3.63V) | 1.636 (ss/125C/2.97V) |
| ref_x2_cm_max_v | V | 1.648 (ff/-40C/3.63V) | 1.678 (typical/27C/3.30V) |
| fast_x2_cm_min_v | V | 1.623 (ff/-40C/3.63V) | 1.639 (ss/125C/2.97V) |
| fast_x2_cm_max_v | V | 1.641 (ff/-40C/3.63V) | 1.645 (ss/125C/2.97V) |
| ref_tail_before_min_v | V | 0.9783 (ff/-40C/3.63V) | 1.007 (ss/125C/2.97V) |
| ref_tail_before_max_v | V | 0.9905 (ff/-40C/3.63V) | 1.023 (ss/125C/2.97V) |
| fast_tail_before_min_v | V | 0.9924 (typical/27C/3.30V) | 1.017 (ff/-40C/3.63V) |
| fast_tail_before_max_v | V | 1.004 (typical/27C/3.30V) | 1.032 (ff/-40C/3.63V) |
| x1p_envelope_diff_v | mV | 9.665 (ss/125C/2.97V) | 125.9 (ff/-40C/3.63V) |
| x1n_envelope_diff_v | mV | 2.816 (ss/125C/2.97V) | 80.45 (ff/-40C/3.63V) |
| x2p_envelope_diff_v | mV | 26.63 (ss/125C/2.97V) | 137 (ff/-40C/3.63V) |
| x2n_envelope_diff_v | mV | 18.87 (ss/125C/2.97V) | 117.9 (ff/-40C/3.63V) |
| x1_envelope_diff_v | mV | 7.985 (ss/125C/2.97V) | 46.57 (ff/-40C/3.63V) |
| x2_envelope_diff_v | mV | 8.962 (typical/27C/3.30V) | 18.93 (ss/125C/2.97V) |
| x1p_envelope_diff_frac |  | 0.00835 (ss/125C/2.97V) | 0.101 (ff/-40C/3.63V) |
| x1n_envelope_diff_frac |  | 0.002432 (ss/125C/2.97V) | 0.06081 (ff/-40C/3.63V) |
| x2p_envelope_diff_frac |  | 0.05989 (typical/27C/3.30V) | 0.3349 (ff/-40C/3.63V) |
| x2n_envelope_diff_frac |  | 0.0394 (ss/125C/2.97V) | 0.2541 (ff/-40C/3.63V) |
| x1_envelope_diff_frac |  | 0.00345 (ss/125C/2.97V) | 0.01813 (ff/-40C/3.63V) |
| x2_envelope_diff_frac |  | 0.01255 (typical/27C/3.30V) | 0.02892 (ss/125C/2.97V) |

## Every point

| Point | clocks | matched_clocks | x1_diff_max_v (mV) | x2_diff_max_v (mV) | decision_mismatches | ref_unresolved | fast_unresolved | ref_decision_errors | fast_decision_errors | first_mismatch_abs_x2_v (mV) | ref_error_max_abs_x2_v (mV) | ref_error_repeats | ref_error_reversals | ref_error_unclassified | ref_reversal_min_abs_x2_v (mV) | strobe_lag_min_s (ns) | strobe_lag_max_s (ns) | ref_errors_at_m4ns | ref_errors_at_m2ns | ref_errors_at_m1ns | ref_errors_at_0ns | ref_errors_at_p1ns | ref_errors_at_p2ns | ref_errors_at_p4ns | ref_errors_at_p8ns | ref_x2_move_max_v (mV) | fast_x2_move_max_v (mV) | ref_x2_cm_min_v (V) | ref_x2_cm_max_v (V) | fast_x2_cm_min_v (V) | fast_x2_cm_max_v (V) | ref_tail_before_min_v (V) | ref_tail_before_max_v (V) | fast_tail_before_min_v (V) | fast_tail_before_max_v (V) | x1p_envelope_diff_v (mV) | x1n_envelope_diff_v (mV) | x2p_envelope_diff_v (mV) | x2n_envelope_diff_v (mV) | x1_envelope_diff_v (mV) | x2_envelope_diff_v (mV) | x1p_envelope_diff_frac | x1n_envelope_diff_frac | x2p_envelope_diff_frac | x2n_envelope_diff_frac | x1_envelope_diff_frac | x2_envelope_diff_frac | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/27C/3.30V | 2048 | 306 | 0.142 | 1.284 | 351 | 0 | 0 | 0 | 0 | 0.6565 | 0 | 0 | 0 | 0 | 5.012 | -0.1384 | 0.1146 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12.49 | 12.58 | 1.634 | 1.678 | 1.634 | 1.644 | 0.9952 | 1.009 | 0.9924 | 1.004 | 29.58 | 5.399 | 28.28 | 34.31 | 24.18 | 8.962 | 0.02327 | 0.004415 | 0.05989 | 0.06848 | 0.009697 | 0.01255 | x2_diff_max_v, x2p_envelope_diff_frac, x2n_envelope_diff_frac | nonconvergence, dc_homotopy_recovery |
| ss/125C/2.97V | 2048 | 39 | 0.6423 | 2.246 | 428 | 0 | 0 | 0 | 0 | 1.436 | 0 | 0 | 0 | 0 | 5.037 | 4.853 | 5.096 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11.33 | 11.72 | 1.636 | 1.669 | 1.639 | 1.645 | 1.007 | 1.023 | 1.014 | 1.022 | 9.665 | 2.816 | 26.63 | 18.87 | 7.985 | 18.93 | 0.00835 | 0.002432 | 0.06064 | 0.0394 | 0.00345 | 0.02892 | x2_diff_max_v, x2p_envelope_diff_frac |  |
| ff/-40C/3.63V | 2048 | 169 | 0.2026 | 0.4854 | 377 | 0 | 0 | 0 | 0 | 0.444 | 0 | 0 | 0 | 0 | 5.027 | -2.73 | -2.563 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13.04 | 12.75 | 1.598 | 1.648 | 1.623 | 1.641 | 0.9783 | 0.9905 | 1.017 | 1.032 | 125.9 | 80.45 | 137 | 117.9 | 46.57 | 10.42 | 0.101 | 0.06081 | 0.3349 | 0.2541 | 0.01813 | 0.01384 | x1p_envelope_diff_frac, x1n_envelope_diff_frac, x2p_envelope_diff_frac, x2n_envelope_diff_frac | nonconvergence, dc_homotopy_recovery |

## Waveform digests (not committed)

- ff/3.630V/-40C: `cac9299b6e5d875633deb8ff8d06ef6e1f609752e00c8e46fed5a23399fdba72`
- ss/2.970V/125C: `66142db9453cce79ed00240ee91b922aaffb0b91567a8db610572f01448d55a6`
- typical/3.300V/27C: `81de334f06207c2a311ada79b8261e857a96d5a39c7d767d66d50c2f5c598188`
