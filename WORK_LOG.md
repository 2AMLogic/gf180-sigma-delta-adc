# Work Log

Chronological record of completed work in this repository, maintained by the Guide role.

Entries are grouped by date, newest first. Each entry references the merged PR or closed issue.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

## Archives

## Entries

### 2027-01-01

- **PR #98**: Refresh the ADC roadmap around analog qualification and routed area
- **Issue #96** (closed): ROADMAP.md direction is stale: its `Now` and all three `Next` items are closed

### 2026-12-31

- **PR #92**: Remove the ignored bit width from the decimator capture hex reader
- **PR #91**: Share scientific package pins across behavioral and RTL checks
- **PR #90**: Share the decimator model's valid-strobe iterator
- **PR #88**: Remove shared mutable calibration from OTA settling evaluation
- **Issue #78** (closed): Remove the ignored bit width from the decimator capture hex reader
- **Issue #75** (closed): Share scientific package pins and remove unused arguments from the RTL CI runner
- **Issue #80** (closed): Share the decimator strobe iterator between RTL tests and routed power checks
- **Issue #86** (closed): Remove shared mutable calibration from OTA settling evaluation

### 2026-12-30

- **PR #85**: verification: remove the unused per-edge MAC iterator from the decimator model
- **PR #84**: sim: retire the raw-waveform PCM probe reader
- **PR #83**: sim: remove the test-only swing waveform adapter and test the recorder's measurement path
- **PR #82**: sim: the +0.8 V DC point at ff/-40C/3.63V is within 70 % on sd_mod over 2048 clocks (Part of #3)
- **PR #81**: sim: the +0.8 V DC point at tt/27C/3.30V misses row 2.9 on sd_mod (Part of #3)
- **PR #77**: flow: measure the routed decimator's power from modulator bit patterns
- **PR #76**: sim: settle the remaining open row 2.9 tone points on sd_mod (Part of #3)
- **Issue #28** (closed): Remove the unused per-edge MAC iterator from the decimator model
- **Issue #59** (closed): Retire the raw-waveform PCM probe reader
- **Issue #34** (closed): Remove the test-only swing waveform adapter and exercise the recorder measurements
- **Issue #73** (closed): Measure the routed decimator's power from modulator bit patterns

### 2026-12-29

- **PR #74**: Compare circuit changes for integrator swing: partial results, record 0004 proposed (#72)
- **PR #71**: sim: drop discarded strobe interpolations from the equivalence evaluator
- **PR #70**: sim: share PCM capture endpoint clock counts between the generator and recorder
- **PR #69**: sim: reuse clock-phase intervals across deadtime and on-time measurements
- **PR #68**: sim: run sd_mod over a partial window at the open row 2.9 points (Part of #3)
- **PR #67**: sim: sd_mod against sd_mod_fast over the tone's negative half-wave from reset at the three anchors (Part of #3)
- **PR #65**: sim: row 2.9 coverage and worst corners over the 135-point grid (Part of #3)
- **PR #63**: sim: which row 2.9 verdicts survive the reduced deck's difference from sd_mod (Part of #3)
- **Issue #72** (closed): Find a circuit change that brings the first integrator's swing inside its limit
- **Issue #64** (closed): Remove discarded strobe interpolations from the modulator equivalence evaluator
- **Issue #58** (closed): Share PCM capture endpoint clock counts between the generator and recorder
- **Issue #60** (closed): Reuse clock-phase intervals across deadtime and on-time measurements

### 2026-12-28

- **PR #62**: sim: map the comparator trip evidence to criterion 3; zero-input and +0.8 V DC swing records (Part of #3)
- **PR #61**: sim: the exact peaks at 3.30 V and 3.63 V at all 180 points; both exact peaks captured at all 270 points of the grid (Part of #3)
- **PR #31**: chore: remove the unused sim/harness scaffold
- **PR #57**: sim: the exact peaks at 3.30 V and 3.63 V at 135 of 180 points, both peaks at both anchors, the negative peak complete at 3.30 V (Part of #3)
- **PR #55**: sim: the exact peaks at 3.30 V and 3.63 V at 99 of 180 points, the fast anchor's positive peak and the nominal anchor's negative peak measured, and one request per remaining shard (Part of #3)
- **PR #56**: sim: share named waveform column lookup across clock, settling and DAC sign reductions
- **PR #52**: sim: the exact peaks at 3.30 V and 3.63 V at 63 of 180 points, every point over the row 2.9 limit with no decision against x2; the DC sweep's zero and half-level decks (Part of #3)
- **PR #53**: sim: grade two-round PCM captures from the joined rows, not the joined text
- **PR #50**: sim: both exact peaks at all 45 points at 2.97 V and the +1.6 V endpoint at the anchors, every point over the row 2.9 limit (Part of #3)
- **PR #49**: sim: the row 2.9 DC endpoints, the peak phases at 2.97 V, and a first-OTA bias probe of the charge-transfer excursion (Part of #3)
- **Issue #17** (closed): Operator decision: remove the unused sim/harness scaffold (4,285 lines) in favour of klt sim
- **Issue #54** (closed): Share named waveform column lookup across clock, settling and DAC sign reductions
- **Issue #51** (closed): Grade two-round PCM captures directly from parsed rows

### 2026-12-27

- **PR #48**: sim: align row 2.9 peaks at reset and check late-window threshold disagreements (Part of #3)
- **PR #46**: sim: the FFT record at the three anchors from both rounds of the PCM capture; units collected from the fleet bind through their completion record (Part of #3)
- **PR #45**: sim: the two-job PCM capture on the fleet: round A home through the splice, --tail on real reports, exact capture ends (Part of #3)
- **PR #44**: sim: row 2.9 at all 135 points through their endpoint, and a PCM capture that spans two jobs (Part of #3)
- **PR #43**: sim: swing_tone shards 8, 10 and 11 through their endpoint: 80 points, every one over the row 2.9 limit (Part of #3)
- **PR #42**: sim: share the report reader and archive writer between the recorders
- **PR #41**: sim: ten swing_tone shards through their endpoint: 80 points, every one over the row 2.9 limit (Part of #3)
- **PR #39**: sim: comparator trip grid at 0.05 ns passes at all 45 points; the PCM capture exceeds the job ceiling (Part of #3)
- **PR #38**: sim: read the comparator's input in the PCM capture decks and count the decisions against it (Part of #3)
- **PR #37**: sim: half-wave equivalence record at the anchors, single-run PCM captures and their record reduction (Part of #3)
- **Issue #40** (closed): Share append-only report I/O between the simulation recorders

### 2026-12-26

- **PR #36**: sim: PCM capture decks for the FFT record, one settled decision per clock (Part of #3)
- **PR #35**: sim: comparator trip grid at every point, and the time step behind the decision errors (Part of #3)
- **PR #32**: flow: synthesize, place-and-route, STA and signoff (DRC/LVS/ERC) for the pinned decimator
- **PR #29**: sim: bracket the comparator trip region from a set prior (part of #3)
- **Issue #4** (closed): Synthesize, place-and-route, STA and signoff (DRC/LVS/ERC) for the pinned decimator on gf180mcuD
- **PR #25**: sim: OTA AC record at 45 points, the ideal-phase modulator deck, its equivalence and the row 2.9 swing request (part of #3)
- **PR #27**: sim: read each request, waveform and netlist once when recording evidence (#22)
- **PR #26**: sim: share the chain response fold and floor with the alternate-tap regressions (part of #21)
- **PR #23**: rtl: pin and retarget the 32 kS/s decimator and verify it in cocotb + Icarus (part of #2)
- **PR #20**: sim: OTA loaded linear-range bench and the first 45-point sub-block records (part of #3)
- **Issue #22** (closed): Read each simulation request and waveform once when recording evidence
- **Issue #21** (closed): Share the DR-0003 chain response calculation with the alternate-tap regressions
- **Issue #2** (closed): Pin and retarget the 32 kS/s decimator RTL and verify it in cocotb

### 2026-12-25

- **PR #19**: sim: MIM-corner settling requests and swing, PCM and noise-budget reductions (part of #3)
- **PR #18**: design: modulator top level, DAC switching and DAC step sign record (part of #3)
- **PR #16**: design: clock generator, comparator and OTA sources with 45-point benches (part of #3)
- **PR #13**: ci: run the behavioural tests in CI and replace the placeholder package.json scripts
- **PR #11**: spec: select a 32 kS/s output and the CIC4 plus 53-tap FIR decimator (issue #1)
- **Issue #12** (closed): Run the behavioural tests in CI and replace the placeholder package.json scripts
- **Issue #1** (closed): Draft 3.3 V switched-capacitor delta-sigma ADC target specification, kT/C noise budget, and porting plan from sky130-sigma-delta-adc

### 2026-12-24

- **PR #5**: docs: propose the 3.3 V delta-sigma ADC target spec with coefficient, kT/C and decimator records

### 2026-12-21

- **PR #8**: docs: write the roadmap
