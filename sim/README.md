# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, closed-loop DAC step, integrator swing (row 2.9), bitstream to PCM through the DR-0003 chain, coherent SNDR/ENOB/SFDR (DR-0001 §4), analytic 125 C noise budget (DR-0001 §3) |
| `clkgen/`, `comparator/`, `ota/` | transistor-level benches (`testbench/`) and append-only 45-point records (`records/`), including the loaded OTA linear range that the row 2.9 swing check needs and the comparator trip-region brackets (`comparator_trip`) |
| `modulator/` | closed-loop benches on the assembled modulator: DAC step sign (`sd_mod`, one nominal point), `sd_mod` against `sd_mod_fast` from reset (`equiv_*`, three anchor points) and the row 2.9 swing record (`swing_tone`, 135 PVT x MIM points) |
| `harness/` | generic sim-harness-core scaffold (`harness/README.md`); not used by the benches above, because multi-corner grids go through `klt sim` |

## Running a sub-block bench

Each bench is a `klt sim` request over `tt/ff/ss/fs/sf` x -40/27/125 C x
2.97/3.30/3.63 V. From the repository root:

```
klt sim sim/<dir>/testbench/<bench>.request.json --wait-for-capacity 600 \
    --portable-paths -o <scratch> --report-out <scratch>/report.json
python3 sim/record_subblocks.py <bench> <scratch>/report.json
```

`<bench>` is `clkgen`, `comparator`, `comparator_trip`, `ota_ac`, `ota_slew`,
`ota_range`, `ota_settle`, `ota_settle_mimff`, `ota_settle_mimss`, `equiv_dc`,
`equiv_tone`, `equiv_dc_fine` or `swing_tone`. The two settling `_*` requests
run the `ota_settle` deck with the `mimcap_ff` and `mimcap_ss` sections (spec
row 1.4). Swing records identify the OTA range report by filename and SHA-256
of its compressed bytes. The recorder defaults to the newest report under
`sim/ota/records/`. A replay can select both archived inputs explicitly.
The recorder matches the reported deck and repository include hashes to the
checkout and requires the bench's named measurements and units at each point.
The request digest in a new record identifies the file used for grading.
For `comparator_trip`, keep the generated `corner.cir` artifacts with the
report until it is recorded. The recorder checks each measured corner's
transient command and measurement cards, including the sampled vectors and
times, and saves those definitions in the archive. Replays require matching
acquisition definitions and can apply new grading limits. The first fleet
shard predates that check and replays with its paired acquisition, pinned
by the digests of the archived report and the acquisition definitions.

```
python3 sim/record_subblocks.py swing_tone sim/modulator/records/<shard>-swing_tone.report.json.gz \
    --range-report sim/ota/records/<characterization>-ota_range.report.json.gz
```

Each settling request is one fleet job: `batch.job_timeout_s` states the
whole-job bound, so the 45 units are not split into five jobs of nine.

## Running the DAC step sign bench

One nominal point (about 5 minutes), so it runs locally:

```
klt sim sim/modulator/testbench/dac_sign.request.json --backend local \
    --portable-paths -o <scratch> --report-out <scratch>/report.json
python3 sim/record_subblocks.py dac_sign <scratch>/report.json
```

It holds the input at zero and checks, at every clock after reset, that both
integrators step by `-y` times their DAC coefficient (spec row 3.6).

## Comparator trip region (`comparator_trip`)

`comparator.spice` ramps its input over ±2 mV and reads the first crossing of
each direction, so it has no offset or hysteresis for a point whose crossing
lies outside that ramp: `ff/125C/3.30V`, `fs/-40C/2.97V` and `sf/-40C/2.97V`
in the `comparator` record. A single-corner probe at the first of them shows
why a ramp cannot find it. The decision at one level depends on the level of
the cycles before it, through the charge the StrongARM's tail node keeps: after
two +0.3 V cycles the comparator reads 0 at -0.5 mV, after one cycle at
-0.5 mV it reads 1 there.

`comparator_trip.spice` measures that dependence directly
(`python3 sim/comparator/trip_bench.py` writes the deck and its request;
`--check` is a unit test). Every trial is four strobe cycles: two overdrive
cycles at -0.3 V (`up` trials, prior decision 0) or +0.3 V (`dn` trials, prior
decision 1), then two at one test level. `q` is read after the second overdrive
cycle, the first test cycle and the second, so each level gives the prior, the
decision from that prior and the decision from a same-input prior. `up` trials
step the level from -10 mV to +10 mV and `dn` trials back, in 0.5 mV steps.
Two comparators share the input: DUT `a` takes the ideal strobe of
`comparator.spice` (0.5 ns edges); DUT `b` takes `phi1` of the transistor
clock generator on the modulator benches' clock, loaded with 200 fF per output
as the `clkgen` bench loads it. The request measures that strobe's delay, rise
and high time. The input is an ideal source at VCM, so the kickback of a
regenerating latch onto the integrator is not in this bench.

`analysis/comparator_eval.py` brackets each direction's trip point by the last
level that kept the prior decision and the first that changed it, and counts
every change along the sweep (`transitions`; `last_change_v` is the level of
the last one). A direction that changes more than once has no single threshold:
it is ambiguous, misses the limit of one transition, and leaves the offset and
hysteresis `n/a`. A side outside the tested levels is `n/a` and counted in
`open_sides`; a bound that needs it is `n/a` too, because the end of the range
does not bound the trip point. A read between 0.1 and 0.9 VDD is unresolved and
counted. An unresolved `trip` read or an unset prior leaves that direction
without a bracket. A missing decision or strobe measurement leaves the point
incomplete, including when its report row has a null value.
`trip_error_max_v` and `repeat_error_max_v` are the largest levels at which a
resolved decision disagrees with the sign of its input, so a decision that
stays wrong to the end of the range is 10 mV, not a missing value. The offset,
hysteresis and error limits are those of the `comparator` bench: offset and
hysteresis within ±1 mV, no decision wrong by more than 1 mV, every prior set.
They are targets of the bench, not ratified rows.

One 328-cycle point costs about 160 s of CPU; the request is 45 units in
nine jobs of five (`batch.capacity_wait_s` 600). A sharded run's per-shard
report carries no repository netlist identity, so a shard is recorded after
`klt sim <request> --attach <job id>`, which re-homes it.

**First fleet shard** (5 of 45 points,
[record](comparator/records/20261226-174813-d0a894f-comparator_trip.md), job
`klt-sim-0d4f6559adc9`; the other 40 points were still refused for fleet
capacity when this was written; the record reduces the archived report again
and supersedes the first reduction):

| Point | Ideal 0.5 ns strobe (`a`): `up` trip, `dn` trip (mV) | `a` errors (mV) | Clock generator strobe (`b`): `up` trip, `dn` trip (mV) | `b` errors | `b` strobe: lag, 10–90 % rise (ns) |
|---|---|---|---:|---|---|
| typical/125C/3.30V | 0 to +0.5, 0 to +0.5 | 0 | -0.5 to 0, 0 to +0.5 | 0 | 10.11, 0.24 |
| typical/-40C/3.63V | -0.5 to 0, 0 to +0.5 | 0 | 0 to +0.5, 0 to +0.5 | 0 | 6.32, 0.19 |
| typical/27C/3.63V | -0.5 to 0, 0 to +0.5 | 0 | -0.5 to 0, -0.5 to 0 | 0 | 7.58, 0.23 |
| typical/125C/3.63V | -0.5 to 0, -0.5 to 0 | 0 | -0.5 to 0, -0.5 to 0 | 0 | 9.27, 0.33 |
| ff/-40C/2.97V | ambiguous: 7 changes from -4.5 to +7.0, 5 changes from +3.5 to -3.5 | 6.5, 3.5 | -0.5 to 0, 0 to +0.5 | 0 | 6.51, 0.16 |

At `ff/-40C/2.97V` with the bench's ideal strobe neither direction has a single
threshold: the decision changes seven times going up (at -4.5, -1, 0, +1.5,
+4, +4.5 and +7 mV) and five times going down, so no offset or hysteresis is
reported for it. It is wrong by up to 6.5 mV, with eleven to fourteen levels at
which the repeat decision reverts. The clock generator's own strobe, whose
10–90 % rise is 0.16 ns against the bench's 0.40 ns, changes once in each
direction, within ±0.5 mV, with hysteresis between -1 and 0 mV.
Over the five points the generator strobes
6.3 to 10.1 ns after the input clock with a 0.16 to 0.33 ns rise and is high
for 115.5 to 118 ns. The fast 0.5 ns edge of `comparator.spice` is the slower
strobe at every point measured so far.

**Local probe, not a record** (`ff/125C/3.30V`, one of the three points whose
`comparator` record has no offset or hysteresis; single corner on the dispatch
host, 2026-12-26). The figures are first changes of decision; the probe did not
count later ones, so it does not show that either threshold is unique. With the
ideal 0.5 ns strobe the first `up` change lies between -3.0 and -2.5 mV and the
first `dn` change between -0.5 and 0 mV (offset -1.75 to -1.25 mV, hysteresis
-3 to -2 mV), and the repeat decision reverts at ten levels from -2.5 to
-0.5 mV. With the clock generator's strobe (8.82 ns after the input clock,
0.22 ns 10–90 % rise) both first changes lie between -0.5 and 0 mV (offset
-0.5 to 0 mV, hysteresis -0.5 to +0.5 mV), and the repeat decision reverts only
at 0 mV. The other two points, `fs/-40C/2.97V` and `sf/-40C/2.97V`, are in
shards the fleet had not run.

**Accounting in the swing and PCM captures.** `swing_tone` and the PCM plan run
`sd_mod_fast`, whose ideal phases strobe the comparator with a 0.15 ns edge at
the nominal timing. The archived 120-clock `equiv` windows at the three
anchors report zero fast-deck sign errors outside ±5 mV from a half-supply
classification. Those figures predate the rail-level check. Decision accuracy
over the 16,384-clock swing run and the planned PCM capture remains unmeasured.
In the same windows at `ss/125C/2.97V` the transistor clock generator's loop
reports 55 sign errors against its `x2` in 120 DC clocks, by up to 38.47 mV.
Of those, 26 keep the previous decision and 29 change against the input. The
smallest correctly signed reversal in that reduction is at `|x2|` = 27.54 mV
([fleet DC record](modulator/records/20261226-165249-f2feebc-equiv_dc.md)).
At that anchor the differential `x1` envelopes of the two decks differ by
13.04 % on DC and 10.84 % on the short tone. Both figures include every effect
of the clock generator, not the decision errors alone, and neither bounds the
error of a full-length capture. The first `comparator_trip` shard does not
include `ss/125C/2.97V`, so what the strobe's shape contributes at that corner
is open. At the first 5 ns-step disagreement, `x2` dips 17 mV while the latch
regenerates. A swing or PCM result from the fast deck at a slow/hot/low-VDD
point describes the ideal-phase loop at that point.

## OTA loaded linear range (`ota_range`)

Row 2.9 compares each integrator node's envelope with the symmetric linear
range of its OTA about VCM. `ota_range.spice` measures that range: at each of
97 DC differential output levels from -2.4 V to +2.4 V it holds the OTA there
with ideal sources through inductors and measures the open-loop differential
gain at 10 Hz. `analysis/range_eval.py` takes the last level, on each side of
zero, where the gain is within 6 dB of its value at zero output, interpolating
the crossing, and reports the smaller one as the per-node range in Vpp; the
record also carries the 3 dB edges. Which gain drop ends the linear range is a
choice of the bench, not a ratified definition. Load and common-mode feedback
are those of `ota_ac` (1.95 pF per output, ideal average); the switched CMFB
acts on the common mode only, and no MIM capacitor is instantiated, so one
grid covers the three MIM corners.

## The fast modulator deck and its equivalence (`equiv_*`, `swing_tone`)

`testbench/sd_mod_ideal_clk.spice` is `sd_mod` with the transistor clock
generator replaced by ideal phase sources at the `clkgen` record's nominal
edges (`python3 sim/modulator/ideal_clk.py` writes it from
`design/netlist/sd_mod.spice`; `--check` is a unit test). Everything else is
the committed netlist. A single-corner probe at `typical/27C/3.30V` costs
0.166 s of CPU per clock against 0.78 s for `sd_mod` at the same 5 ns step,
and a 1 ns step changes no node envelope in the fourth digit and no settled
state by more than 1e-6 V.

`equiv_dc.spice` uses zero input to exercise decisions near the comparator
trip region. `equiv_tone.spice` starts the 1 kHz sine at a rising zero
crossing on reset release. Each comparison covers 120 clocks (29.30 µs).
The tone reaches just 0.293 V differential in that interval. All three
anchors use `mimcap_typical`. The 1.6 V peak, later tone phases and other
MIM sections remain outside this comparison.

`analysis/equiv_eval.py` pairs each phase-1 strobe with its phase-2 decision
read. The bench requires 120 reads per deck, each at or below 0.1 VDD or at
or above 0.9 VDD. The recorder counts unresolved reads as a missed limit for
the affected deck. The 1 mV limit applies to settled state differences
through the first differing or unresolved decision. At the first mismatch
between resolved decisions, reference `|x2|` must be at most 5 mV (the
comparator bench finds hysteresis up to 3.65 mV and offset up to 1.03 mV).
Outside that region each deck's resolved decisions must agree with the sign
of its own sampled `x2`. The record counts these errors separately for both
decks, including clocks after their feedback histories diverge.
Over all samples after reset, the six symmetric envelopes must each agree
within 5 % of the reference. Each node
uses twice its largest excursion from VCM, and each integrator uses twice
the largest absolute difference of its two simultaneous node voltages.
A zero reference envelope admits only a zero candidate envelope.

The reference's own decision errors are also sorted by the decision before
each one: `ref_error_repeats` counts errors that kept the previous decision
and `ref_error_reversals` those that changed against the input;
`ref_error_max_abs_x2_v` is the largest `x2` misdecided and
`ref_reversal_min_abs_x2_v` the smallest `|x2|` at which the loop does reverse
correctly (`n/a` with no observed correct reversal in the window). A reversal
requires two consecutive resolved decisions. An error with a missing or
unresolved predecessor is counted in `ref_error_unclassified`.
`strobe_lag_min_s` and `strobe_lag_max_s` time the generator's strobe against
the ideal phases at every clock of the window; positive is later. The records before the figures were added
count the errors without sorting them.

Under their half-supply read rule, the archived DC and tone reductions and
the 1 ns DC repeat pass at the nominal anchor and fail at the slow and fast
anchors. All nine waveform digests match the original fleet captures.
[DC record](modulator/records/20261226-151441-a9a799a-equiv_dc.md),
[tone record](modulator/records/20261226-151442-a9a799a-equiv_tone.md),
[1 ns DC record](modulator/records/20261226-151440-a9a799a-equiv_dc_fine.md).
The [DC record on the batch fleet](modulator/records/20261226-165249-f2feebc-equiv_dc.md)
reproduces every figure of the local one and adds the sorted errors and the
strobe timing: at `ss/125C/2.97V` the 55 errors are 26 repeats of the previous
decision and 29 changes against `x2`, the largest misdecided `|x2|` is
38.47 mV, the smallest observed correct reversal is at `|x2|` = 27.54 mV, and the
generator's strobe is 4.75 to 4.98 ns later than the ideal phases over the
120 clocks (`ff/-40C/3.63V`: 2.60 to 2.68 ns earlier). The
[tone record on the fleet](modulator/records/20261226-172504-f2feebc-equiv_tone.md)
does the same: at `ss/125C/2.97V` its 33 errors are 12 repeats and 21 changes,
the largest misdecided `|x2|` is 44.84 mV and the smallest observed correct
reversal is at 6.40 mV.

- `typical/27C/3.30V` — All 120 tone decisions agree and the settled-state
  differences stay below 0.06 mV. At zero input the first disagreement is
  inside the trip region. Across the three captures, node envelopes differ
  by at most 3.22 % and differential envelopes by at most 2.50 %.
- `ss/125C/2.97V` — At the 5 ns step the first disagreement occurs at
  `x2` = +31.22 mV on both drives, past the 5 mV limit. At zero input, the
  reference decides against its own sampled `x2` by more than 5 mV on 55 of
  120 strobes at both step sizes (up to 38.5 mV at 5 ns and 38.8 mV at
  1 ns). On the tone the reference makes 33 such decisions in 120 clocks.
  The half-supply reductions report zero fast-deck sign errors in those
  windows. The transistor generator strobes 4.96 ns later than the nominal
  phases. Its 10–90 % rise takes
  0.40 ns (0.15 ns at nominal, 0.12 ns ideal), with 0.09 V undershoot and
  0.13 V overshoot. At the first 5 ns-step disagreement, `x2` dips 17 mV
  while the latch regenerates. The StrongARM precharges its outputs and
  retains charge on its internal nodes. The first `comparator_trip` shard
  omits this corner, so the contribution of the strobe shape remains open.
  The 1 ns repeat reproduces the roughly 13 % DC difference in the
  differential `x1` envelope.
- `ff/-40C/3.63V` — The generator strobes 2.65 ns early. All 120 tone
  decisions agree and the settled states differ by at most 0.091 mV.
  The `x2` node envelopes differ by up to 33 % across the captures, while
  both differential envelopes agree within 1.1 %. The switched common-mode
  transient follows the phase-edge shape.

## Row 2.9 swing record (`swing_tone`)

`swing_tone.spice` drives the fast deck with a 1 kHz, 1.6 V peak differential
sine (the row 2.7 endpoint, -2 dBFS) that starts at a rising zero crossing
when the reset is released, for 2^14 clocks. ngspice takes each node's
maximum and minimum over every sample from the release on (`.meas`), so no
waveform leaves the fleet. A separate `.meas tran capture_end_s MAX time`
must reach 4.009785625 ms (the reset interval plus 16,384 clocks) at each
point before the recorder grades the extrema. A missing or short endpoint
marks that point incomplete. `swing_eval.from_extrema` uses the
`ota_range` range of the same PVT point (the range bench has no MIM capacitor,
so it serves all three MIM sections; both integrators use the same `sd_ota`).
The request is 135 units in 17 `simlong` jobs of 8 (`batch.job_timeout_s`
7200): 16424 clocks cost about 46 min per unit at the nominal point.

Both archived shards predate the endpoint measurement. Their observed
extrema already exceed the 70 % limit on each `x1` node at all 16 points.
The duration of each capture remains unverified. Each endpoint replay
marks its eight observed points incomplete.
[First shard](modulator/records/20261226-151449-a9a799a-swing_tone.md),
[second shard](modulator/records/20261226-151450-a9a799a-swing_tone.md).

| Batch job | Distinct points | Symmetric `x1` node swing (Vpp) | Differential `x1` swing (Vpp) | OTA range per node (Vpp) |
|---|---:|---:|---:|---:|
| [`klt-sim-bc57337e02ca`](modulator/records/20261226-145017-60b148e-swing_tone.md) | 8 | 1.270–1.383 | 2.434–2.621 | 0.809–1.757 |
| [`klt-sim-0d02085e07cf`](modulator/records/20261226-145025-60b148e-swing_tone.md) | 8 | 1.292–1.356 | 2.487–2.613 | 0.809–1.757 |

The first shard covers eight fast-MOS points at typical and fast MIM, with
mean supply current of 650–661 µA. The second adds eight points, including
three at typical MOS, slow MIM and 3.63 V. Across the 16 points, `x1` node swings use 76.0–159.7 % of their per-corner
range. The differential `x1` swing exceeds 70 % of VDD at 15 points.
The `x2` node limit is exceeded at `ff/125C/2.97V` with typical and fast
MIM. These are fast-deck measurements. The short three-anchor comparison
does not establish a full-tone error bound for them. The other 119 of 135
PVT/MIM combinations for this drive remain unmeasured.

The transient probe shows why the settled states underestimate the swing. At
the charge transfer the dumped charge moves the OTA input by about 0.35 V (the 2 pF of sampling capacitors against the input
node's parasitic), and the output follows it through the 16 pF integrating
capacitor before the loop recovers, about 40 ns later. The excursion is
opposite to the step and about 7 times its size: 0.85 V differential at u = 0
for a 0.125 V step. The swing record grades every sample, so these
excursions, not the settled states, set its fractions.

## The FFT record

`analysis/spectrum.py` needs the tone bin more than 4 bins from DC and from
8 kHz, so at 1 kHz and 32 kS/s the shortest record it grades is 512 words
(tone bin 16). With the 16 discarded words that is 67624 clocks, 3.1 h at
0.166 s per clock at the nominal point, over the fleet's longest job ceiling
(7200 s). No transistor-level FFT record is submitted; it needs a deck twice
as fast or a transient that can span jobs.

## Reductions that have no bench yet

`analysis/pcm_eval.py` (modulator FFT, with `analysis/noise_budget.py` beside
it) is unit tested on synthetic data only; see above.
The `sndr_with_noise_budget_db` figure is a simulated quantization+distortion
residual plus analytic estimates and allocations, not a simulated total.
The budget added sums five rows of the DR-0001 §3 table: first-integrator
`kT/C`, first-OTA thermal, first-OTA flicker, second-integrator sampling and
OTA, and the jitter / reference / charge-injection / settling / decimator
rounding and aliasing allocation. The quantization row is not added; the
residual carries it. The last row is taken whole, so settling, charge
injection and rounding/aliasing already in a residual can be counted twice,
which lowers the estimate.

## What the 45-point records show

- `ota_ac`: DC gain 79.2 to 83.7 dB, unity-gain frequency 45.8 to 71.3 MHz
  and phase margin 84.4 to 85.1 deg at every point; the common-mode loop has
  42.1 to 46.7 dB, 12.8 to 21.7 MHz and 89.3 deg. PASS.
- `ota_range`: 79.3 to 83.8 dB at zero output. The per-node range within 6 dB
  of that gain is 1.31 to 1.76 Vpp at 3.30 V and above, and 0.72 to 1.21 Vpp at
  2.97 V, so it is below the 1.40 Vpp that DR-0001 assumed at 20 of the 45
  points (all fifteen at 2.97 V and the five hot 3.30 V points); with the 3 dB
  edge, at 37. At `tt/27C/3.30V` it is 1.56 Vpp.
- `ota_settle`, `ota_settle_mimff` and `ota_settle_mimss`: settled and hold
  errors within 0.001 % and step ratios within 0.06 % of ideal at every
  point, but the output common mode after the integrate phase is above VCM by
  up to 86, 92 and 81 mV at `tt/125C/3.63V` (typical, `ff` and `ss` MIM), past
  the 50 mV target at 5, 6 and 4 points.
- `ota_slew`: 58.4 to 59.6 V/us at every point.
- `clkgen`: deadtime 1.76 to 4.13 ns at every point, 0.26 ns above the 1.5 ns
  minimum at `ff/-40C/3.63V`; bottom-plate lag 1.65 to 4.01 ns.
- `comparator`: 14 points miss a target, all at -40 C or in the ff corner.
  The trip point moves against the previous decision: the measured hysteresis
  is -1.45 to -3.65 mV at ten of them (target ±1 mV), a 0.5 mV input does not
  reverse the output within two strobes at five points and reverses it one
  strobe late at one, and at six points the second of two equal 0.5 mV
  decisions reverts to the state before. At `ff/125C/3.30V`,
  `fs/-40C/2.97V` and `sf/-40C/2.97V` the ramp offset is therefore not
  measured. A local re-run at `ff/27C/3.30V` reproduced the fleet's values to
  every printed digit.

The settling records report `nonconvergence` and `dc_homotopy_recovery`
warnings at every point: the operating point of the switched CMFB needs
homotopy. They are warnings; the transient results are graded.

## Run time of a modulator record

One corner (`tt/27C/3.30V`) of each variant on the shared worker; these are
probes, not records:

| Deck | Max step | CPU per clock | 2^14 clocks |
|---|---|---:|---:|
| `sd_mod` | 0.5 ns | 1.33 s | 6.0 h |
| `sd_mod` | 5 ns | 0.78 s | 3.6 h |
| `sd_mod` with ideal phase sources in place of `sd_clkgen` (zero input) | 5 ns | 0.22 s | 1.0 h |
| `sd_mod_fast` (`swing_tone.spice`, the row 2.9 drive) | 5 ns | 0.17 s | 0.8 h |
| `sd_mod_fast`, same drive | 1 ns | 0.29 s | 1.3 h |

The DAC step figures of the first three agree within 2e-4. The fleet's longest
whole-job ceiling is 7200 s, so a 2^14-clock record needs the deck without the
transistor clock generator. The short overlap with `sd_mod` is characterized above.

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: `ota_ac` and `ota_slew` select `mimcap_typical` only. `ota_settle` has
  `ff` and `ss` variants; a corner counts as covered only where `records/`
  holds its record. The two swing shards sample all three MIM sections at
  16 PVT/MIM combinations.
- No mismatch: comparator offset and hysteresis are systematic values only.
- Noise and layout parasitics are outside these runs. For row 2.9 the
  `ota_range` range is the OTA's at ideal common-mode feedback, not measured
  inside the switched-capacitor integrator.
- Ideal references, common-mode voltage, supply and bias current.
- The assembled modulator has the DAC step sign check at one nominal point,
  the `equiv_dc`, `equiv_tone` and `equiv_dc_fine` records at three anchors,
  and archived extrema at 16 of 135 `swing_tone` points. All 16 lack endpoint
  measurements and the remaining 119 lack any capture. Full-interval swing
  coverage, other drive cases and the FFT record are pending. The FFT run
  exceeds the job ceiling (above). Spec rows 1.x and 2.x stay pending.
