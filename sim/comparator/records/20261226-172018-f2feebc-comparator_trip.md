# comparator_trip PVT record 20261226-172018-f2feebc-comparator_trip

- **Deck**: two `sd_comparator` instances share one input. DUT `a` takes the ideal 0.5 ns strobe of `comparator.spice`; DUT `b` takes `phi1` of `sd_clkgen` on the modulator benches' clock, loaded with 200 fF per output (the clkgen bench's load, not the modulator's switch gates). Each trial is two overdrive cycles at -0.3 V (`up`, prior decision 0) or +0.3 V (`dn`, prior decision 1), then two at one test level; `q` is read after the second overdrive cycle, the first test cycle (`trip`) and the second (`repeat`, a same-input prior). Levels step by 0.5 mV over -10 to +10 mV. `_hold_v` and `_reverse_v` bracket the first change of decision in trial order; `n/a` marks a side outside the tested levels, and `_open_sides` counts them. The offset and hysteresis intervals use the end of the range on an open side. The input is an ideal source at VCM: the kickback of a regenerating latch onto the integrator is not in this bench, and the real-clock loop's decision errors (`equiv_dc`) are not bounded by it.
- **Verdict**: FAIL (5/45 points, 1 with a missed limit, 40 run problems)
- **Evidence class**: transistor-level ngspice, pre-layout schematic netlist
- **PDK**: gf180mcuD, `"open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7"` (worker stamp vs client: match)
- **Simulator**: ngspice 47 on the worker host (worker build vs client: banner mismatch, binary mismatch); klt `0.10.13.dev186+gff661cccc4b3`
- **Batch job**: `klt-sim-0d4f6559adc9`
- **Requested model sections**: MOS `typical` (tt) / `ff` / `ss` / `fs` / `sf` from `libs.tech/ngspice/sm141064.ngspice` with `design.ngspice`; MIM: none (no capacitor model instantiated; bench loads are ideal)
- **Grid**: process x (-40, 27, 125) C x (2.97, 3.30, 3.63) V

- `sim/comparator/testbench/comparator_trip.spice` sha256 `97dda6b4a619634f84efbc5427c4a1ac90b42d62cebaf333fc29da0d21e53b9f`
- `design/netlist/sd_clkgen.spice` sha256 `6c9724ef10214ab213046c860fb43f90126b955f550c66eab864384dd5212996`
- `design/netlist/sd_comparator.spice` sha256 `8f24e09150453f91dc8bc464b2a866c2561716e80faaf0ffe2a727ce589e8ba5`
- Grading request `sim/comparator/testbench/comparator_trip.request.json` sha256 `d30118c60f0a58db32415d550f776b756adc77236d87c227934f1437961bbeb3`

## Limits

| Figure | Unit | Min | Max |
|---|---|---:|---:|
| a_up_prior_failures |  | 0 | 0 |
| a_dn_prior_failures |  | 0 | 0 |
| b_up_prior_failures |  | 0 | 0 |
| b_dn_prior_failures |  | 0 | 0 |
| a_up_trip_error_max_v | mV |  | 1 |
| a_dn_trip_error_max_v | mV |  | 1 |
| b_up_trip_error_max_v | mV |  | 1 |
| b_dn_trip_error_max_v | mV |  | 1 |
| a_up_repeat_error_max_v | mV |  | 1 |
| a_dn_repeat_error_max_v | mV |  | 1 |
| b_up_repeat_error_max_v | mV |  | 1 |
| b_dn_repeat_error_max_v | mV |  | 1 |
| a_offset_lo_v | mV | -1 |  |
| b_offset_lo_v | mV | -1 |  |
| a_offset_hi_v | mV |  | 1 |
| b_offset_hi_v | mV |  | 1 |
| a_hysteresis_lo_v | mV | -1 |  |
| b_hysteresis_lo_v | mV | -1 |  |
| a_hysteresis_hi_v | mV |  | 1 |
| b_hysteresis_hi_v | mV |  | 1 |
| a_open_sides |  |  | 0 |
| b_open_sides |  |  | 0 |

## Range over the grid

| Figure | Unit | Min (point) | Max (point) |
|---|---|---|---|
| a_up_hold_v | mV | -5 (ff/-40C/2.97V) | 0 (typical/125C/3.30V) |
| a_up_reverse_v | mV | -4.5 (ff/-40C/2.97V) | 0.5 (typical/125C/3.30V) |
| a_dn_hold_v | mV | 0 (typical/125C/3.63V) | 4 (ff/-40C/2.97V) |
| a_dn_reverse_v | mV | -0.5 (typical/125C/3.63V) | 3.5 (ff/-40C/2.97V) |
| b_up_hold_v | mV | -0.5 (ff/-40C/2.97V) | 0 (typical/-40C/3.63V) |
| b_up_reverse_v | mV | 0 (ff/-40C/2.97V) | 0.5 (typical/-40C/3.63V) |
| b_dn_hold_v | mV | 0 (typical/27C/3.63V) | 0.5 (typical/125C/3.30V) |
| b_dn_reverse_v | mV | -0.5 (typical/27C/3.63V) | 0 (typical/125C/3.30V) |
| a_up_prior_failures |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| a_dn_prior_failures |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| b_up_prior_failures |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| b_dn_prior_failures |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| a_up_trip_error_max_v | mV | 0 (typical/-40C/3.63V) | 6.5 (ff/-40C/2.97V) |
| a_dn_trip_error_max_v | mV | 0 (typical/-40C/3.63V) | 3.5 (ff/-40C/2.97V) |
| b_up_trip_error_max_v | mV | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| b_dn_trip_error_max_v | mV | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| a_up_repeat_error_max_v | mV | 0 (typical/-40C/3.63V) | 4 (ff/-40C/2.97V) |
| a_dn_repeat_error_max_v | mV | 0 (typical/-40C/3.63V) | 4 (ff/-40C/2.97V) |
| b_up_repeat_error_max_v | mV | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| b_dn_repeat_error_max_v | mV | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| a_up_repeat_reverts |  | 0 (typical/125C/3.30V) | 14 (ff/-40C/2.97V) |
| a_dn_repeat_reverts |  | 0 (typical/125C/3.30V) | 11 (ff/-40C/2.97V) |
| b_up_repeat_reverts |  | 0 (typical/-40C/3.63V) | 1 (typical/125C/3.63V) |
| b_dn_repeat_reverts |  | 1 (ff/-40C/2.97V) | 1 (typical/125C/3.63V) |
| a_offset_lo_v | mV | -0.75 (ff/-40C/2.97V) | 0 (typical/125C/3.30V) |
| b_offset_lo_v | mV | -0.5 (typical/27C/3.63V) | 0 (typical/-40C/3.63V) |
| a_offset_hi_v | mV | -0.25 (ff/-40C/2.97V) | 0.5 (typical/125C/3.30V) |
| b_offset_hi_v | mV | 0 (typical/27C/3.63V) | 0.5 (typical/-40C/3.63V) |
| a_hysteresis_lo_v | mV | -9 (ff/-40C/2.97V) | -0.5 (typical/125C/3.63V) |
| b_hysteresis_lo_v | mV | -1 (ff/-40C/2.97V) | -0.5 (typical/125C/3.63V) |
| a_hysteresis_hi_v | mV | -8 (ff/-40C/2.97V) | 0.5 (typical/125C/3.63V) |
| b_hysteresis_hi_v | mV | 0 (ff/-40C/2.97V) | 0.5 (typical/125C/3.63V) |
| a_open_sides |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| b_open_sides |  | 0 (ff/-40C/2.97V) | 0 (typical/125C/3.63V) |
| strobe_a_rise_s | ns | 0.4 (ff/-40C/2.97V) | 0.4 (typical/125C/3.63V) |
| strobe_b_lag_s | ns | 6.317 (typical/-40C/3.63V) | 10.11 (typical/125C/3.30V) |
| strobe_b_rise_s | ns | 0.1611 (ff/-40C/2.97V) | 0.3286 (typical/125C/3.63V) |
| strobe_b_high_s | ns | 115.5 (typical/125C/3.30V) | 118 (typical/-40C/3.63V) |

## Every point

| Point | a_up_hold_v (mV) | a_up_reverse_v (mV) | a_dn_hold_v (mV) | a_dn_reverse_v (mV) | b_up_hold_v (mV) | b_up_reverse_v (mV) | b_dn_hold_v (mV) | b_dn_reverse_v (mV) | a_up_prior_failures | a_dn_prior_failures | b_up_prior_failures | b_dn_prior_failures | a_up_trip_error_max_v (mV) | a_dn_trip_error_max_v (mV) | b_up_trip_error_max_v (mV) | b_dn_trip_error_max_v (mV) | a_up_repeat_error_max_v (mV) | a_dn_repeat_error_max_v (mV) | b_up_repeat_error_max_v (mV) | b_dn_repeat_error_max_v (mV) | a_up_repeat_reverts | a_dn_repeat_reverts | b_up_repeat_reverts | b_dn_repeat_reverts | a_offset_lo_v (mV) | b_offset_lo_v (mV) | a_offset_hi_v (mV) | b_offset_hi_v (mV) | a_hysteresis_lo_v (mV) | b_hysteresis_lo_v (mV) | a_hysteresis_hi_v (mV) | b_hysteresis_hi_v (mV) | a_open_sides | b_open_sides | strobe_a_rise_s (ns) | strobe_b_lag_s (ns) | strobe_b_rise_s (ns) | strobe_b_high_s (ns) | Missed | Diagnostics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| typical/-40C/2.97V | MISSING |
| typical/-40C/3.30V | MISSING |
| typical/-40C/3.63V | -0.5 | 0 | 0.5 | 0 | 0 | 0.5 | 0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 1 | -0.25 | 0 | 0.25 | 0.5 | -1 | -0.5 | 0 | 0.5 | 0 | 0 | 0.4 | 6.317 | 0.1875 | 118 |  | nonconvergence, dc_homotopy_recovery |
| typical/27C/2.97V | MISSING |
| typical/27C/3.30V | MISSING |
| typical/27C/3.63V | -0.5 | 0 | 0.5 | 0 | -0.5 | 0 | 0 | -0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | -0.25 | -0.5 | 0.25 | 0 | -1 | -0.5 | 0 | 0.5 | 0 | 0 | 0.4 | 7.581 | 0.2281 | 117.1 |  | nonconvergence, dc_homotopy_recovery |
| typical/125C/2.97V | MISSING |
| typical/125C/3.30V | 0 | 0.5 | 0.5 | 0 | -0.5 | 0 | 0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | -0.25 | 0.5 | 0.25 | -0.5 | -1 | 0.5 | 0 | 0 | 0 | 0.4 | 10.11 | 0.2413 | 115.5 |  | nonconvergence, dc_homotopy_recovery |
| typical/125C/3.63V | -0.5 | 0 | 0 | -0.5 | -0.5 | 0 | 0 | -0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | -0.5 | -0.5 | 0 | 0 | -0.5 | -0.5 | 0.5 | 0.5 | 0 | 0 | 0.4 | 9.267 | 0.3286 | 116.1 |  | nonconvergence, dc_homotopy_recovery |
| ff/-40C/2.97V | -5 | -4.5 | 4 | 3.5 | -0.5 | 0 | 0.5 | 0 | 0 | 0 | 0 | 0 | 6.5 | 3.5 | 0 | 0 | 4 | 4 | 0 | 0 | 14 | 11 | 1 | 1 | -0.75 | -0.25 | -0.25 | 0.25 | -9 | -1 | -8 | 0 | 0 | 0 | 0.4 | 6.506 | 0.1611 | 117.8 | a_up_trip_error_max_v, a_dn_trip_error_max_v, a_up_repeat_error_max_v, a_dn_repeat_error_max_v, a_hysteresis_lo_v | nonconvergence, dc_homotopy_recovery |
| ff/-40C/3.30V | MISSING |
| ff/-40C/3.63V | MISSING |
| ff/27C/2.97V | MISSING |
| ff/27C/3.30V | MISSING |
| ff/27C/3.63V | MISSING |
| ff/125C/2.97V | MISSING |
| ff/125C/3.30V | MISSING |
| ff/125C/3.63V | MISSING |
| ss/-40C/2.97V | MISSING |
| ss/-40C/3.30V | MISSING |
| ss/-40C/3.63V | MISSING |
| ss/27C/2.97V | MISSING |
| ss/27C/3.30V | MISSING |
| ss/27C/3.63V | MISSING |
| ss/125C/2.97V | MISSING |
| ss/125C/3.30V | MISSING |
| ss/125C/3.63V | MISSING |
| fs/-40C/2.97V | MISSING |
| fs/-40C/3.30V | MISSING |
| fs/-40C/3.63V | MISSING |
| fs/27C/2.97V | MISSING |
| fs/27C/3.30V | MISSING |
| fs/27C/3.63V | MISSING |
| fs/125C/2.97V | MISSING |
| fs/125C/3.30V | MISSING |
| fs/125C/3.63V | MISSING |
| sf/-40C/2.97V | MISSING |
| sf/-40C/3.30V | MISSING |
| sf/-40C/3.63V | MISSING |
| sf/27C/2.97V | MISSING |
| sf/27C/3.30V | MISSING |
| sf/27C/3.63V | MISSING |
| sf/125C/2.97V | MISSING |
| sf/125C/3.30V | MISSING |
| sf/125C/3.63V | MISSING |

## Run problems

- missing point ('typical', -40, 2.97)
- missing point ('typical', -40, 3.3)
- missing point ('typical', 27, 2.97)
- missing point ('typical', 27, 3.3)
- missing point ('typical', 125, 2.97)
- missing point ('ff', -40, 3.3)
- missing point ('ff', -40, 3.63)
- missing point ('ff', 27, 2.97)
- missing point ('ff', 27, 3.3)
- missing point ('ff', 27, 3.63)
- missing point ('ff', 125, 2.97)
- missing point ('ff', 125, 3.3)
- missing point ('ff', 125, 3.63)
- missing point ('ss', -40, 2.97)
- missing point ('ss', -40, 3.3)
- missing point ('ss', -40, 3.63)
- missing point ('ss', 27, 2.97)
- missing point ('ss', 27, 3.3)
- missing point ('ss', 27, 3.63)
- missing point ('ss', 125, 2.97)
- missing point ('ss', 125, 3.3)
- missing point ('ss', 125, 3.63)
- missing point ('fs', -40, 2.97)
- missing point ('fs', -40, 3.3)
- missing point ('fs', -40, 3.63)
- missing point ('fs', 27, 2.97)
- missing point ('fs', 27, 3.3)
- missing point ('fs', 27, 3.63)
- missing point ('fs', 125, 2.97)
- missing point ('fs', 125, 3.3)
- missing point ('fs', 125, 3.63)
- missing point ('sf', -40, 2.97)
- missing point ('sf', -40, 3.3)
- missing point ('sf', -40, 3.63)
- missing point ('sf', 27, 2.97)
- missing point ('sf', 27, 3.3)
- missing point ('sf', 27, 3.63)
- missing point ('sf', 125, 2.97)
- missing point ('sf', 125, 3.3)
- missing point ('sf', 125, 3.63)
