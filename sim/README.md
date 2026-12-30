# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, closed-loop DAC step, integrator swing (row 2.9), bitstream to PCM through the DR-0003 chain, coherent SNDR/ENOB/SFDR (DR-0001 §4), the join of a transient's two halves (`splice`), analytic 125 C noise budget (DR-0001 §3) |
| `clkgen/`, `comparator/`, `ota/` | transistor-level benches (`testbench/`) and append-only 45-point records (`records/`), including the loaded OTA linear range that the row 2.9 swing check needs and the comparator trip-region brackets (`comparator_trip`) |
| `modulator/` | closed-loop benches on the assembled modulator: DAC step sign (`sd_mod`, one nominal point), `sd_mod` against `sd_mod_fast` from reset (`equiv_*`, three anchor points, over 120-clock windows and over the row 2.9 tone's half-wave from a rising and from a falling zero crossing: `equiv_dc`, `equiv_tone`, `equiv_dc_fine`, `equiv_tone_half`, `equiv_tone_half_neg`), the row 2.9 swing record (`swing_tone`, 135 PVT x MIM points, all captured through their endpoint, every one over the limit), swing with a late-window threshold probe at the drive's three start phases (`swing_decision`, `swing_peak_pos`, `swing_peak_neg`: three anchors each, near-peak for the two peak decks, and all 45 points at 2.97 V of each exact peak), at the drive's two DC endpoints (`swing_dc_pos`, `swing_dc_neg`: both endpoints at the three anchors), at zero input and at the sweep's two half-levels (`swing_dc_zero`, `swing_dc_p08`, `swing_dc_n08`: the -0.8 V level at the three anchors), at the two exact peaks at 3.30 V and 3.63 V (90 (positive) and 90 (negative) of 90 points each) and the PCM capture decks for the FFT record (`pcm_capture_*`, three anchors, one decision and the comparator's input per clock; the run of 2026-12-27 exceeded the job ceiling, so the record runs as two rounds: a head and state deck, then a tail deck restarted from that state; both rounds are recorded under `records/` as the `pcm_capture` record) |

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
`equiv_tone`, `equiv_dc_fine`, `equiv_tone_half`, `equiv_tone_half_neg`,
`swing_tone`, `swing_decision`, `swing_peak_pos`, `swing_peak_neg`, `swing_dc_pos`,
`swing_dc_neg`, `swing_dc_zero`, `swing_dc_p08`, `swing_dc_n08`, `ref_swing_tone`,
`ref_swing_dc_p08`, `ref_swing_dc_p08_512` or `ref_swing_dc_n08` ("What the reduced deck's verdicts survive"; their grid
is the request's own units). The two settling `_*` requests
run the `ota_settle` deck with the `mimcap_ff` and `mimcap_ss` sections (spec
row 1.4). The nine `swing_*` benches grade the same 135 points; the last
eight also compare the latch threshold with the sign of `x2` in each clock's
hold window ("Row 2.9 swing record"). Swing records identify the OTA range
report by filename and SHA-256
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
by the digests of the archived report and the acquisition definitions. A report
bound to another transient is refused: the two 45-point `comparator_trip`
records replay only with the request as it stood at 0.5 ns, at 0.1 ns and
at 0.05 ns.

```
python3 sim/record_subblocks.py swing_tone sim/modulator/records/<shard>-swing_tone.report.json.gz \
    --range-report sim/ota/records/<characterization>-ota_range.report.json.gz
```

A report from a reduced copy of the bench's request is recorded with
`--request <run-request.json>`. The `swing_tone_rest.request.json` swing
request narrows its 135 corners to the 55 an interrupted client left
unmeasured, as 55 explicit units (`corners.units`, each naming its process
bundle and MIM section) in seven jobs of eight. The recorder grades by the
bench's own request and requires the run request to differ from it in
`corners` and `batch` only, so the deck, the measurements and the limits are
the bench's. A partial report may cover a subset of the requested corners.
The recorder rejects any other corner before writing either file. The record
names both files and the digest of each, lists the MOS and MIM sections
selected by the run request, and grades the report's points against the full
135-point grid. `swing_peak_pos_2v97.request.json`
and `swing_peak_neg_2v97.request.json` are the two peak decks' requests with
their corners narrowed the same way, to the 45 points at 2.97 V (fifteen
process x MIM bundles at each of three temperatures), listed hot first, so
the first two shards of each hold all fifteen 125 C points; each is six
jobs of at most eight with two in flight. `swing_peak_<peak>_3v30.request.json`
and `swing_peak_<peak>_3v63.request.json` are the same narrowing to the 45
points at 3.30 V and at 3.63 V ("The exact peaks at 3.30 V and 3.63 V",
below), so the two peaks are covered by three per-supply requests each.

A shard of those two requests that outlived its client is collected by a
copy narrowed to that shard's own units, in the request's order:
`swing_peak_pos_2v97_125c_a` (units 0-7), `_125c_b` (8-15), `_27c_a`
(31-37) and `_27c_b` (38-44); `swing_peak_neg_2v97_hot` (8-15), `_n40c_a`
(16-23), `_n40c_b` (24-30) and `_27c_b` (38-44). The `_hot` copy of the
positive peak (units 0-15) and `swing_peak_neg_2v97_27c` (31-44) were
submitted in place of shards the fleet had never started, and split as the
request's own shards do. The `_ondemand` copies
(`swing_peak_neg_2v97_27c_a_ondemand`, units 31-37, and
`swing_dc_pos_anchors_ondemand`) add `batch.capacity: on-demand` and re-ran
the two units Spot reclaimed on 2026-12-28; nothing else differs. All are
recorded with `--request`, as above.

Each shard of the two peak decks at 3.30 V and 3.63 V that a merged report
did not collect is its own request, `swing_peak_<peak>_3v<30|63>_<shard>` (`<peak>` is
`pos` or `neg`), narrowed to that shard's units in the per-supply
request's order: `125c_a` 0-7, `125c_b` 8-15, `n40c_a` 16-23, `n40c_b`
24-30, `27c_a` 31-37 and `27c_b` 38-44, with `batch.max_concurrent_jobs` 1.
Each is submitted as one job (`--submit-only`, so its job id is known
before it runs) and collected with `--attach <job id>` through the same
file, whether or not the submitting client is still alive. The fleet's
`simlong` slice (`BATCH_SIMLONG_MAX_VCPU` 64, with each launch counted at
up to 32 vCPU) admits two of these jobs at a time, so they are queued two
at a time.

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

The request's largest time step is 0.05 ns. At the 0.5 ns of its first runs, and
at 0.1 ns for the bench's ideal strobe, the decision at a cold or fast point
depends on the step (below). One 328-cycle point costs about 160 s of CPU at
0.5 ns, about three times that at 0.1 ns and 761 to 1,286 s on the fleet at
0.05 ns.
The 45 units run in three fleet jobs of 15 (`--max-units-per-job 15
--max-workers 15` on the command line; `batch.capacity_wait_s` 600 in the
request). The blocking client's merged report carries the repository netlist
identity, the include closure and one `remote.fleet[]` entry per job, so the
recorder takes all 45 points from it. A per-shard report carries none of these
and is re-homed with `klt sim <request> --attach <job id>` first.

**Time step.** The first requests ran the transient with a largest step of
0.5 ns. At a cold or fast point that is longer than the latch takes to
regenerate once its strobe has risen, and the decision then depends on the
step. A probe of the first eight cycles at `fs/27C/2.97V` on the dispatch host
(ngspice 47, `num_threads` 1; not a record) reads DUT `b` at -9.5 mV as 1 at
0.5 ns, as the 0.5 ns record does, and as 0 at 0.25, 0.1 and 0.05 ns; DUT `a`
reads 0 at every step. The edge corners of an independent source are
breakpoints of the solver's grid, which steps through such an edge; nothing
marks the generator's strobe, an internal node, and what follows any edge is
again bounded by the largest step. The sixteen missed points of the 0.5 ns
record are therefore not separated from the step.

**45 points at 0.5 ns**
([record](comparator/records/20261226-203419-3105abf-comparator_trip.md), jobs
`klt-sim-c12a80749596`, `klt-sim-c8dbd4d8e234` and `klt-sim-65a5fced6794`). It
supersedes the first shard's
[first](comparator/records/20261226-172018-f2feebc-comparator_trip.md) and
[second](comparator/records/20261226-174813-d0a894f-comparator_trip.md)
reductions: their five points reproduce in it, figure for figure. Every read
is resolved and every prior is set. Sixteen points miss a limit, all through
`_transitions` and the error maxima; where a direction changes once, its trip
point lies within ±0.5 mV of zero for both strobes at every point. DUT `a`, the
0.5 ns ideal strobe, is ambiguous in at least one direction at 14 points:
eleven at -40 C (every supply of `ff`, `fs` and `sf` and the two lower ones of
`typical`) and `ff/27C/2.97V`, `ff/27C/3.30V` and `ff/125C/3.30V`. It changes
up to seven times going up (`ff/-40C/2.97V`, from -4.5 to +7 mV) and decides
against its input to the end of the sweep at `fs/-40C/2.97V` (10 mV in both
directions) and `sf/-40C/2.97V` (`up`). DUT `b`, the clock generator's strobe,
is ambiguous at three: `fs/-40C/2.97V` (7 and 3 changes, wrong by 5 and 4 mV),
`fs/27C/2.97V` (3 and 2; wrong by 9.5 and 10 mV) and `sf/125C/3.30V` (14 and 7;
wrong by 10 and 3.5 mV). At two of the three points whose `comparator` record
has no offset, `ff/125C/3.30V` and `sf/-40C/2.97V`, `b` trips between -0.5 and
+0.5 mV in both directions. Over the 45 points the generator's strobe rises
5.6 to 13.3 ns later than the bench's ideal one, with a 0.16 to 0.38 ns 10–90 %
rise, and is high for 113.4 to 118.5 ns.

**45 points at 0.1 ns**
([record](comparator/records/20261226-213154-073278d-comparator_trip.md), jobs
`klt-sim-ec63e614ff19`, `klt-sim-3d3c4789fee3` and `klt-sim-c8b27d6cb680`;
325 to 724 s per unit). It superseded the 0.5 ns record and is superseded by
the 0.05 ns record below. With the clock generator's strobe, the one the modulator uses, every point changes once in
each direction: trip points within -0.5 to +0.5 mV, offsets within ±0.5 mV,
hysteresis within ±1 mV and no decision wrong at any level, at the three
points that missed at 0.5 ns and at the three whose `comparator` record has
no offset. The generator's strobe rises 5.6 to 13.2 ns later than the bench's
ideal one, with a 0.14 to 0.26 ns 10–90 % rise, and is high for 113.5 to
118.5 ns. With the bench's 0.5 ns ideal strobe, DUT `a`, six of the fourteen
ambiguous points are clean and eight remain ambiguous, with three or four
changes in a direction: seven at -40 C (`typical` at 2.97 V, `ff` at 2.97,
3.30 and 3.63 V, `fs` at 2.97 and 3.30 V, `sf` at 3.30 V) and `ff/27C/3.30V`;
at `ff/-40C/2.97V` and `fs/-40C/2.97V` it decides against its input by 8.5 to
10 mV. Eight points miss a limit, all through DUT `a`. Its ambiguity is still
the step: a probe of the same trials at `typical/-40C/2.97V` on the dispatch
host (not a record) reads DUT `a` as 1 from -2.0 to -0.5 mV and as 0 from
+0.5 to +2.0 mV at 0.1 ns, as the record does, and as 0 from -3.0 to -0.5 mV
and 1 from 0 to +2.5 mV at 0.05 ns, where DUT `b` reads the same at both.

**45 points at 0.05 ns**
([record](comparator/records/20261227-052625-1c25ab6-comparator_trip.md), jobs
`klt-sim-39ab3937aad1`, `klt-sim-1e58568b3f93` and `klt-sim-fa3a0ff4c536`, on
`m6i.4xlarge` instances; 761 to 1,286 s per unit). It supersedes the 0.1 ns
record and passes every limit at all 45 points: with either strobe every
direction changes once, every read is resolved, every prior is set, and no
decision is wrong at any level. The trip points lie within -0.5 to +0.5 mV.
DUT `a`, the ideal strobe, has offsets within -0.25 to +0.5 mV and
hysteresis within -1 to +1 mV; DUT `b`, the generator's strobe, offsets
within ±0.25 mV and hysteresis within -1 to +1 mV. At `ff/-40C/2.97V` and
`fs/-40C/2.97V`, where DUT `a` decided against its input by 8.5 to 10 mV at
0.1 ns, it now decides against it at no level; and the eight ambiguous points
of the 0.1 ns record each change once. At `ff/125C/3.30V`, `fs/-40C/2.97V`
and `sf/-40C/2.97V`, the three points whose `comparator` record has no offset
or hysteresis, both DUTs now bracket both directions within ±0.5 mV. The
generator's strobe rises 5.56 to 13.19 ns later than the bench's ideal one,
with a 0.12 to 0.24 ns 10–90 % rise, and is high for 113.5 to 118.5 ns.

**Local probe, not a record** (`ff/125C/3.30V`, one of the three points whose
`comparator` record has no offset or hysteresis; single corner on the dispatch
host, 2026-12-26, at a 0.5 ns step). The figures are first changes of
decision; the probe did not count later ones, so it does not show that either
threshold is unique. With the ideal 0.5 ns strobe the first `up` change lies
between -3.0 and -2.5 mV and the first `dn` change between -0.5 and 0 mV
(offset -1.75 to -1.25 mV, hysteresis -3 to -2 mV), and the repeat decision
reverts at ten levels from -2.5 to -0.5 mV. With the clock generator's strobe
(8.82 ns after the input clock, 0.22 ns 10–90 % rise) both first changes lie
between -0.5 and 0 mV (offset -0.5 to 0 mV, hysteresis -0.5 to +0.5 mV), and
the repeat decision reverts only at 0 mV.

**The three points the ramp could not measure.** In the 0.05 ns record each
direction at `ff/125C/3.30V`, `fs/-40C/2.97V` and `sf/-40C/2.97V` changes
decision once. The prior state is decision 0 for `up` and 1 for `dn` (no prior
failed). Each cell below is the last level that kept the prior and the first
that reversed it; levels are differential input in mV:

| Point | DUT `a` `up` | DUT `a` `dn` | DUT `b` `up` | DUT `b` `dn` | Strobe `b` lag / rise / high (ns) |
|---|---|---|---|---|---|
| `ff/125C/3.30V` | -0.5 / 0 | 0.5 / 0 | -0.5 / 0 | 0.5 / 0 | 8.774 / 0.1749 / 116.4 |
| `fs/-40C/2.97V` | -0.5 / 0 | 0.5 / 0 | -0.5 / 0 | 0.5 / 0 | 7.719 / 0.1638 / 117.1 |
| `sf/-40C/2.97V` | 0 / 0.5 | 0.5 / 0 | -0.5 / 0 | 0.5 / 0 | 7.588 / 0.149 / 117.2 |

**Accounting in the swing and PCM captures.** The 55 errors that the 5 ns and
1 ns `equiv_dc` records report for the transistor clock generator's loop at
`ss/125C/2.97V` come from the time step, not from the strobe's shape or the
comparator: with an ideal source the comparator trips within ±0.5 mV at that
point with both strobes (the trip records), and at a 0.25 ns step the loop
decides against its `x2` in none of its 120 clocks (the `equiv_dc_fine`
record; see "The fast modulator deck and its equivalence"). No decision-error
correction is therefore applied to a swing or PCM figure. The captures are
checked for it as follows:

- The `equiv` windows report no fast-deck decision against its own `x2`
  outside ±5 mV at the three anchors, at every step run, and the 2,048-clock
  `equiv_tone_half` and `equiv_tone_half_neg` records none at any anchor over
  the row 2.9 tone's half-wave from a rising and from a falling zero crossing.
- The 16,384-clock swing captures from each exact peak (`swing_peak_pos`,
  `swing_peak_neg`) carry the late-window probe at all 135 points each, and
  those from a rising zero crossing (`swing_decision`), at the DC endpoints
  (`swing_dc_pos`, `swing_dc_neg`), at zero input (`swing_dc_zero`) and at
  ±0.8 V (`swing_dc_p08`, `swing_dc_n08`) at the three anchors. None records a late-window threshold disagreement.
- The PCM capture decks read `x2` in the hold before every strobe ("The FFT
  record"), and the FFT record counts no decision against `x2` by more than
  5 mV in its 67,584 clocks at the three anchors.

The limits of this accounting: the 135-point `swing_tone` run carries no
probe, the probe does not check rail validity or read `x2` at the strobe, and
all of these captures describe the ideal-phase loop. What the transistor clock
generator adds is the timing of its edges, compared with `sd_mod` only over
the `equiv` windows.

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
count the errors without sorting them. The reference's errors are also counted
against `x2` sampled at eight instants from -4 to +8 ns about its strobe's
half-supply crossing (`ref_errors_at_*`). `*_x2_move_max_v` is the largest
excursion of each deck's `x2` in that window, `*_x2_cm_min_v` and `_max_v`
bound the comparator's input common mode at the crossing, and
`*_tail_before_min_v` and `_max_v` its tail node 4 ns before each strobe; the
decks save both comparators' tail nodes and input-pair drains for them.

**Zero input at 0.25 ns**
([fleet record](modulator/records/20261226-211836-dd7f1ef-equiv_dc_fine.md),
job `klt-sim-c3c20dc7d7ed`; supersedes the 1 ns and both 5 ns `equiv_dc`
records). Neither deck decides against its own `x2` at any anchor, at any of
the eight instants from -4 to +8 ns about the strobe's crossing. The first
disagreement between the decks is inside the trip region at each anchor
(0.0008, 0.13 and 0.00005 mV) after four, four and eight shared clocks; from
there the two loops run opposite idle patterns, so 48, 116 and 60 decisions
differ while each agrees with its own `x2`. Through the shared clocks the
settled states differ by at most 0.60 mV (`x1`, slow anchor). The
differential envelopes agree within 0.25 %, 0.22 % and 0.17 % (`x1`) and
4.7 %, 2.9 % and 1.1 % (`x2`); at the slow anchor the `x1` figure was 13.0 %
at 1 ns and 5 ns. The `x2` node envelopes miss the 5 % limit at every anchor:
5.8 and 6.3 % (nominal), 4.5 and 5.9 % (slow) and 32.8 and 30.0 % (fast),
where the reference's switched common-mode transient follows its generator's
edges; the verdict is FAIL on those. `x2` moves at most 11.2 to 12.8 mV
between 4 ns before and 8 ns after the crossing on either deck, the kickback
of the regenerating latch. The comparator's input common mode at the crossing
is 1.641 to 1.661 V on the reference and 1.645 to 1.647 V on the fast deck at
`ss/125C/2.97V`, and 1.670 to 1.678 V against 1.640 to 1.644 V at nominal.
Its tail node sits at 0.98 to 1.02 V 4 ns before each strobe at every anchor.

**The tone at 0.25 ns**
([fleet record](modulator/records/20261226-213203-073278d-equiv_tone.md), job
`klt-sim-33383c82ae77`; supersedes the 5 ns `equiv_tone` records). All 120
tone decisions agree at the nominal and fast anchors, with settled states
within 0.091 mV. At `ss/125C/2.97V` neither deck decides against its own
`x2` (33 errors at 5 ns), the first disagreement is at 0.03 mV, inside the
trip region (31.22 mV at 5 ns), and the settled states differ by at most
0.60 mV; 32 decisions differ over the window as the loops run opposite
patterns near zero. The differential envelopes agree within 0.35 %, 2.39 %
and 0.24 % (`x1`), where the slow anchor's figure was 10.84 % at 5 ns. The
node envelopes of `x2` miss the 5 % limit at every anchor and those of `x1`
at the slow and fast ones: 6.0 and 6.5 %, 7.2 and 6.0 %, 30.3 and 33.0 %
(`x2`); 5.2 % (`x1p`, slow) and 6.1 and 11.2 % (fast). The verdict is FAIL on
those.

In the 5 ns and 1 ns captures, superseded for zero input by that record, the
reductions pass at the nominal anchor and fail at the slow and fast anchors
under their half-supply read rule. All nine waveform digests match the
original fleet captures.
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
  retains charge on its internal nodes. The 45-point `comparator_trip` record
  has this corner: both strobes trip within ±0.5 mV of zero there, so neither
  the strobe's shape nor the comparator accounts for these errors, and at
  0.25 ns the reference makes none. The 1 ns repeat reproduces the roughly
  13 % DC difference in the differential `x1` envelope.
- `ff/-40C/3.63V` — The generator strobes 2.65 ns early. All 120 tone
  decisions agree and the settled states differ by at most 0.091 mV.
  The `x2` node envelopes differ by up to 33 % across the captures, while
  both differential envelopes agree within 1.1 %. The switched common-mode
  transient follows the phase-edge shape.

**Time step of the loop captures.** `equiv_dc` and `equiv_tone` ran at a 5 ns
largest step and `equiv_dc_fine` at 1 ns. The reference deck's comparator is
strobed by the transistor clock generator, whose edges are internal nodes and
not breakpoints of the solver's grid: at `ss/125C/2.97V` a 1 ns step takes the
strobe's rise in one step (`phi1` reads -0.005 V at one sample and 2.108 V at
the next, 0.31 ns later), so the latch begins to regenerate between samples,
and the decisions that follow depend on the step. A local probe of the first
20 clocks on the dispatch host (ngspice 47, `num_threads` 1; not a record)
counts the reference's errors against its own `x2`:

| Largest step | Reference errors in 20 clocks | Reference `x2` (mV) |
|---|---:|---|
| 1 ns | 9 | -74 to +31 |
| 0.25 ns | 0 | -31 to +31 |

At 0.25 ns the reference settles into the fast deck's four-clock idle pattern,
mirrored, where its `x2` wanders to -74 mV at 1 ns. The fast deck's ideal
phases are independent sources, whose edge corners are breakpoints, and it
makes no error at either step. `equiv_dc_fine` and `equiv_tone` now run
0.25 ns.

**The tone's first half-wave (`equiv_tone_half`).** The 120-clock windows
reach 0.293 V differential, and in them the reference's `x1` node envelopes
are 0.88 to 1.02 Vpp and its differential `x1` envelope 1.77 to 1.98 Vpp,
where the 16,384-clock `swing_tone` shards measure 1.27 to 1.38 and 2.43 to
2.62 Vpp. `equiv_tone_half.request.json` compares the decks over the drive's
first half-wave at the three anchors: the `equiv_tone.spice` deck for 2048
clocks (500 µs), from reset through the 1.6 V peak to the next zero
crossing, at the same 0.25 ns step. The transient holds about 2.4 million
solver samples: over the 120-clock window the solver runs at its largest
step (median 0.250 ns, mean 0.209 ns). The request exports the 20 vectors
the reduction reads (`options.waveform_vectors`: both decks' phases,
decision, integrator nodes and comparator tail nodes; the input-pair drains
stay on the worker) and keeps every second sample
(`options.waveform_decimate: 2`, 0.5 ns resolution). The recorder refuses a
point whose capture the worker decimated by another stride, or not at all,
as incomplete, and names the stride in the record. The 120-clock units took
256 to 286 s on the fleet, so 2048 clocks are about 1.1 to 1.4 h per anchor:
one `simlong` job of three units.

**Decimation probe, not a record** (nominal anchor, 120 clocks, dispatch
host, ngspice 47p1, `num_threads` 1, 2026-12-26, 412 s; the request's
options on `equiv_tone.request.json`'s nominal unit). Through the decimated
waveform the states, decisions and strobe timing reproduce the fleet's 0.25 ns
record to every printed digit: `x1_diff_max_v` 2.16018e-05 V,
`x2_diff_max_v` 5.02844e-05 V, 120 matched decisions, strobe lag -0.133 to
-0.031 ns, `ref_x2_move_max_v` 12.14 mV. The envelopes are the extreme
sample of a narrow excursion, so the stride moves each deck's envelope by a
few millivolts and their differences by up to 11 mV: the decimated capture
reads `x1p` 3.94 mV (fleet 3.16), `x1n` 8.75 (9.76), `x2p` 26.07 (28.74),
`x2n` 30.03 (30.38), `x1` 4.81 (6.60) and `x2` 14.27 (25.25). The same run's
undecimated raw file gives 3.1638, 9.7602, 28.7364, 30.3847, 6.5964 and
25.2544 mV, the fleet's figures to the printed digit, so the stride and not
the simulator makes the difference. Over 2048 clocks the envelopes reach
1.3 to 2.6 Vpp and a 10 mV error on a difference is under 1 % of them,
against the 5 % limit. This probe exported no tail node; its reduction ran
with placeholder tail columns, so its `*_tail_before_*` figures are not
measurements, and the request now exports them.

**512-clock probes, not records** (nominal and fast anchors, the
`equiv_tone.spice` deck over 512 clocks, 125 µs, the tone to 1.13 V; dispatch
host, 1294 and 1419 s; the request's options). The decimated waveform and
the undecimated raw file give the same states, decisions and strobe timing
at both anchors to six digits; the envelope differences move by up to 9 mV
with the stride (nominal `x1` 35.8 against 41.6 mV, `x2` 19.3 against
28.1). The first disagreement between the decks is inside the trip region
at both anchors (`x2` 0.65 mV at clock 306, 0.45 mV at clock 169) and 35 and
62 decisions then differ, with neither deck deciding against its own `x2`
and no unresolved read. At the nominal anchor the reference's `x1` node
envelopes grow to 1.09 and 1.16 Vpp and its differential `x1` envelope to
2.24 Vpp (0.91 to 0.99 and 1.90 over 120 clocks); the fast deck's differ by
0.8 % and 2.3 % (`x1p`, `x1n`), 6.1 % and 6.4 % (`x2p`, `x2n`), 1.6 %
(`x1`) and 2.9 % (`x2`), and `x2_diff_max_v` is 1.25 mV over the 306 shared
clocks. At the fast anchor the node envelopes differ by 8.5 %, 9.1 %, 25 %
and 33 % and the differential ones by 0.05 % and 0.05 %: the reference's
switched common-mode transient follows its generator's edges, as in the
120-clock windows.

**2048 clocks at 0.25 ns**
([fleet record](modulator/records/20261227-010206-ff6b869-equiv_tone_half.md),
job `klt-sim-83c334c612f0` on an `m6i.4xlarge`, 4498 to 4946 s per unit,
1.22 to 1.29 million decimated samples each). Over the tone's first
half-wave through its 1.6 V peak neither deck decides against its own `x2`
at any anchor, and no read is unresolved. The decks part inside the trip
region (first disagreement at `|x2|` 0.65, 0.03 and 0.45 mV, after 306, 4
and 169 shared clocks) and then run different patterns: 339, 489 and 381
decisions differ. Through the shared clocks the settled states differ by at
most 0.14 and 1.25 mV (`x1`, `x2`; nominal), 0.60 and 0.22 mV (slow) and
0.20 and 0.49 mV (fast); the nominal `x2` figure misses the 1 mV limit.
Across the three anchors the reference's envelopes reach 1.17 to 1.32 Vpp
on the `x1` nodes and 2.34 to 2.57 Vpp differentially. The fast deck's
differential envelopes are within 0.84 % and 2.4 % (nominal), 1.6 % and
4.4 % (slow) and 1.2 % and 1.6 % (fast) of them;
its `x1` node envelopes within 0.69 % and 2.3 % (nominal), 1.9 % and 1.2 %
(slow) and 6.6 % and 9.7 % (fast); its `x2` node envelopes within 7.1 %
and 6.4 % (nominal), 0.6 % and 6.3 % (slow) and 24 % and 32 % (fast). Seven
node limits and the nominal `x2_diff_max_v` are missed; the verdict is FAIL
on those. The 512-clock probes reproduce the nominal and fast rows over
their shared clocks (306 and 169 matched clocks, 1.25 and 0.49 mV). The
generator's strobe is 4.85 to 5.10 ns later than the ideal phases at the
slow anchor and 2.60 to 2.75 ns earlier at the fast one.

**The tone's negative half-wave from reset (`equiv_tone_half_neg`).**
`equiv_tone_neg.spice` is `equiv_tone.spice` with its two sine sources
inverted (`SIN(1.65 -0.8 1k 9785.625n)` on `vinp`, `+0.8` on `vinn`), so the
drive starts at a falling zero crossing at the reset release and its negative
half-wave comes first; every other card is the same. `equiv_tone_half_neg.request.json`
is `equiv_tone_half.request.json` with that deck: 2,048 clocks at 0.25 ns from
reset through the -1.6 V peak to the next zero crossing, decimated by 2, at
the three anchors. This is the row 2.9 drive at a 180° start phase, not the
second half-wave of the rising start, which follows 2,048 clocks of the loop's
history: that comparison would need 4,096 clocks at 0.25 ns in one transient,
about twice the 4,390 to 4,946 s a half-wave takes, past the 7,200 s ceiling. The negative half-wave from reset exercises the decks' difference
with the DAC's other polarity first, and the fast anchor's switched
common-mode transient over it.

**The tone's negative half-wave from reset at 0.25 ns**
([fleet record](modulator/records/20261229-034916-4baba0c-equiv_tone_half_neg.md),
job `klt-sim-5d8e8fc79b8d` on a Spot `m6i.4xlarge`, submitted 02:20 UTC on
2026-12-29 and launched at 02:23 UTC, 4,390 to 4,764 s per unit). Through
the negative half-wave to its -1.6 V peak neither deck decides against its
own `x2` at any anchor, at none of the eight instants about the strobe, and
no read is unresolved. The decks part inside the trip region (first
disagreement at `|x2|` 0.66, 1.44 and 0.44 mV, after 306, 39 and 169 shared
clocks) and then run different patterns: 351, 428 and 377 decisions differ.
Through the shared clocks the settled states differ by at most 0.14 and 1.28
mV (nominal), 0.64 and 2.25 mV (slow) and 0.20 and 0.49 mV (fast): the
nominal and slow `x2` figures miss the 1 mV limit, where over the rising
half-wave only the nominal anchor did (1.25 mV; the slow anchor's 0.22 mV
was taken over four shared clocks, this over 39). Across the three anchors
the reference's envelopes reach 1.16 to 1.32 Vpp on the `x1` nodes and 2.31
to 2.57 Vpp differentially, against 1.17 to 1.32 and 2.34 to 2.57 over the
rising half-wave, and 0.41 to 0.50 Vpp on the `x2` nodes and 0.65 to 0.75
Vpp differentially. The fast deck's differential envelopes are within 0.97 %
and 1.3 % (nominal), 0.35 % and 2.9 % (slow) and 1.8 % and 1.4 % (fast) of
them; its `x1` node envelopes within 2.3 % and 0.44 % (nominal), 0.84 % and
0.24 % (slow) and 10.1 % and 6.1 % (fast); its `x2` node envelopes within
6.0 % and 6.8 % (nominal), 6.1 % and 3.9 % (slow) and 33 % and 25 % (fast).
Seven node limits and the nominal and slow `x2_diff_max_v` are missed; the
verdict is FAIL on those. The generator's strobe is 4.85 to 5.10 ns later
than the ideal phases at the slow anchor and 2.56 to 2.73 ns earlier at the
fast one, as over the rising half-wave. The fast anchor's `x1p` difference,
10.1 %, exceeds the rising half-wave's 6.6 %, and `x2p` reaches 33.5 %
against 32.8 %: both widen the bound of the next section.

**Batch fleet, 2026-12-26.** Between 23:06 and 23:53 UTC every launch was
first refused with `batch_no_capacity` (`shared_vcpu_budget`: 80 to 96 vCPU
running and 128 to 224 vCPU reserved against 224, the oldest launch
reservations 45 h old; [2am#10366](https://github.com/2AMLogic/2am/issues/10366)
tracks the stale holds). With `--wait-for-capacity 600`,
`equiv_tone_half` launched on its fifth attempt at 23:33:33 UTC
(`klt-sim-83c334c612f0`, an `m6i.4xlarge`). The `swing_tone` client's first
shard was uploaded (`klt-sim-646502800201`) but not launched, and the other
sixteen stayed `pending` when its wait ran out; a later increment re-runs the
same `--submit-only` command. `pcm_capture` was refused through two
600 s waits (`klt-sim-77b96c399e61`, `klt-sim-77b6a0fabc45`; nothing
launched). Nothing beyond the single-corner probes above ran on the shared
worker. A `--submit-only` receipt written by a shell without `$PDK_ROOT`
records the PDK include as unverifiable, and `--attach <job id>` refuses it;
attaching from an empty `-o` directory collects under the runner's own
include digests instead.

**Batch fleet, 2026-12-27.** From 01:37 UTC the `pcm_capture` launch was
refused at every attempt of a blocking `--wait-for-capacity 600` client up to
02:20 UTC
(`klt-sim-9ddc6a88ef85`, `klt-sim-6aafa15a0c51`, `klt-sim-abd55b9bf2cd`,
`klt-sim-ee9d7dffb6e5`): first the shared vCPU
budget (96 to 208 vCPU running or reserved against 224), then the `simlong`
slice (`BATCH_SIMLONG_MAX_VCPU` 64: 48 to 64 vCPU running; the stale
reservations of the day before were released by 02:04 UTC and other
launches took their place). The job is one instance of up to 32 vCPU, so it
needs the slice below 32. `swing_tone` was not submitted again: its first
shard (`klt-sim-646502800201`) is still `pending`, and four shards would hold
the whole slice. Nothing ran on the shared worker beyond the single-corner
probes above. From 03:39 UTC `pcm_capture` cleared a `--wait-for-capacity
3600` client on its sixth attempt (`batch_no_capacity` on the first five:
224 vCPU running against `BATCH_MAX_VCPU=224`, image profile `simlong`) and
launched at 03:58:49 UTC as `klt-sim-8de406ee5919` on an `m6i.4xlarge`
and ran to the 7,200 s job ceiling without a capture ("The FFT record"). The 0.05 ns `comparator_trip` request (`sim` profile,
three jobs of 15 over the same wait) launched two shards at once
(`klt-sim-1e58568b3f93`, `klt-sim-fa3a0ff4c536`) and its third
(`klt-sim-39ab3937aad1`) at 05:01 UTC, after an hour of `shared_vcpu_budget`
refusals. The `swing_tone` client of 06:45 UTC (blocking,
`--wait-for-capacity 3600`, the request's cap of four shards in flight)
launched shards 0, 1 and 3 at 06:51 to 06:53 UTC on `m6i.4xlarge`
instances, after six minutes of `profile_vcpu_slice` refusals, and ran them
to collection in 2,480 s each; shard 2 (`klt-sim-56aab575ca89`), launched at
06:45 UTC, was reclaimed by Spot 121 s in and had not run again by 07:50 UTC.
With the slice at 48 of 64 vCPU, shard 4 launched at 07:21 UTC and
shards 5 to 7 at 07:34 to 07:35 UTC as other jobs ended; shards 8 to 11
followed at 08:04 to 08:20 UTC; shard 9
(`klt-sim-0ca6096ffe51`) was reclaimed by Spot at 2,457 s. The client was
interrupted at 09:04 UTC once shards 10 and 11 were collected: its merged
report holds the same 80 passing corners as the ten records, the other 55
are `lost_shard`, and its shard map stays resumable. The stale
`--submit-only` shard of the day before (`klt-sim-646502800201`, uploaded
at 23:06 UTC and never launched in 7.5 h) was cancelled before the launch.

## Row 2.9 grade over the grid

`analysis/swing_grade.py` (`python3 -I sim/analysis/swing_grade.py`, no
simulation) accounts for the 45 PVT points at each of the three MIM sections
(135) under every swing drive. A point is measured when some record holds all
six of its fractions and no later record voided that capture; the newest such
capture is the one graded. A point that a record attempted without one is
incomplete, and a point that no record attempted is missing. Neither counts as
a limit miss. A measured point is over when any fraction exceeds 70 %. The
figures are `sd_mod_fast`'s as recorded; the next section says which verdicts
outlast its difference from `sd_mod`.

| Drive | Measured | Over 70 % | Within | Incomplete | Missing |
|---|---:|---:|---:|---:|---:|
| `swing_tone` | 135 | 135 | 0 | 0 | 0 |
| `swing_peak_pos` | 135 | 135 | 0 | 0 | 0 |
| `swing_peak_neg` | 135 | 135 | 0 | 0 | 0 |
| `swing_dc_pos` | 3 | 3 | 0 | 0 | 132 |
| `swing_dc_neg` | 3 | 3 | 0 | 0 | 132 |
| `swing_dc_zero` | 3 | 1 | 2 | 0 | 132 |
| `swing_dc_p08` | 3 | 2 | 1 | 0 | 132 |
| `swing_dc_n08` | 3 | 2 | 1 | 0 | 132 |

Worst corner per metric, over each drive's measured points. A three-point drive
has only the three typical-MIM anchors to choose from, so its worst corner is
not a grid worst corner. `swing_decision` repeats the `swing_tone` drive at the
anchors to probe decisions and is not counted again.

| Drive | `x1_vdd_frac` | `x1p_range_frac` | `x1n_range_frac` | `x2_vdd_frac` | `x2p_range_frac` | `x2n_range_frac` |
|---|---|---|---|---|---|---|
| `swing_tone` | 0.8722 `ff_mimss/-40C/2.97V` | 1.7010 `fs_mimss/125C/2.97V` | 1.7000 `fs_mimss/125C/2.97V` | 0.2538 `ff_mimss/125C/2.97V` | 0.7698 `ff/125C/2.97V` | 0.7718 `ff/125C/2.97V` |
| `swing_peak_pos` | 0.9548 `fs_mimss/-40C/2.97V` | 1.8760 `ss_mimss/125C/2.97V` | 1.8120 `fs/125C/2.97V` | 0.2543 `ff_mimss/27C/2.97V` | 0.7742 `ff_mimff/125C/2.97V` | 0.7728 `ff_mimff/125C/2.97V` |
| `swing_peak_neg` | 0.9677 `ff_mimss/-40C/2.97V` | 1.8270 `fs_mimss/125C/2.97V` | 1.8910 `fs_mimss/125C/2.97V` | 0.2536 `ff_mimss/125C/2.97V` | 0.7736 `ff_mimff/125C/2.97V` | 0.7696 `ff_mimff/125C/2.97V` |
| `swing_dc_pos` | 0.8798 `ss/125C/2.97V` | 1.8570 `ss/125C/2.97V` | 1.7940 `ss/125C/2.97V` | 0.2284 `ss/125C/2.97V` | 0.7075 `ss/125C/2.97V` | 0.6465 `ss/125C/2.97V` |
| `swing_dc_neg` | 0.8637 `ss/125C/2.97V` | 1.7610 `ss/125C/2.97V` | 1.8230 `ss/125C/2.97V` | 0.2287 `ss/125C/2.97V` | 0.6314 `ss/125C/2.97V` | 0.7078 `ss/125C/2.97V` |
| `swing_dc_zero` | 0.5318 `ss/125C/2.97V` | 1.1470 `ss/125C/2.97V` | 1.1470 `ss/125C/2.97V` | 0.1934 `ss/125C/2.97V` | 0.6497 `ss/125C/2.97V` | 0.6497 `ss/125C/2.97V` |
| `swing_dc_p08` | 0.7082 `ss/125C/2.97V` | 1.4640 `ss/125C/2.97V` | 1.4740 `ss/125C/2.97V` | 0.2100 `ss/125C/2.97V` | 0.6673 `ss/125C/2.97V` | 0.6462 `ss/125C/2.97V` |
| `swing_dc_n08` | 0.7082 `ss/125C/2.97V` | 1.4740 `ss/125C/2.97V` | 1.4640 `ss/125C/2.97V` | 0.2100 `ss/125C/2.97V` | 0.6462 `ss/125C/2.97V` | 0.6676 `ss/125C/2.97V` |
| all drives | 0.9677 `ff_mimss/-40C/2.97V` | 1.8760 `ss_mimss/125C/2.97V` | 1.8910 `fs_mimss/125C/2.97V` | 0.2543 `ff_mimss/27C/2.97V` | 0.7742 `ff_mimff/125C/2.97V` | 0.7728 `ff_mimff/125C/2.97V` |

**Row 2.9 fails.** All 405 points of the three sinusoidal start phases are over
the limit, and so are both DC endpoints at all three anchors. DC coverage
reaches both endpoints (+1.6 V and -1.6 V) at the three anchors only; zero and
+/-0.8 V are likewise at the anchors, and the other 124 of the 129 levels of
the B check have no record.

**Capture window.** Every swing request's `.meas MAX`/`MIN` cards start at
9785.62 ns, 5 ps before the reset release, and end 2^14 clocks after it, so
the extrema include the startup and every charge-transfer excursion. A capture
whose `capture_end_s` is short is incomplete.

**The linear range.** Each node fraction divides by the `ota_range` figure of
the same PVT point: the smaller of the two sides' 6 dB boundaries, so the range
is symmetric about VCM and conservative on the wider side. It serves both
integrators because both instantiate `sd_ota`, biased at 20 uA as in the
bench. It serves all three MIM sections because `sd_ota` holds no capacitor and
the gain is taken at 10 Hz, where neither the load nor the integrating
capacitor sets it. It is the OTA's range under an ideal average common-mode
loop. It does not include the switched common-mode offset (up to 92 mV in the
`ota_settle` records), and the 6 dB edge is a choice of the bench: the narrower
3 dB edge would raise every node fraction.

## What the reduced deck's verdicts survive

Every swing figure above row 2.9's limit or below it comes from
`sd_mod_fast`. `analysis/reduced_deck_bound.py` (`python3 -I
sim/analysis/reduced_deck_bound.py`, no simulation) takes, per envelope, the
largest relative difference `r` from `sd_mod` in the four 0.25 ns
records ([zero input](modulator/records/20261226-211836-dd7f1ef-equiv_dc_fine.md),
[tone, 120 clocks](modulator/records/20261226-213203-073278d-equiv_tone.md),
[tone, first half-wave](modulator/records/20261227-010206-ff6b869-equiv_tone_half.md),
[tone, negative half-wave](modulator/records/20261229-034916-4baba0c-equiv_tone_half_neg.md)),
and reads each fast-deck fraction `f` as the interval `f / (1 + r)` to
`f / (1 - r)`. The two nodes of an integrator each take their own `r`
(`p` / `n` in the column heads), and their verdicts are then combined. A cell is **miss / open / pass** points: the interval wholly
over 70 %, straddling it, or wholly within it. A point misses if any metric
misses and passes only if all four pass. Each point is taken from its newest
record. A record that supersedes a capture and marks its point `INCOMPLETE`
voids it until a later complete capture; `MISSING` voids nothing.

| Drive | Points | `x1_vdd` (±2.4 %) | `x1 node` (±10.1 / 11.2 %) | `x2_vdd` (±4.7 %) | `x2 node` (±33.5 / 33.0 %) | Point |
|---|---:|---:|---:|---:|---:|---:|
| `swing_tone` | 135 | 96 / 37 / 2 | 116 / 19 / 0 | 0 / 0 / 135 | 0 / 30 / 105 | 116 / 19 / 0 |
| `swing_peak_pos` | 135 | 135 / 0 / 0 | 135 / 0 / 0 | 0 / 0 / 135 | 0 / 30 / 105 | 135 / 0 / 0 |
| `swing_peak_neg` | 135 | 135 / 0 / 0 | 135 / 0 / 0 | 0 / 0 / 135 | 0 / 30 / 105 | 135 / 0 / 0 |
| `swing_dc_pos` | 3 | 3 / 0 / 0 | 3 / 0 / 0 | 0 / 0 / 3 | 0 / 1 / 2 | 3 / 0 / 0 |
| `swing_dc_neg` | 3 | 3 / 0 / 0 | 3 / 0 / 0 | 0 / 0 / 3 | 0 / 1 / 2 | 3 / 0 / 0 |
| `swing_dc_zero` | 3 | 0 / 0 / 3 | 1 / 0 / 2 | 0 / 0 / 3 | 0 / 1 / 2 | 1 / 0 / 2 |
| `swing_dc_p08` | 3 | 0 / 1 / 2 | 1 / 2 / 0 | 0 / 0 / 3 | 0 / 1 / 2 | 1 / 2 / 0 |
| `swing_dc_n08` | 3 | 0 / 1 / 2 | 1 / 2 / 0 | 0 / 0 / 3 | 0 / 1 / 2 | 1 / 2 / 0 |

- Every point of both exact peaks and of both DC endpoints still misses at
  this `r`, on `x1_vdd`.
- From a rising zero crossing, 19 of 135 points are open. At 37 the `x1_vdd`
  verdict (fast-deck figures of 67.1 to 87.2 % of VDD over the grid) is inside
  the difference, and at 19 of those so is the `x1` node verdict: the negative
  half-wave's 10.1 % on `x1p` at the fast anchor moves the edge of a certain
  miss from a fast-deck node fraction of 0.746 to 0.771, so 19 points are
  open there where 5 were.
- The half-levels are open at two of three anchors. Reference captures, or a
  tighter bound, are needed there. The next subsection settles part of these
  open points on `sd_mod` itself.
- The `x2` node verdict is open at 30 of each full drive's 135 points and
  one of each three-anchor drive's: its `r` comes from the switched
  common-mode transient at the fast anchor (33.5 % on `x2p` over the negative
  half-wave, 32.8 % over the first). `x2_vdd` passes everywhere.

`r` is an observed difference, not a proven bound. It was measured over at
most 2,048 clocks, at three typical-MIM points, for zero input and the tone's
half-wave from a rising and from a falling zero crossing. Applying it to
16,384-clock captures, the other PVT points, the other MIM sections, the
rising start's own second half-wave, the peak start phases and the DC drives
is an extrapolation. So is the change of time step: the swing captures ran with a
5 ns maximum step, the paired comparisons with 0.25 ns (the first half-wave's
export keeps every second sample), and `r` does not include what the coarser
step does to a figure. It bounds envelopes only: it does **not** bound the SNDR, ENOB
or SFDR of the FFT record, which describe the ideal-phase loop, and past the
first trip-region disagreement the two decks' decision sequences differ.

### Open points run on `sd_mod` itself

An envelope over part of a capture can only be smaller than over all of it, so
a fraction over 70 % in the first 2048 clocks of `sd_mod` is a miss of the
reference, with no reduced-deck bound needed. The `ref_swing_*` decks are the
swing decks with `sd_mod` (transistor clock generator) in place of
`sd_mod_fast`, run from reset at a 0.25 ns largest step ([ref_swing_tone 20261229-072152](modulator/records/20261229-072152-49e800a-ref_swing_tone.md), [ref_swing_tone 20261229-080033](modulator/records/20261229-080033-37b90b6-ref_swing_tone.md), [ref_swing_dc_n08 20261229-085202](modulator/records/20261229-085202-37b90b6-ref_swing_dc_n08.md), [ref_swing_tone 20261229-085210](modulator/records/20261229-085210-37b90b6-ref_swing_tone.md), [ref_swing_tone 20261229-220528](modulator/records/20261229-220528-fd321e0-ref_swing_tone.md), [ref_swing_tone 20261229-234235](modulator/records/20261229-234235-fefcb70-ref_swing_tone.md)).
`ref_swing_dc_p08_512` is the `ref_swing_dc_p08` deck cut to the first 512
clocks (to 134.8 µs) at its first unit only, a single-corner run on the
dispatch host ([ref_swing_dc_p08_512 041628](modulator/records/20261230-041628-65f2467-ref_swing_dc_p08_512.md)).
`ref_swing_dc_p08_ff.request.json` is the `ref_swing_dc_p08` request narrowed
to its second unit, run over the full 2048 clocks on the dispatch host with
`--backend local`, and recorded with `--request`
([ref_swing_dc_p08 060039](modulator/records/20261230-060039-f7de3fd-ref_swing_dc_p08.md)).
That record marks the first unit `MISSING` and so reads `FAIL` on a run
problem, not on a limit; `MISSING` voids nothing, and the 512-clock miss at that
point stands.
A fraction within 70 % in any of these windows settles nothing.

| Drive | Open on the reduced deck | Miss on `sd_mod` | Still open |
|---|---:|---:|---:|
| `swing_tone` | 19 | 19 | 0 |
| `swing_dc_p08` | 2 | 1 | 1 |
| `swing_dc_n08` | 2 | 1 | 1 |

- All 19 open points from a rising zero crossing miss on `sd_mod`, each on an
  `x1` node fraction. With the reduced deck's certain misses, no point of the
  135 passes row 2.9 on this drive.
- At -0.8 V DC, `typical/27C/3.30V` misses on `sd_mod`. `ff/-40C/3.63V` is
  within 70 % over the window and stays open.
- At +0.8 V DC, `typical/27C/3.30V` misses on `sd_mod` within 512 clocks:
  `x1_vdd` 83.4 %, `x1p` and `x1n` 0.824 and 0.945 of range.
  `ff/-40C/3.63V` is within 70 % over 2048 clocks and stays open:

  | `x1p` | `x1n` | `x2p` | `x2n` | `x1_vdd` | `x2_vdd` |
  |---:|---:|---:|---:|---:|---:|
  | 0.6780 | 0.6344 | 0.2620 | 0.2421 | 0.6148 | 0.1923 |

  Its window ends at 509.8 us, its mean supply current is 0.716 mA, and its
  decision probe flags nothing. The node fractions divide by the `ota_range`
  figure described above, under an ideal average common-mode loop, at typical
  MIM only.
- The probe flags a late-window disagreement on `sd_mod` at
  `sf_mimff/27C/3.63V` (tone, maximum windowed `|x2|` 15.05 mV) and at
  `typical/27C/3.30V` (-0.8 V DC, 37.33 mV; +0.8 V DC, 36.52 mV). The `equiv_*` records saw none
  on the reference in their windows. The probe gives no count or time of the
  clocks and checks neither rail validity nor `x2` at the strobe, so whether
  these are wrong decisions is not established.
- The `x2` node verdicts that are open at points which already miss elsewhere
  are not addressed: a partial window cannot show a pass.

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

**Start phases and the late-window probe.** Spec row 2.9's B check starts the
tone at a rising zero crossing and at either peak. `swing_decision.spice`
adds five voltage-sensing sources to `swing_tone.spice`. A `PULSE` opens
the window from 100 to 140 ns of each clock, between the `phi1` strobe
(28.19 ns) and `phi2` integration (150.18 ns). For `|x2| > 5 mV`, the
probe compares `q > VDD/2` with the sign of `x2p - x2n` in that window.
Within the trip region the sign source follows `q` (spec row 3.6).
The two `.meas MAX` cards return the maximum windowed disagreement
(`decision_error_flag`, limit 0) and the maximum of that signal times
`|x2|` (`decision_error_max_abs_x2_v`). Both rows must be measured for a
point to enter the totals. A positive flag is a measured limit miss.

The maxima detect **late-window threshold disagreements**. For example,
`q = 0.6 · VDD` with positive `x2 > 5 mV` yields a zero flag. The
`equiv_dc` grader would classify that latch voltage as unresolved. It
checks the rails (at most 0.1 or at least 0.9 VDD) and samples `x2` at
the strobe. The swing probe supplies neither the rail check nor a count
of individual decisions.

**Exact peaks at reset release.** `swing_peak_pos.spice` and
`swing_peak_neg.spice` change only the two sine sources. The six arguments
are offset, amplitude, frequency, delay, damping and phase. For example,
`SIN(1.65 0.8 1k 9785.625n 0 90)` gives 2.45 V on `vinp` at release and
the matching negative amplitude gives 0.85 V on `vinn`. The 270° phase
exchanges the two voltages. In the earlier seven-argument form
`SIN(1.65 0.8 1k 9785.625n 0 0 90)`, the sixth argument sets phase to zero.
The source-only test in `test_record_subblocks.py` measures the differential
voltage at the reset edge in ngspice 47. It reads 0, +1.600 and −1.600 V
for the three decks. Both exact peaks are recorded at all 45 points at
2.97 V, including the slow anchor `ss/125C/2.97V` ("The peak start phases at
2.97 V", below). Across 3.30 V and 3.63 V the records cover 90 (positive)
and 90 (negative) of 90 points each ("The exact peaks at 3.30 V and 3.63 V").
Both exact peaks are measured at both anchors: at the fast anchor
`ff/-40C/3.63V` the positive peak costs 78.2 % of VDD and the negative peak
79.6 %, and at the nominal anchor `tt/27C/3.30V` the positive peak 83.5 %
and the negative peak 83.5 %.

**Archived near-peak starts.** The two peak decks used on 2026-12-27
started the sine at its peak at time zero. At reset release it was
`360° × 1 kHz × 9.785625 µs = 3.52°` past the peak, giving ±1.59698 V
differential. The earlier local probes (nominal point, 512 post-reset
clocks, ngspice 47, one thread, 96 to 126 s each) found zero threshold
disagreements in the three decks. Inverting the sign source gave 1 and
43.6 mV. The positive near-peak start gave `x1` from -1.376 to +0.612 V
against -1.142 to +0.863 V at the rising zero crossing, with `x1p` down
to 0.965 V against 1.101 V.

The three `*_anchors.request.json` files select the three typical-MIM
anchors in one job per bench (`--request` to the recorder). Three jobs
(`klt-sim-663ed080723b`, `klt-sim-67782eb5eff9`, `klt-sim-ce908516f8ae`,
`m6i.4xlarge`, launched 18:54 UTC on 2026-12-27 after one capacity
refusal, 2,525 to 2,620 s per unit) were collected by one `--batch-set`
client at 19:46 UTC. All nine units reached 4.009785625 ms and reported
**zero late-window threshold disagreements over 16,384 clocks**.
The 55 errors in 120 clocks at the slow anchor in `equiv_dc` used the
transistor clock generator, a 5 ns step and the strobe-based comparison.

The records each cover 3/135 points and fail row 2.9.
[Rising zero crossing](modulator/records/20261227-195213-e7a9ad5-swing_decision.md),
[near positive peak](modulator/records/20261227-195213-e7a9ad5-swing_peak_pos.md),
[near negative peak](modulator/records/20261227-195213-e7a9ad5-swing_peak_neg.md).
To replay these reports use commit `9f7185e` for the as-run deck bytes,
the corresponding anchor request and the recorded `ota_range` input.
The rising-zero-crossing deck's comment changed after the run. The peak
decks also changed their sine sources.

The graded `x1_vdd_frac` is `2 × max(|x1_min|, |x1_max|) / VDD`, computed
from the unrounded extrema by `swing_eval.from_extrema`.

| Anchor | Start at reset release | `x1` differential (V) | `x1_vdd_frac` | `x1p` (V) | `x1n` (V) |
|---|---|---|---:|---|---|
| `tt/27C/3.30V` | rising zero crossing | -1.2665 to 1.2652 | 76.8 % | 1.0386 to 2.3045 | 1.0393 to 2.3051 |
| | near positive peak | -1.3761 to 1.2640 | 83.4 % | 0.9652 to 2.3039 | 1.0399 to 2.3413 |
| | near negative peak | -1.2640 to 1.3761 | 83.4 % | 1.0399 to 2.3413 | 0.9652 to 2.3039 |
| `ss/125C/2.97V` | rising zero crossing | -1.1763 to 1.1639 | 79.2 % | 1.0642 to 2.2353 | 1.0709 to 2.2405 |
| | near positive peak | -1.3055 to 1.1762 | 87.9 % | 0.9860 to 2.2407 | 1.0641 to 2.2914 |
| | near negative peak | -1.1746 to 1.2815 | 86.3 % | 1.0650 to 2.2798 | 0.9984 to 2.2400 |
| `ff/-40C/3.63V` | rising zero crossing | -1.3072 to 1.2938 | 72.0 % | 1.0282 to 2.3287 | 1.0349 to 2.3354 |
| | near positive peak | -1.4180 to 1.3017 | 78.1 % | 0.9458 to 2.3327 | 1.0310 to 2.3638 |
| | near negative peak | -1.3017 to 1.4430 | 79.5 % | 1.0310 to 2.3793 | 0.9362 to 2.3327 |

Both near-peak starts widen the symmetric envelope at every anchor.
The nominal pair reaches 83.4 % of VDD with `p` and `n` exchanged.
The largest fraction at the slow anchor is 87.9 % at the positive start,
up from 79.2 %. At the fast anchor it is 79.5 % at the negative start,
up from 72.0 %. The two peak magnitudes differ by 24 mV at the slow
anchor and 25 mV at the fast anchor. The largest slow-anchor `x1` node
fraction grows from 1.65 to 1.86 of its `ota_range` range.

The probe sources sense voltages without loading the nodes. The two
rising-zero-crossing runs nevertheless differ numerically. At the fast
anchor `x1_max` falls from 1.310582 V in
[the swing_tone shard](modulator/records/20261227-080429-a228346-swing_tone.md)
to 1.293757 V in `swing_decision` (16.8 mV). At the slow anchor
[the swing_tone shard](modulator/records/20261227-081906-a228346-swing_tone.md)
exceeds the 70 % node limit on `x2n`, while `swing_decision` exceeds it
on `x2p`. Both runs fail row 2.9 on both `x1` nodes at all three anchors.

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
does not establish a full-tone error bound for them.

**Captures through their endpoint (2026-12-27).** 17 shards carry the
endpoint measurement at every point: `capture_end_s` reads 4.01 ms at all
135, so these are the first captures whose duration is verified, and the
first complete grade of the row 2.9 drive at any point. Each of the first
ten shards ran 2,475 to 2,584 s on an `m6i.4xlarge`, 2,299 to 2,538 s per
unit. Each record grades eight points and marks the other 127 MISSING.
[Shard 0](modulator/records/20261227-074635-3b162c8-swing_tone.md)
(`klt-sim-bdd34e6ba379`: eight `typical` points), [shard
1](modulator/records/20261227-074642-3b162c8-swing_tone.md)
(`klt-sim-983925c6da07`: `typical/125C/3.63V` and seven `typical_mimff`),
[shard 3](modulator/records/20261227-074643-3b162c8-swing_tone.md)
(`klt-sim-d1de3c4c1a26`: three `typical_mimss` and five `ff` points; it
supersedes the second archived shard, whose eight points these are and
reproduce to the printed digit), [shard
4](modulator/records/20261227-080429-a228346-swing_tone.md)
(`klt-sim-f3b326ac1267`: four `ff` and four `ff_mimff`), [shard
5](modulator/records/20261227-081903-a228346-swing_tone.md)
(`klt-sim-7a84548e42d7`: four `ff_mimff` and four `ff_mimss`), [shard
6](modulator/records/20261227-081904-a228346-swing_tone.md)
(`klt-sim-6941e9ae4525`: four `ff_mimss` and the first four `ss` points at
2.97 V), [shard 7](modulator/records/20261227-081906-a228346-swing_tone.md)
(`klt-sim-e06bd765bdac`: the other five `ss` points and
`ss_mimff/-40C/2.97V`), [shard
8](modulator/records/20261227-084711-2ba2be4-swing_tone.md)
(`klt-sim-b5f313ff8077`: the other eight `ss_mimff` points), [shard
10](modulator/records/20261227-090139-dd5df11-swing_tone.md)
(`klt-sim-09f2e853418f`: `ss_mimss/125C/3.63V` and seven `fs` points) and
[shard 11](modulator/records/20261227-090140-dd5df11-swing_tone.md)
(`klt-sim-3d58229a5538`: two `fs` and six `fs_mimff` points). Shard 9
(`klt-sim-0ca6096ffe51`, eight `ss_mimss` points) was reclaimed by Spot
2,457 s in, seconds before its end, and has no capture; the reduced request
below re-ran its points. The other 55 points ran from
`swing_tone_rest.request.json`, the request's corners narrowed to them, as
55 explicit units in seven jobs of eight, by one blocking client
(`--wait-for-capacity 4800`, `m6i.4xlarge`, 2,476 to 2,497 s per shard): one
[record](modulator/records/20261227-113456-098bb69-swing_tone.md) grades the
merged report of the seven jobs (`klt-sim-bc4bc2da669f` at 09:45 UTC,
`klt-sim-70a832232703` at 09:50 UTC, `klt-sim-9d4a0dae55fc` at 09:56 UTC,
`klt-sim-1e30ec6d8b69` at 10:27 UTC, `klt-sim-40bc6f73caa8` at 10:34 UTC,
`klt-sim-c2ac253e96fd` at 10:40 UTC and `klt-sim-fdbf4d4f4454` at 10:52
UTC). The 135 points are: `typical` 9, `typical_mimff` 9, `typical_mimss` 9,
`ff` 9, `ff_mimff` 9, `ff_mimss` 9, `ss` 9, `ss_mimff` 9, `ss_mimss` 9, `fs`
9, `fs_mimff` 9, `fs_mimss` 9, `sf` 9, `sf_mimff` 9 and `sf_mimss` 9: every point of the grid is
measured.

| Batch job | Distinct points | Symmetric `x1` node swing (Vpp) | Differential `x1` swing (Vpp) | OTA range per node (Vpp) | Mean supply current (µA) |
|---|---:|---:|---:|---:|---:|
| `klt-sim-bdd34e6ba379`, `klt-sim-983925c6da07`, `klt-sim-d1de3c4c1a26`, `klt-sim-f3b326ac1267`, `klt-sim-7a84548e42d7`, `klt-sim-6941e9ae4525`, `klt-sim-e06bd765bdac`, `klt-sim-b5f313ff8077`, `klt-sim-09f2e853418f`, `klt-sim-3d58229a5538`, `klt-sim-bc4bc2da669f`, `klt-sim-70a832232703`, `klt-sim-9d4a0dae55fc`, `klt-sim-1e30ec6d8b69`, `klt-sim-fdbf4d4f4454`, `klt-sim-40bc6f73caa8`, `klt-sim-c2ac253e96fd` | 135 | 1.168–1.389 | 2.322–2.623 | 0.716–1.758 | 638.5–661.3 |

Every one of the 135 points misses the row 2.9 limit. Each `x1` node uses
72.2 to 170.1 % of its per-corner range (`x1p` 0.7218 at
`ss_mimff/27C/3.63V` to 1.701 at `fs_mimss/125C/2.97V`; `x1n` 0.727 to 1.7
at the same two points, within 0.016 of `x1p` everywhere), and the
differential `x1` swing is 67.1 to 87.2 % of VDD, under 70 % only at
eighteen 3.63 V points (`ff_mimff`, `fs`, `fs_mimff`, `sf`, `sf_mimff`,
`sf_mimss`, `ss`, `ss_mimff`, `ss_mimss`, `typical`, `typical_mimff` and
`typical_mimss` at 125C, `fs_mimff`, `sf_mimff`, `ss`, `ss_mimff` and
`typical_mimff` at 27C, `ss_mimff` at -40C; 0.8722 at
`ff_mimss/-40C/2.97V`). The `x2` node fractions are 0.273 to 0.772 and miss
at fourteen hot 2.97 V points: both nodes at `ff`, `ff_mimff`, `ff_mimss`,
`fs`, `fs_mimff`, `fs_mimss`, `sf`, `sf_mimff`, `ss_mimff`, `typical`,
`typical_mimff` and `typical_mimss` at 125C (0.707 to 0.772) and `x2n` alone
at `ss/125C/2.97V` and `x2p` alone at `sf_mimss/125C/2.97V`. The
differential `x2` swing is 0.654 to 0.780 Vpp, 19.3 to 25.4 % of VDD. The
worst corner per metric over the 135 is `fs_mimss/125C/2.97V` for both `x1`
node fractions (the smallest per-node range, 0.716 Vpp, is at
`ss/125C/2.97V`), `ff/125C/2.97V` for both `x2` node fractions,
`ff_mimss/-40C/2.97V` for `x1_vdd_frac` and `ff_mimss/125C/2.97V` for
`x2_vdd_frac`.

Row 2.9 measures each node's swing as twice its largest excursion from VCM
(1.65 V). The 16,384-clock capture reaches 1.389 Vpp on `x1p` at
`ff_mimss/125C/3.63V`, above the 1.32 Vpp maximum across the three `sd_mod`
first-half-wave reference anchors in `equiv_tone_half`. All three anchors
use typical MIM. Shards 3 and 4 reproduce the extrema at all 16 archived
points through the endpoint.

The transient probe shows why the settled states underestimate the swing. At
the charge transfer the dumped charge moves the OTA input by about 0.35 V (the 2 pF of sampling capacitors against the input
node's parasitic), and the output follows it through the 16 pF integrating
capacitor before the loop recovers, about 40 ns later. The excursion is
opposite to the step and about 7 times its size: 0.85 V differential at u = 0
for a 0.125 V step. The swing record grades every sample, so these
excursions, not the settled states, set its fractions.

**Local probe, not a record: the first OTA's bias against the excursion**
(dispatch host, ngspice 47, `num_threads` 1, 2026-12-27; `tt/27C/3.30V` on
`mimcap_typical`, the `swing_decision` deck over 512 post-reset clocks at the
5 ns largest step, startup included, 89 to 108 s per run; `Iba1`, the first
OTA's bias, which its CMFB shares, altered to 10, 20 and 40 µA; the OTA's
input nodes `s1p` and `s1n` added to the saved vectors in the 20 and 40 µA
runs, whose other figures reproduce the runs without them to every digit;
no late-window disagreement in any run).

| `Iba1` | `x1` (V) | `x1` of VDD | `x1p` (V) | `x1n` (V) | `s1p` (V) | `s1n` (V) | `idd_avg` (mA) |
|---|---|---:|---|---|---|---|---:|
| 10 µA | -1.1871 to 0.9049 | 71.9 % | 1.0826 to 2.1275 | 1.2159 to 2.2697 | | | 0.490 |
| 20 µA (committed) | -1.1420 to 0.8629 | 69.2 % | 1.1009 to 2.1036 | 1.2373 to 2.2429 | 1.2846 to 2.2525 | 1.0444 to 2.0259 | 0.650 |
| 40 µA | -1.0647 to 0.7916 | 64.5 % | 1.1328 to 2.0636 | 1.2698 to 2.1976 | 1.3213 to 2.2153 | 1.0837 to 1.9914 | 0.970 |

Doubling the first OTA's bias shrinks the `x1` excursion by 6.8 % and halving
it grows the excursion by 3.9 %, for a supply current 49 % higher and 25 %
lower. (The window is the tone's first half-wave; over 16,384 clocks the
committed bias reads 76.8 % at this point.) The OTA's input nodes move 0.60
to 0.61 V from VCM at 20 µA and 0.57 V
at 40 µA: their excursion shrinks with the output's, and the current barely
holds the virtual ground through the charge transfer. The excursion scales
with the step that precedes it (above, and the DC endpoints below) and
scarcely with the OTA's bias. More first-OTA bias is therefore not the
design change row 2.9 needs. A change at the charge transfer moves the loop's
ratios and the `kT/C` budget, so it is a design decision (DR-0001), not a
bench.

**The DC endpoints (`swing_dc_pos`, `swing_dc_neg`).** Row 2.9's B check also
sweeps 129 DC levels from -0.8 to +0.8 `V_REF` (-1.6 to +1.6 V). In the
behavioral loop (`sim/behavioral/modulator_check.py`, nominal ratios, 2^14
clocks from the zero state) the swing rises toward both ends of that sweep:
`x1` is 0.2500 Vpp at zero input, 0.4000 Vpp at ±0.4 V, 0.6250 Vpp at ±1.0 V,
0.8188 Vpp at -1.575 V and 0.8500 Vpp at +1.6 V; `x2` grows from 0.0625 to
0.1359 Vpp; the 1 kHz tone from a rising zero crossing gives 0.8404 and
0.1335 Vpp. The transistor-level DC decks therefore start at the two
endpoints. Each is `swing_decision.spice` with only the two input sources
changed, to VCM ± 0.8 V from `t = 0` (+1.6 V: `vinp` 2.45 V and `vinn`
0.85 V; -1.6 V: exchanged), so the input is at its level when the reset is
released. The probe sources, the measurements, the 135-point grid and the
limits are the peak decks'; `swing_dc_<end>_anchors.request.json` selects the
three anchors, and `record_subblocks.py swing_dc_pos` or `swing_dc_neg`
records either.

**The DC sweep's centre and half-levels (`swing_dc_zero`, `swing_dc_p08`,
`swing_dc_n08`).** In the same behavioral loop `x1` rises from 0.2500 Vpp at
zero input to 0.6000 Vpp at ±0.8 V and to 0.8500 Vpp at +1.6 V (0.8000 Vpp
at -1.6 V), and `x2` from 0.0625 to 0.0859 to 0.1359 Vpp. The transistor-level
sweep is therefore graded at those three levels as well as at its two
endpoints, so that the 129-level sweep is sampled at zero, at its first
quarter and at both ends. Each deck is `swing_decision.spice` with only the
two input sources changed, to VCM, VCM ± 0.4 V and VCM ∓ 0.4 V from `t = 0`
(zero: `vinp` and `vinn` 1.65 V; +0.8 V: 2.05 V and 1.25 V; -0.8 V:
exchanged), so the input is at its level when the reset is released. The
probe sources, the measurements, the 135-point grid and the limits are the
endpoints'. Each `swing_dc_<level>_anchors.request.json` selects the three
typical-MIM anchors. Pass that file via `--request` when recording an anchor
run. The three anchor requests were submitted at 03:23 UTC on
2026-12-28 by one `--batch-set` client (`--wait-for-capacity 3300`,
`--capacity-retries 2`); every launch was refused (`shared_vcpu_budget`, then
`batch_concurrency_cap`) for 99 minutes. The set's retry pass re-submitted
each member without withdrawing its first job, because the fleet's
provisioner has no cancel-queued
([klayout-tools #10053](https://github.com/2AMLogic/klayout-tools/issues/10053)),
so the three superseded jobs (`klt-sim-61071c612b85`,
`klt-sim-dede670a974a`, `klt-sim-0914d7a2cda3`) were cancelled by hand at
04:21 UTC. `swing_dc_n08` (`klt-sim-c13f7db538b7`) launched at 05:02 UTC and
ran 2,543 to 2,636 s per unit and was collected by `--attach` when it
ended at 05:44 UTC; `swing_dc_zero` (`klt-sim-8c141e172601`) and
`swing_dc_p08` (`klt-sim-92fbe9cc60e2`) never launched and were cancelled at
the end of that step. A later step ran both at the anchors (below).

**Zero input and the +0.8 V level at the three anchors**
([zero-input record](modulator/records/20261228-203539-c76210b-swing_dc_zero.md), job `klt-sim-46ae0ff64da7`,
launched 19:40 UTC on 2026-12-28; [+0.8 V record](modulator/records/20261228-203540-c76210b-swing_dc_p08.md), job
`klt-sim-202181256076`, launched 19:44 UTC). All six units reached 4.01 ms and
had zero late-window threshold disagreements over 16,384 clocks. Each
record covers 3/135 points:

| Anchor | Level | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | `idd_avg` (mA) | Missed |
|---|---|---|---:|---|---|---:|---|
| `tt/27C/3.30V` | 0 V | -0.8513 to 0.8513 | 51.6 % | 0.578 / 0.578 | 0.324 / 0.324 | -0.650 | none |
| `ss/125C/2.97V` | 0 V | -0.7892 to 0.7897 | 53.2 % | 1.147 / 1.147 | 0.650 / 0.650 | -0.643 | `x1p_range_frac`, `x1n_range_frac` |
| `ff/-40C/3.63V` | 0 V | -0.8865 to 0.8865 | 48.8 % | 0.560 / 0.560 | 0.319 / 0.319 | -0.661 | none |
| `tt/27C/3.30V` | +0.8 V | -1.083 to 0.7065 | 65.6 % | 0.671 / 0.725 | 0.331 / 0.320 | -0.650 | `x1n_range_frac` |
| `ss/125C/2.97V` | +0.8 V | -1.052 to 0.6612 | 70.8 % | 1.464 / 1.474 | 0.667 / 0.646 | -0.643 | `x1p_range_frac`, `x1n_range_frac`, `x1_vdd_frac` |
| `ff/-40C/3.63V` | +0.8 V | -1.125 to 0.7377 | 62.0 % | 0.635 / 0.699 | 0.325 / 0.317 | -0.661 | none |

At the slow anchor the `x1` nodes exceed the OTA's range fraction limit even at
zero input, where the differential swing is inside 70 % of VDD: the range there
is what zero input already overruns. At the nominal and slow anchors the +0.8 V
extrema mirror the -0.8 V ones; at the fast anchor +0.8 V swings less
(62.0 % against 64.3 % of VDD).

**The -0.8 V level at the three anchors**
([record](modulator/records/20261228-072738-cbe390d-swing_dc_n08.md), job
`klt-sim-c13f7db538b7`, launched 05:02 UTC on 2026-12-28). All three units reached 4.01 ms and
had zero late-window threshold disagreements over 16,384 clocks. The record covers 3/135 points; the slow and nominal anchors
miss row 2.9 and the fast anchor passes every limit:

| Anchor | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | `idd_avg` (mA) | -1.6 V endpoint, `x1_vdd_frac` | Missed |
|---|---|---:|---|---|---:|---:|---|
| `tt/27C/3.30V` | -0.7065 to 1.083 | 65.6 % | 0.7248 / 0.6706 | 0.320 / 0.331 | -0.650 | 83.5 % | `x1p_range_frac` |
| `ss/125C/2.97V` | -0.6624 to 1.052 | 70.8 % | 1.474 / 1.464 | 0.646 / 0.668 | -0.643 | 86.4 % | `x1p_range_frac`, `x1n_range_frac`, `x1_vdd_frac` |
| `ff/-40C/3.63V` | -0.738 to 1.167 | 64.3 % | 0.699 / 0.676 | 0.318 / 0.325 | -0.661 | 79.6 % | none |

The half-level's swing sits between zero input's and the endpoint's, as the
behavioral loop's does (0.6000 Vpp against 0.2500 and 0.8000 Vpp): at the
slow anchor `x1` is 53.2 % of VDD at zero input over 1,024 clocks (the probe
above), 70.8 % here and 86.4 % at -1.6 V, and at the nominal and fast anchors
65.6 and 64.3 % here against 83.5 and 79.6 % at the endpoint. The envelope
turns toward the side opposite the input as at the endpoint (`x1_max` 1.05 to
1.17 V against `x1_min` -0.66 to -0.74 V). The fast anchor was the first point
of any swing drive inside every row 2.9 limit, by 0.0013 of its range on
`x1p`; at the nominal anchor `x1p` misses by 0.025 and at the slow anchor
both `x1` nodes sit at 1.46 to 1.47 of theirs. The supply current is the
rising zero crossing's at every anchor.

**Local probe, not a record: four DC levels at the slow anchor** (dispatch
host, ngspice 47, `num_threads` 1, 2026-12-27; `ss/125C/2.97V` on
`mimcap_typical`, 1,024 post-reset clocks at the 5 ns largest step, 151 to
191 s per level; the two endpoint decks as committed, and the same deck with
its input sources both at 1.65 V and at 2.05 V and 1.25 V; each with the
corner deck's `.lib`, `.temp` and `alter vdd` cards):

| Input from reset | `x1` (V) | `x1` of VDD | `x1p` (V) | `x1p` of its 0.7158 Vpp range | `x2` (V) | Late-window disagreements |
|---|---|---:|---|---:|---|---:|
| -1.6 V DC | -0.5342 to 1.2826 | 86.4 % | 1.3933 to 2.2804 | 1.76 | -0.2777 to 0.3374 | 0 |
| 0 V | -0.7892 to 0.7897 | 53.2 % | 1.2653 to 2.0606 | 1.15 | -0.2871 to 0.2872 | 0 |
| +0.8 V DC | -1.0516 to 0.6609 | 70.8 % | 1.1260 to 1.9971 | 1.46 | -0.3105 to 0.2745 | 0 |
| +1.6 V DC | -1.3065 to 0.5353 | 88.0 % | 0.9854 to 1.9524 | 1.86 | -0.3378 to 0.2777 | 0 |

The swing rises toward the endpoints as in the behavioral loop, and the
endpoints drive `x1` as hard as the peak starts do over 16,384 clocks. Every
level misses row 2.9 on the `x1` nodes, zero input included. Away from zero
the envelope is asymmetric, toward the side opposite the input: at +1.6 V
the first integrator takes its largest step, `b1·u - a1·y` = (1.6 + 2.0)/16
= 0.225 V against 0.125 V at zero input, on every clock whose decision is
against the input, and the charge-transfer excursion that follows a step is
opposite to it (above). In 1,024 clocks the +1.6 V endpoint reaches the
-1.3055 V that the near-positive-peak start needs 16,384 clocks for at this
anchor. No probe disagrees with its own `x2`.

**The -1.6 V endpoint at the three anchors**
([record](modulator/records/20261227-233543-1821f16-swing_dc_neg.md), job
`klt-sim-77db19391319`, launched 22:22 UTC on 2026-12-27 after four capacity
refusals, 2,499 to 2,570 s per unit). All three units reached 4.01 ms and
none disagreed with its own `x2` by more than 5 mV in 16,384 clocks. The
record covers 3/135 points and fails row 2.9:

| Anchor | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | `x2` (V) | `idd_avg` (mA) | Near-negative-peak start, `x1_max` (V) |
|---|---|---:|---|---|---|---:|---:|
| `tt/27C/3.30V` | -0.5468 to 1.3773 | 83.5 % | 0.890 / 0.882 | 0.315 / 0.351 | -0.2925 to 0.3685 | -0.650 | 1.3761 |
| `ss/125C/2.97V` | -0.5346 to 1.2826 | 86.4 % | 1.761 / 1.823 | 0.631 / 0.708 | -0.2780 to 0.3396 | -0.643 | 1.2815 |
| `ff/-40C/3.63V` | -0.5573 to 1.4442 | 79.6 % | 0.858 / 0.840 | 0.318 / 0.346 | -0.3088 to 0.3844 | -0.660 | 1.4430 |

At every anchor the endpoint's excursion toward the side opposite the input
(`x1_max`) is the near-negative-peak start's within 1.2 mV, its `x1` node
fractions within 0.002 and its supply current within 0.5 µA: the excursion
that the peak start measures is the DC endpoint's, taken while the input
sits at its peak. The endpoint's other side is the smaller one (`x1_min` -0.53 to
-0.56 V), and at the slow anchor `x2n` misses the node limit. There the
16,384-clock `x1_max` equals the 1,024-clock probe's (1.2826 V), so the
endpoint reaches its envelope within the first 1,024 clocks.

**The peak start phases at 2.97 V.** `swing_peak_pos_2v97.request.json` and
`swing_peak_neg_2v97.request.json` take the two peak decks to the 45 points
at 2.97 V, where every worst corner of the rising-zero-crossing record
lies (above). Two blocking clients (`--wait-for-capacity 3300`, two shards
in flight each) went in at 22:03 UTC on 2026-12-27. The fleet's shared
budget was oversubscribed (304 vCPU running and 128 to 288 vCPU reserved in
flight against it, with launch reservations up to 5 h 43 min old) and its
`simlong` slice (64 vCPU) was full, so every launch waited on
`profile_vcpu_slice`; the negative peak's first shard and the -1.6 V
endpoint's job launched at 22:22 UTC, the positive peak's first two shards
at 23:01 and 23:22 UTC. The units are listed hot first, but the client
launches whichever shard the fleet admits first: the negative peak's first
shard was the eight hot points `ss`, `ss_mimff`, `ss_mimss`, `fs`,
`fs_mimff`, `fs_mimss`, `sf` and `sf_mimff` at 125 C, and the positive
peak's first two were its -40 C points. This step's clients resolved the
PDK from `~/share/pdk-beside` (an install with no version stamp) rather
than the pinned `~/.ciel` one, so their records' client PDK comparison reads
`not_comparable` while naming the workers' stamp, `open_pdks f6eeac7`, the
stamp of every earlier record; export
`PDK_ROOT=~/.ciel/gf180mcu/versions/f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`
before submitting.

**The negative peak, first shard**
([record](modulator/records/20261227-233543-1821f16-swing_peak_neg.md), job
`klt-sim-c8504f0dd666`, launched 22:22 UTC). All eight units reached 4.01 ms
and none disagreed with its own `x2` by more than 5 mV in 16,384 clocks.
The record grades 8/135 points, marks the request's other 37 points
incomplete (`lost_shard`: the client was interrupted after collecting this
shard; "Resuming a split run", below) and 127 missing, and fails row 2.9:

| Point (125 C, 2.97 V) | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` |
|---|---|---:|---|---|---:|
| `ss/125C/2.97V` | -1.1665 to 1.2826 | 86.4 % | 1.761 / 1.823 | 0.697 / 0.701 | 79.2 % |
| `ss_mimff/125C/2.97V` | -1.1565 to 1.2674 | 85.3 % | 1.741 / 1.800 | 0.709 / 0.710 | 78.2 % |
| `ss_mimss/125C/2.97V` | -1.1878 to 1.3192 | 88.8 % | 1.810 / 1.876 | 0.698 / 0.700 | 80.1 % |
| `fs/125C/2.97V` | -1.2020 to 1.3199 | 88.9 % | 1.779 / 1.842 | 0.762 / 0.760 | 81.7 % |
| `fs_mimff/125C/2.97V` | -1.1871 to 1.3050 | 87.9 % | 1.760 / 1.820 | 0.758 / 0.758 | 80.6 % |
| `fs_mimss/125C/2.97V` | -1.2171 to 1.3557 | 91.3 % | 1.827 / 1.891 | 0.754 / 0.759 | 82.5 % |
| `sf/125C/2.97V` | -1.2127 to 1.3253 | 89.2 % | 1.657 / 1.681 | 0.707 / 0.700 | 82.0 % |
| `sf_mimff/125C/2.97V` | -1.2016 to 1.3100 | 88.2 % | 1.641 / 1.660 | 0.713 / 0.713 | 81.0 % |

The negative peak start costs 7.2 to 8.8 points of VDD at every point
against the rising zero crossing, 82.5 % to 91.3 % at `fs_mimss`, whose
`x1` nodes go from 1.70 to 1.83 and 1.89 of their range. The envelope turns
toward the side opposite the input: `x1_max` grows by 0.106 to 0.131 V
while `x1_min` moves by at most 0.011 V. The supply current is the rising
zero crossing's at every point (0.6433 to 0.6484 mA).

**The positive peak, first two shards**
([record](modulator/records/20261228-000722-5bde968-swing_peak_pos.md), jobs
`klt-sim-fdb036d7a26f`, launched 23:01 UTC, and `klt-sim-b43402e65a67`,
launched 23:22 UTC, 2,546 to 2,631 s per unit; the client was interrupted
after collecting them, as above). All 15 units reached 4.01 ms and none
disagreed with its own `x2` by more than 5 mV in 16,384 clocks. The record
grades 15/135 points, marks the request's other 30 points incomplete
(`lost_shard`) and 90 missing, and fails row 2.9. The fleet admitted this
request's cold shards first, so these are its -40 C points at 2.97 V and
`ss/27C/2.97V`:

| Point (2.97 V) | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` |
|---|---|---:|---|---|---:|
| `ff/-40C/2.97V` | -1.3992 to +1.2760 | 94.2 % | 1.153 / 1.165 | 0.453 / 0.454 | 86.7 % |
| `ff_mimff/-40C/2.97V` | -1.3839 to +1.2695 | 93.2 % | 1.139 / 1.153 | 0.455 / 0.456 | 85.7 % |
| `ff_mimss/-40C/2.97V` | -1.4121 to +1.2902 | 95.1 % | 1.164 / 1.175 | 0.450 / 0.447 | 87.2 % |
| `fs/-40C/2.97V` | -1.4054 to +1.2557 | 94.6 % | 1.223 / 1.215 | 0.434 / 0.428 | 85.5 % |
| `fs_mimff/-40C/2.97V` | -1.3903 to +1.2398 | 93.6 % | 1.209 / 1.202 | 0.435 / 0.431 | 84.5 % |
| `fs_mimss/-40C/2.97V` | -1.4179 to +1.2722 | 95.5 % | 1.234 / 1.225 | 0.431 / 0.427 | 86.0 % |
| `sf/-40C/2.97V` | -1.3792 to +1.2641 | 92.9 % | 1.145 / 1.152 | 0.405 / 0.408 | 85.2 % |
| `sf_mimff/-40C/2.97V` | -1.3892 to +1.2440 | 93.6 % | 1.153 / 1.161 | 0.410 / 0.411 | 84.3 % |
| `sf_mimss/-40C/2.97V` | -1.3919 to +1.2704 | 93.7 % | 1.156 / 1.162 | 0.404 / 0.406 | 86.2 % |
| `ss_mimff/-40C/2.97V` | -1.3304 to +1.2105 | 89.6 % | 1.171 / 1.158 | 0.384 / 0.382 | 82.0 % |
| `ss_mimss/-40C/2.97V` | -1.3838 to +1.2431 | 93.2 % | 1.218 / 1.204 | 0.381 / 0.378 | 84.0 % |
| `typical/-40C/2.97V` | -1.4034 to +1.2652 | 94.5 % | 1.192 / 1.195 | 0.422 / 0.420 | 85.5 % |
| `typical_mimff/-40C/2.97V` | -1.3632 to +1.2406 | 91.8 % | 1.158 / 1.160 | 0.421 / 0.423 | 84.4 % |
| `typical_mimss/-40C/2.97V` | -1.3917 to +1.2702 | 93.7 % | 1.183 / 1.184 | 0.413 / 0.414 | 86.0 % |
| `ss/27C/2.97V` | -1.3221 to +1.2014 | 89.0 % | 1.379 / 1.358 | 0.474 / 0.467 | 81.7 % |

The positive peak start costs 7.4 to 9.5 points of VDD against the rising
zero crossing at every point, 95.5 % of VDD at
`fs_mimss/-40C/2.97V` (`x1` -1.4179 to +1.2722 V,
its `x1` nodes 1.234 and 1.225 of their range). As
from the negative peak, the envelope turns toward the side opposite the
input: at `ff_mimss/-40C/2.97V`, the rising zero crossing's widest
differential swing, `x1_min` goes from -1.2950 to -1.4121 V
while `x1_max` moves from 1.2850 to +1.2902 V. The supply
current matches the rising zero crossing's (0.6385 to 0.6495 mA).

**Resuming a split run.** An interrupted client writes its merged report
with every uncollected point `lost_shard` and keeps its shard map, but that
map could not be resumed or attached here (`klt 0.10.14.dev1239`):
`--resume` in the same `-o` directory, with or without the client's
`--wait-for-capacity 3300`, and `--attach <batch-shards.json>
--collect-partial` on a copy of the map were each refused with "shard map
was written for a different request (fingerprint ...)", and `--attach <job
id>` with the whole 45-unit request is refused for a shard ("no result for
37 of 45 requested corner(s)"), a form the client of that morning
(`0.10.14.dev890`) still accepted
([klayout-tools #11581](https://github.com/2AMLogic/klayout-tools/issues/11581)).
A finished shard can still be collected one at a time: `--attach <job id>`
accepts a reduced copy of the request whose units are exactly that shard's
(`corners.units`, a fresh `-o`), and the recorder grades the report with
`--request` as for any reduced copy.

**Collecting the rest (2026-12-28, `klt 0.10.14.dev1513`).** The positive
peak's third shard (`klt-sim-928215768b41`, launched 23:45 UTC) and the
negative peak's second and third (`klt-sim-8b9c371f3678` on an `m7i.4xlarge`,
1,929 s per unit, and `klt-sim-fe66c87697d3`) had finished overnight, and the
positive peak's last (`klt-sim-f2e11cac4903`, launched 00:07 UTC) during
this step; each was collected that way, through the per-shard copies above.
The three jobs the last step left pending had never started (no
`status.json` after 9,568 s), and two of the negative peak's five listed ids
resolve to no job at all, so the three (`klt-sim-320c15a010c3`,
`klt-sim-e343b0cd13fb`, `klt-sim-3134fb093102`) were cancelled at 00:44 UTC
and their units, with the negative peak's last fourteen, submitted again
from `swing_peak_pos_2v97_hot` (units 0-15), `swing_peak_neg_2v97_hot`
(8-15) and `swing_peak_neg_2v97_27c` (31-44), each splitting as the
request's own shards do. With `PDK_ROOT` exported to the pinned install,
every record of this step reads the client PDK stamp as a `match`. The
positive peak's two hot shards launched at 00:53 UTC after nine minutes of
`batch_no_capacity` and the negative peak's at 00:56 UTC on a fleet holding
416 vCPU running, 224 vCPU in flight and 32 vCPU reserved against its 640.
Spot reclaimed the +1.6 V endpoint's job 562 s in and the negative peak's
first 27 C shard 486 s in, both at 00:48 UTC; their units re-ran on demand
from the two `_ondemand` copies (2,591 and 2,635 s per unit). Every other
job of this step ran 2,548 to 2,657 s per unit, and every one of its 70 units
reached 4.01 ms with no late-window disagreement.

The shard map of a `--submit-only` submit still cannot be attached
([klayout-tools #11581](https://github.com/2AMLogic/klayout-tools/issues/11581),
where this step's reproduction is recorded): `--attach
<batch-shards.json> --collect-partial` with the same request in the same
`-o` as the submission was refused on both of this step's split submits,
with a request fingerprint that differed between two attempts on one file.
`--attach <job id>` also collects a job through a copy whose units are
disjoint from its own when the two hold the same count (here a request's
units 8-15 for a job holding 16-23); the report keeps the job's own
`corner_id`s, so the recorder grades it faithfully, but the copy must come
from the job, not from the request's order
([klayout-tools #11633](https://github.com/2AMLogic/klayout-tools/issues/11633)).

**The positive peak at 2.97 V: all 45 points.** The two 27 C shards
([first](modulator/records/20261228-004244-41dcddc-swing_peak_pos.md),
`klt-sim-928215768b41`; [second](modulator/records/20261228-010120-41dcddc-swing_peak_pos.md),
`klt-sim-f2e11cac4903`) and the two hot shards
([first](modulator/records/20261228-014005-41dcddc-swing_peak_pos.md),
`klt-sim-0589a899806a`; [second](modulator/records/20261228-014006-41dcddc-swing_peak_pos.md),
`klt-sim-cfa07003e968`), with the fifteen cold points above, grade 45/135
points and fail row 2.9 at every one. Each record marks the other points
MISSING.

| Point (2.97 V) | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` |
|---|---|---:|---|---|---:|
| `ss/125C` | -1.307 to 1.174 | 88.0 % | 1.857 / 1.794 | 0.7036 / 0.7018 | 79.2 % |
| `ss_mimff/125C` | -1.267 to 1.157 | 85.3 % | 1.8 / 1.741 | 0.71 / 0.709 | 78.2 % |
| `ss_mimss/125C` | -1.319 to 1.188 | 88.8 % | 1.876 / 1.81 | 0.7 / 0.6976 | 80.1 % |
| `fs/125C` | -1.343 to 1.211 | 90.4 % | 1.872 / 1.812 | 0.763 / 0.761 | 81.7 % |
| `fs_mimff/125C` | -1.305 to 1.187 | 87.9 % | 1.82 / 1.76 | 0.758 / 0.7577 | 80.6 % |
| `fs_mimss/125C` | -1.332 to 1.214 | 89.7 % | 1.86 / 1.795 | 0.7519 / 0.7534 | 82.5 % |
| `sf/125C` | -1.349 to 1.209 | 90.8 % | 1.71 / 1.687 | 0.7086 / 0.7009 | 82.0 % |
| `sf_mimff/125C` | -1.31 to 1.202 | 88.2 % | 1.66 / 1.641 | 0.7124 / 0.7139 | 81.0 % |
| `sf_mimss/125C` | -1.338 to 1.222 | 90.1 % | 1.698 / 1.672 | 0.7046 / 0.6983 | 82.8 % |
| `ff/125C` | -1.35 to 1.236 | 90.9 % | 1.68 / 1.657 | 0.7601 / 0.7682 | 83.7 % |
| `ff_mimff/125C` | -1.358 to 1.225 | 91.5 % | 1.684 / 1.673 | 0.7742 / 0.7728 | 82.0 % |
| `ff_mimss/125C` | -1.363 to 1.249 | 91.8 % | 1.697 / 1.672 | 0.7628 / 0.7612 | 84.5 % |
| `typical/125C` | -1.345 to 1.202 | 90.6 % | 1.786 / 1.748 | 0.734 / 0.7252 | 81.7 % |
| `typical_mimff/125C` | -1.33 to 1.19 | 89.6 % | 1.765 / 1.731 | 0.7399 / 0.7366 | 80.9 % |
| `typical_mimss/125C` | -1.357 to 1.216 | 91.4 % | 1.804 / 1.763 | 0.7288 / 0.7235 | 82.6 % |
| `ss/-40C` | -1.371 to 1.224 | 92.3 % | 1.207 / 1.192 | 0.3819 / 0.3807 | 83.2 % |
| `ss_mimff/27C` | -1.307 to 1.196 | 88.0 % | 1.363 / 1.342 | 0.4754 / 0.4764 | 80.7 % |
| `ss_mimss/27C` | -1.335 to 1.217 | 89.9 % | 1.393 / 1.371 | 0.4703 / 0.467 | 82.6 % |
| `fs/27C` | -1.381 to 1.238 | 93.0 % | 1.421 / 1.401 | 0.5362 / 0.5365 | 83.8 % |
| `fs_mimff/27C` | -1.342 to 1.23 | 90.4 % | 1.38 / 1.363 | 0.5363 / 0.5401 | 83.1 % |
| `fs_mimss/27C` | -1.393 to 1.252 | 93.8 % | 1.435 / 1.413 | 0.5346 / 0.5291 | 84.9 % |
| `sf/27C` | -1.358 to 1.237 | 91.5 % | 1.312 / 1.315 | 0.4987 / 0.4994 | 84.1 % |
| `sf_mimff/27C` | -1.342 to 1.219 | 90.4 % | 1.296 / 1.3 | 0.4999 / 0.5014 | 83.0 % |
| `sf_mimss/27C` | -1.371 to 1.255 | 92.3 % | 1.325 / 1.326 | 0.4897 / 0.4981 | 84.5 % |
| `ff/27C` | -1.38 to 1.267 | 93.0 % | 1.314 / 1.321 | 0.5503 / 0.5518 | 85.6 % |
| `ff_mimff/27C` | -1.389 to 1.252 | 93.6 % | 1.319 / 1.333 | 0.5583 / 0.5563 | 84.5 % |
| `ff_mimss/27C` | -1.393 to 1.272 | 93.8 % | 1.327 / 1.331 | 0.5469 / 0.5423 | 85.7 % |
| `typical/27C` | -1.357 to 1.238 | 91.3 % | 1.349 / 1.344 | 0.5166 / 0.5156 | 84.1 % |
| `typical_mimff/27C` | -1.342 to 1.231 | 90.4 % | 1.334 / 1.33 | 0.5172 / 0.5243 | 83.0 % |
| `typical_mimss/27C` | -1.392 to 1.258 | 93.7 % | 1.385 / 1.378 | 0.5137 / 0.5132 | 84.9 % |

Over the 45 points the positive peak start costs 85.3 to 95.5 % of VDD
(`fs_mimss/-40C`), 7.2 to 9.5 points of VDD above the rising zero crossing
at every point: 85.3 to 91.8 % at 125 C, 88.0 to 93.8 % at 27 C and 89.6
to 95.5 % at -40 C. Every `x1` node is over its range, 1.139 (`ff_mimff/-40C`)
to 1.876 (`ss_mimss/125C`) on `x1p` and 1.152 (`sf/-40C`) to 1.812
(`fs/125C`) on `x1n`. All fifteen 125 C points also miss the `x2` node limit,
0.698 to 0.774, and no other point does. The differential `x2` swing is 22.0
to 25.4 % of VDD. The supply current is the rising zero crossing's at every
point (0.6385 to 0.6531 mA).

**The negative peak at 2.97 V: all 45 points.** The two cold shards
([first](modulator/records/20261228-004246-41dcddc-swing_peak_neg.md),
`klt-sim-8b9c371f3678`; [second](modulator/records/20261228-004247-41dcddc-swing_peak_neg.md),
`klt-sim-fe66c87697d3`), the two 27 C shards
([second](modulator/records/20261228-012831-41dcddc-swing_peak_neg.md),
`klt-sim-7ae456b574db`, Spot; [first](modulator/records/20261228-014729-41dcddc-swing_peak_neg.md),
`klt-sim-1ac983c45b84`, on demand) and the hot shard
([record](modulator/records/20261228-014727-41dcddc-swing_peak_neg.md),
`klt-sim-9750e1a79006`), with the first eight hot points above, grade 45/135
points and fail row 2.9 at every one.

| Point (2.97 V) | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` |
|---|---|---:|---|---|---:|
| `ss/-40C` | -1.224 to 1.371 | 92.3 % | 1.192 / 1.207 | 0.3807 / 0.3819 | 83.2 % |
| `ss_mimff/-40C` | -1.217 to 1.356 | 91.3 % | 1.179 / 1.194 | 0.3836 / 0.3832 | 82.0 % |
| `ss_mimss/-40C` | -1.24 to 1.384 | 93.2 % | 1.204 / 1.218 | 0.3796 / 0.3813 | 84.0 % |
| `fs/-40C` | -1.258 to 1.381 | 93.0 % | 1.193 / 1.201 | 0.4291 / 0.4344 | 85.5 % |
| `fs_mimff/-40C` | -1.24 to 1.39 | 93.6 % | 1.202 / 1.209 | 0.4312 / 0.4352 | 84.5 % |
| `fs_mimss/-40C` | -1.272 to 1.418 | 95.5 % | 1.225 / 1.234 | 0.4267 / 0.431 | 86.0 % |
| `sf/-40C` | -1.264 to 1.379 | 92.9 % | 1.152 / 1.145 | 0.4081 / 0.4098 | 85.2 % |
| `sf_mimff/-40C` | -1.244 to 1.364 | 91.8 % | 1.14 / 1.132 | 0.4106 / 0.4075 | 84.3 % |
| `sf_mimss/-40C` | -1.274 to 1.392 | 93.7 % | 1.162 / 1.156 | 0.4049 / 0.403 | 86.2 % |
| `ff/-40C` | -1.277 to 1.399 | 94.2 % | 1.165 / 1.153 | 0.4542 / 0.4569 | 86.7 % |
| `ff_mimff/-40C` | -1.27 to 1.409 | 94.9 % | 1.176 / 1.158 | 0.457 / 0.4598 | 85.7 % |
| `ff_mimss/-40C` | -1.29 to 1.437 | 96.8 % | 1.197 / 1.183 | 0.4498 / 0.4529 | 87.2 % |
| `typical/-40C` | -1.265 to 1.403 | 94.5 % | 1.195 / 1.192 | 0.4204 / 0.4218 | 85.5 % |
| `typical_mimff/-40C` | -1.241 to 1.388 | 93.4 % | 1.182 / 1.178 | 0.4233 / 0.4235 | 84.4 % |
| `typical_mimss/-40C` | -1.278 to 1.417 | 95.4 % | 1.206 / 1.204 | 0.4173 / 0.419 | 86.0 % |
| `sf_mimss/125C` | -1.222 to 1.338 | 90.1 % | 1.672 / 1.698 | 0.707 / 0.7046 | 82.8 % |
| `ff/125C` | -1.229 to 1.373 | 92.5 % | 1.69 / 1.705 | 0.7591 / 0.767 | 83.7 % |
| `ff_mimff/125C` | -1.225 to 1.335 | 89.9 % | 1.64 / 1.659 | 0.7736 / 0.7696 | 82.0 % |
| `ff_mimss/125C` | -1.252 to 1.386 | 93.3 % | 1.704 / 1.723 | 0.7601 / 0.761 | 84.5 % |
| `typical/125C` | -1.205 to 1.322 | 89.0 % | 1.717 / 1.758 | 0.7263 / 0.7274 | 81.7 % |
| `typical_mimff/125C` | -1.19 to 1.33 | 89.6 % | 1.731 / 1.765 | 0.7368 / 0.7399 | 80.9 % |
| `typical_mimss/125C` | -1.216 to 1.357 | 91.4 % | 1.763 / 1.804 | 0.7235 / 0.7288 | 82.6 % |
| `ss/27C` | -1.201 to 1.322 | 89.0 % | 1.358 / 1.379 | 0.4666 / 0.4735 | 81.7 % |
| `ss_mimff/27C` | -1.196 to 1.307 | 88.0 % | 1.342 / 1.363 | 0.4764 / 0.4754 | 80.7 % |
| `ss_mimss/27C` | -1.217 to 1.335 | 89.9 % | 1.371 / 1.393 | 0.467 / 0.4703 | 82.6 % |
| `fs/27C` | -1.237 to 1.357 | 91.4 % | 1.377 / 1.397 | 0.5317 / 0.5358 | 83.8 % |
| `fs_mimff/27C` | -1.23 to 1.342 | 90.4 % | 1.363 / 1.38 | 0.5401 / 0.5395 | 83.1 % |
| `fs_mimss/27C` | -1.255 to 1.37 | 92.2 % | 1.389 / 1.41 | 0.5338 / 0.5314 | 84.9 % |
| `sf/27C` | -1.237 to 1.358 | 91.5 % | 1.315 / 1.312 | 0.5001 / 0.4987 | 84.1 % |
| `sf_mimff/27C` | -1.23 to 1.342 | 90.4 % | 1.3 / 1.296 | 0.5097 / 0.4999 | 83.0 % |
| `sf_mimss/27C` | -1.259 to 1.371 | 92.3 % | 1.326 / 1.325 | 0.4982 / 0.4948 | 84.5 % |
| `ff/27C` | -1.267 to 1.38 | 93.0 % | 1.321 / 1.314 | 0.5518 / 0.5503 | 85.6 % |
| `ff_mimff/27C` | -1.252 to 1.389 | 93.6 % | 1.333 / 1.319 | 0.5562 / 0.5583 | 84.5 % |
| `ff_mimss/27C` | -1.28 to 1.417 | 95.4 % | 1.356 / 1.348 | 0.5468 / 0.5495 | 85.7 % |
| `typical/27C` | -1.238 to 1.357 | 91.3 % | 1.344 / 1.349 | 0.5156 / 0.5166 | 84.1 % |
| `typical_mimff/27C` | -1.231 to 1.342 | 90.4 % | 1.33 / 1.334 | 0.5242 / 0.5172 | 83.0 % |
| `typical_mimss/27C` | -1.258 to 1.392 | 93.7 % | 1.378 / 1.385 | 0.5132 / 0.5137 | 84.9 % |

Over the 45 points the negative peak start costs 85.3 to 96.8 % of VDD, the
widest swing of the three start phases at 2.97 V, at `ff_mimss/-40C` (`x1`
-1.290 to +1.437 V; the rising zero crossing reads 87.2 % and the positive
peak 95.1 % there), 7.2 to 9.7 points of VDD above the rising zero crossing
at every point: 85.3 to 93.4 % at 125 C, 88.0 to 95.4 % at 27 C and 91.3
to 96.8 % at -40 C. Every `x1` node is over its range, 1.140 (`sf_mimff/-40C`)
to 1.827 (`fs_mimss/125C`) on `x1p` and 1.132 to 1.891 at the same two
points on `x1n`. All fifteen 125 C points miss the `x2` node limit (0.698
to 0.774) and no other point does. The supply current is the rising zero
crossing's (0.6385 to 0.6531 mA).

**The two peaks against each other.** The positive-peak deck is the
negative-peak deck with its two input sources exchanged, and the loop is
symmetric under that exchange together with the DAC sign. The two 45-point
records are paired here by process, MIM section, temperature and supply,
from the unrounded extrema in the archived reports. `x1_vdd_frac`, rounded
once to one decimal, is the same at 27 points; the negative peak is the
wider at 9 and the positive at 9, by at most 1.7 points of VDD before
rounding (`ss_mimff/-40C`, 91.3 against 89.6 %). At 23 points the
differential `x1` extrema mirror, each `x1_min` the other's `-x1_max` within
2 mV (at `typical/27C`, -1.357 to +1.238 V against -1.238 to +1.357 V, both
91.4 %). That is a statement about `x1`, not about the node voltages: at
`sf_mimss/125C` the positive start's `x2n_max` is 1.927229 V and the
negative start's `x2p_max` 1.930700 V, 3.47 mV apart. Comparator offset and
hysteresis, acting on the side of zero the loop idles at while the input sits
at its peak, are a possible explanation of the differences; no controlled
comparison here isolates their contribution (`comparator_trip` at 0.05 ns
bounds the generator's strobe to ±0.25 mV offset and -1 to +1 mV
hysteresis). Both decks fail row 2.9 at every point, so the agreement is a
check of the decks, not a result.

**The +1.6 V endpoint at the three anchors**
([record](modulator/records/20261228-014728-41dcddc-swing_dc_pos.md), job
`klt-sim-6f419cd1ef77` on demand, launched 00:59 UTC after Spot reclaimed
its predecessor 562 s in; 2,591 s per unit). All three units reached 4.01 ms
and none disagreed with its own `x2` by more than 5 mV in 16,384 clocks. The
record covers 3/135 points and fails row 2.9:

| Anchor | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | `x2` (V) | `idd_avg` (mA) | -1.6 V endpoint, `x1` (V) | Positive peak start, `x1_min` (V) |
|---|---|---:|---|---|---|---:|---|---:|
| `tt/27C/3.30V` | -1.377 to 0.5468 | 83.5 % | 0.882 / 0.890 | 0.351 / 0.315 | -0.3685 to 0.2925 | -0.650 | -0.5468 to 1.3773 | -1.3761 (near-peak) |
| `ss/125C/2.97V` | -1.307 to 0.5353 | 88.0 % | 1.857 / 1.794 | 0.708 / 0.647 | -0.3392 to 0.2781 | -0.643 | -0.5346 to 1.2826 | -1.3065 (exact) |
| `ff/-40C/3.63V` | -1.419 to 0.5561 | 78.2 % | 0.829 / 0.840 | 0.346 / 0.312 | -0.3831 to 0.2973 | -0.660 | -0.5573 to 1.4442 | -1.4180 (near-peak) |

At the nominal anchor the +1.6 V endpoint is the -1.6 V endpoint's mirror to
the printed digit, with `p` and `n` exchanged on both integrators. At the
slow anchor it is the wider of the two (88.0 against 86.4 %) and at the fast
anchor the narrower (78.2 against 79.6 %); its slow-anchor `x1_min` of
-1.307 V is the 1,024-clock probe's -1.3065 V. Only the slow anchor has an
exact positive-peak comparison. There `x1_min` is -1.306508 V at the +1.6 V
endpoint and -1.306506 V at the exact positive peak. At the nominal and fast
anchors the endpoint's `x1_min` is within 1.5 mV of the near-positive-peak
start of 2026-12-27. The supply current is the rising zero crossing's at
every anchor. At the slow anchor `x2p` misses the node limit (0.708), as
`x2n` does at -1.6 V. Both DC endpoints and the -0.8 V level are recorded
at all three anchors. The other 126 DC levels and the endpoints at the
other 132 points are pending.

**The exact peaks at 3.30 V and 3.63 V.** `swing_peak_pos_3v30.request.json`,
`swing_peak_pos_3v63.request.json`, `swing_peak_neg_3v30.request.json` and
`swing_peak_neg_3v63.request.json` take the two exact peak decks to the 45
points at each of the other two supplies, in the 2.97 V requests' order (hot,
then cold, then 27 C). One `--batch-set` client (`--wait-for-capacity 3300`,
`--capacity-retries 2`, two shards in flight per request) submitted the four
at 03:19 UTC on 2026-12-28 into a fleet holding 35 of its 50 instances and
592 of its 640 vCPU. The first four shards launched between 03:21 and 03:27
UTC after one to three `shared_vcpu_budget` refusals each; the next four
waited 50 to 58 minutes for `shared_vcpu_budget` and
`batch_concurrency_cap` (28 instances running and 29 held by other launches
against the cap of 50; 416 vCPU running and 768 held by 24 other launches)
and launched between 04:09 and 04:17 UTC. Every unit ran 2,516 to 2,743 s
on an `m6i.4xlarge` Spot instance. Three more shards launched between 04:55
and 05:04 UTC and were still running when the client was interrupted at
05:05 UTC, once the first eight were collected; three members then wrote
their merged report and the fourth, mid-launch, did not, so its finished
shard was collected by `--attach <job id>` through
`swing_peak_neg_3v30_125c_b.request.json` (units 8-15). The three shards
that outlived the client (`klt-sim-16753113d087`, `klt-sim-a0d64193ff67` and
`klt-sim-4daeefde2614`: the negative peak's units 31-37 at 3.63 V, the
positive peak's units 24-30 at 3.63 V and the negative peak's units 24-30 at
3.30 V) finished at 05:39 to 05:48 UTC on `m6i.4xlarge` Spot instances, 2,639
to 2,645 s per job, and were collected at 09:00 UTC by `--attach <job id>`
through `swing_peak_neg_3v63_27c_a`, `swing_peak_pos_3v63_n40c_b` and
`swing_peak_neg_3v30_n40c_b`, with the klt client at `0.10.15.dev183`. The
nominal anchor `typical/27C/3.30V` sits in each 3.30 V request's last shard
(units 38-44). The two single-unit nominal requests submitted at 04:15 UTC
(`klt-sim-45fa48bc0063`, `klt-sim-cc5e4cda32a2`) never launched and have
reported `cancelled` since 05:15 UTC; this step cancelled nothing. The anchor
was still pending in `swing_peak_pos_3v30_27c_b` and `swing_peak_neg_3v30_27c_b`;
both ran on 2026-12-28 (`klt-sim-bf182c52d043`, launched 09:57 UTC, and
`klt-sim-c5e4512ab588`, 09:09 UTC) and are recorded, so the nominal anchor
holds both exact peaks.

**Collecting the last six shards (2026-12-28, `klt 0.10.15.dev437`).** The three
shards the previous step left on the fleet finished at 11:37 to 11:56 UTC and
were collected at 16:18 to 16:19 UTC by `--attach <job id>` through their
per-shard copies: the positive peak's units 16-23 at 3.30 V
(`klt-sim-6cc14c1e6191`, an `m6i.4xlarge`), its units 31-37 at 3.30 V
(`klt-sim-1317a2ca5b49`, an `m7i.4xlarge`) and the negative peak's units 8-15
at 3.63 V (`klt-sim-9dce6a80b537`, an `m7i.4xlarge`). The positive peak's
units 0-7 at 3.63 V launched at 15:57 UTC (`klt-sim-26177e5d402b`, an
`m6i.4xlarge`) and Spot reclaimed it 1,934 s in, at 16:29 UTC; the same
request was submitted again and launched at 16:32 UTC
(`klt-sim-34e0834cda67`). The two last shards, units 38-44 of each peak at
3.63 V, were uploaded at 16:07 and 16:17 UTC (`klt-sim-c207d79f769e`,
`klt-sim-4067fdb8e28f`) into a full `simlong` slice (64 vCPU running), did
not launch in two 600 s waits and were cancelled at 16:21 UTC; submitted
again, the negative peak's launched at 16:29 UTC (`klt-sim-0ab2623064d1`, an
`m6i.4xlarge`) and the positive peak's at 16:36 UTC (`klt-sim-27923703ae58`).
Those three finished at 17:14 to 17:21 UTC and were collected at 17:15 to
17:22 UTC the same way. With `PDK_ROOT` exported to the pinned install, every
record of this step reads the client PDK stamp as a `match`. Every unit of
this step was checked against the worker's own deck in the artifacts (`.lib`
MOS and MIM sections, `.temp`, `vdd` and the sine phase): 45 of 45. The two
peaks are now recorded at all 45 points at each of 3.30 V and 3.63 V, so with
the 45 at 2.97 V at all 270 points of the grid.

**The positive peak at 3.30 V and 3.63 V: 90 points.** At 3.30 V ([first
record](modulator/records/20261228-050517-c8f5bfe-swing_peak_pos.md), jobs
`klt-sim-1533e214fa34`, `klt-sim-c10a73017d76` and `klt-sim-77c1a7ef9c4b`,
launched 03:23 to 04:14 UTC, 2,550 to 2,743 s per unit; [units
16-23](modulator/records/20261228-161936-7bfa6b8-swing_peak_pos.md), job
`klt-sim-6cc14c1e6191`, on an `m6i.4xlarge`, launched 10:52 UTC, 2,497 to 2,694
s per unit; [units
31-37](modulator/records/20261228-161944-7bfa6b8-swing_peak_pos.md), job
`klt-sim-1317a2ca5b49`, on an `m7i.4xlarge`, launched 11:20 UTC, 1,843 to 1,917
s per unit; [units
38-44](modulator/records/20261228-104533-0fac132-swing_peak_pos.md), job
`klt-sim-bf182c52d043`, launched 09:57 UTC, 2,542 to 2,622 s per unit) and at
3.63 V ([first
record](modulator/records/20261228-050525-c8f5bfe-swing_peak_pos.md), jobs
`klt-sim-a8055f27c51e` and `klt-sim-55c4b749fac5`, launched 03:24 and 04:11 UTC,
2,571 to 2,689 s per unit; [units
0-7](modulator/records/20261228-171726-7bfa6b8-swing_peak_pos.md), job
`klt-sim-34e0834cda67`, on an `m6i.4xlarge`, launched 16:32 UTC, 2,579 to 2,665
s per unit; [units
24-30](modulator/records/20261228-090010-9ae5698-swing_peak_pos.md), job
`klt-sim-a0d64193ff67`, launched 04:56 UTC, 2,539 to 2,632 s per unit; [units
31-37](modulator/records/20261228-111757-c71b20c-swing_peak_pos.md), job
`klt-sim-62009b0ec808`, launched 10:31 UTC, 2670 to 2737 s per unit; [units
38-44](modulator/records/20261228-172223-7bfa6b8-swing_peak_pos.md), job
`klt-sim-27923703ae58`, on an `m6i.4xlarge`, launched 16:36 UTC, 2,521 to 2,711
s per unit).
All 90 units reached 4.01 ms and none disagreed with its own `x2` by more than 5
mV in 16,384 clocks. The records grade 23, 8, 7, 7, 16, 8, 7, 7 and 7 of 135
points, mark 22 `lost_shard` in the first record at 3.30 V and 29 `lost_shard`
in the first record at 3.63 V, and fail row 2.9 at every point:

The positive peak start costs 73.3 to 87.7 % of VDD over the 90 points,
`ff_mimss/-40C/3.30V` the widest, 6.0 to 8.8 points of VDD above the rising zero
crossing at every point: 80.4 to 85.1 % at 3.30 V and 125 C, 83.2 to 87.7 % at
3.30 V and -40 C, 81.9 to 85.9 % at 3.30 V and 27 C, 73.3 to 77.7 % at 3.63 V
and 125 C, 75.7 to 80.2 % at 3.63 V and -40 C and 74.7 to 79.5 % at 3.63 V and
27 C. Both `x1` nodes exceed the 70 % limit at every point. Of the 180 node
measurements, 23 exceed the full OTA linear range. The fractions are 0.974 to
1.062 at 3.30 V and 125 C, 0.84 to 0.903 at 3.30 V and -40 C, 0.867 to 0.928 at
3.30 V and 27 C, 0.833 to 0.903 at 3.63 V and 125 C, 0.792 to 0.864 at 3.63 V
and -40 C and 0.774 to 0.832 at 3.63 V and 27 C. The `x2` nodes pass at every
point (0.271 to 0.465), and the differential `x2` swing is 19.4 to 23.5 % of VDD
(the 19.4 is `ss_mimff/125C/3.63V`, the 23.5 `ff_mimss/-40C/3.30V`). The supply
current is the rising zero crossing's at every point (0.643 to 0.661 mA). None
of the units disagreed with its own `x2` by more than 5 mV in 16,384 clocks. The
positive peak is recorded at all 45 points at each supply. The nominal anchor
`typical/27C/3.30V` costs 83.5 % of VDD, against 83.4 % for the archived
near-peak start and 76.8 % for the rising zero crossing; the fast anchor
`ff/-40C/3.63V` 78.2 %, against 78.1 % and 72.0 %.

| Point | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` | `idd_avg` (mA) |
|---|---|---:|---|---|---:|---:|
| `ss/125C/3.30V` | -1.327 to 1.204 | 80.4 % | 1.011 / 1.02 | 0.4075 / 0.401 | 73.5 % | -0.647 |
| `ss/125C/3.63V` | -1.371 to 1.23 | 75.5 % | 0.8658 / 0.8829 | 0.3482 / 0.3471 | 67.9 % | -0.6506 |
| `ss_mimff/125C/3.30V` | -1.336 to 1.198 | 81.0 % | 1.014 / 1.03 | 0.4088 / 0.4115 | 72.2 % | -0.647 |
| `ss_mimff/125C/3.63V` | -1.33 to 1.207 | 73.3 % | 0.8422 / 0.854 | 0.3492 / 0.349 | 67.1 % | -0.6506 |
| `ss_mimss/125C/3.30V` | -1.34 to 1.222 | 81.2 % | 1.021 / 1.029 | 0.4014 / 0.4016 | 74.4 % | -0.647 |
| `ss_mimss/125C/3.63V` | -1.384 to 1.24 | 76.2 % | 0.8743 / 0.8903 | 0.3461 / 0.3463 | 68.6 % | -0.6506 |
| `fs/125C/3.30V` | -1.383 to 1.24 | 83.8 % | 1.036 / 1.053 | 0.4388 / 0.4389 | 75.5 % | -0.6515 |
| `fs/125C/3.63V` | -1.372 to 1.248 | 75.6 % | 0.8373 / 0.849 | 0.3641 / 0.3639 | 69.4 % | -0.6554 |
| `fs_mimff/125C/3.30V` | -1.343 to 1.225 | 81.4 % | 1.008 / 1.021 | 0.4399 / 0.4429 | 74.6 % | -0.6515 |
| `fs_mimff/125C/3.63V` | -1.381 to 1.235 | 76.1 % | 0.8384 / 0.8596 | 0.3704 / 0.3665 | 68.5 % | -0.6554 |
| `fs_mimss/125C/3.30V` | -1.396 to 1.246 | 84.6 % | 1.047 / 1.062 | 0.4376 / 0.4326 | 76.3 % | -0.6515 |
| `fs_mimss/125C/3.63V` | -1.41 to 1.265 | 77.7 % | 0.8574 / 0.8756 | 0.3646 / 0.3647 | 70.1 % | -0.6554 |
| `sf/125C/3.30V` | -1.381 to 1.232 | 83.7 % | 0.9871 / 1.017 | 0.4251 / 0.423 | 75.3 % | -0.6522 |
| `sf/125C/3.63V` | -1.393 to 1.254 | 76.8 % | 0.8643 / 0.8952 | 0.3815 / 0.3821 | 69.2 % | -0.6562 |
| `sf_mimff/125C/3.30V` | -1.365 to 1.216 | 82.7 % | 0.9747 / 1.006 | 0.4288 / 0.4242 | 74.5 % | -0.6522 |
| `sf_mimff/125C/3.63V` | -1.378 to 1.236 | 75.9 % | 0.853 / 0.8878 | 0.3853 / 0.3867 | 68.9 % | -0.6562 |
| `sf_mimss/125C/3.30V` | -1.369 to 1.245 | 83.0 % | 0.9826 / 1.004 | 0.421 / 0.4168 | 76.1 % | -0.6522 |
| `sf_mimss/125C/3.63V` | -1.406 to 1.259 | 77.5 % | 0.8733 / 0.9027 | 0.3784 / 0.3771 | 69.9 % | -0.6562 |
| `ff/125C/3.30V` | -1.403 to 1.26 | 85.1 % | 0.9866 / 1.021 | 0.4592 / 0.4601 | 76.9 % | -0.6569 |
| `ff/125C/3.63V` | -1.388 to 1.264 | 76.5 % | 0.8352 / 0.8568 | 0.4004 / 0.4059 | 70.2 % | -0.6613 |
| `ff_mimff/125C/3.30V` | -1.388 to 1.25 | 84.1 % | 0.9743 / 1.012 | 0.465 / 0.4614 | 75.9 % | -0.6569 |
| `ff_mimff/125C/3.63V` | -1.374 to 1.259 | 75.7 % | 0.8371 / 0.8493 | 0.4105 / 0.4101 | 69.4 % | -0.6613 |
| `ff_mimss/125C/3.30V` | -1.391 to 1.271 | 84.3 % | 0.9835 / 1.006 | 0.4534 / 0.4519 | 77.5 % | -0.6569 |
| `ff_mimss/125C/3.63V` | -1.399 to 1.285 | 77.1 % | 0.8445 / 0.8629 | 0.4 / 0.4019 | 70.9 % | -0.6613 |
| `typical/125C/3.30V` | -1.381 to 1.234 | 83.7 % | 1.007 / 1.033 | 0.4294 / 0.425 | 75.4 % | -0.6518 |
| `typical/125C/3.63V` | -1.37 to 1.248 | 75.5 % | 0.8433 / 0.8611 | 0.372 / 0.3731 | 69.3 % | -0.6557 |
| `typical_mimff/125C/3.30V` | -1.341 to 1.218 | 81.3 % | 0.9805 / 1.001 | 0.4319 / 0.4301 | 74.4 % | -0.6518 |
| `typical_mimff/125C/3.63V` | -1.355 to 1.233 | 74.6 % | 0.833 / 0.8524 | 0.3779 / 0.3784 | 68.4 % | -0.6557 |
| `typical_mimss/125C/3.30V` | -1.393 to 1.251 | 84.4 % | 1.017 / 1.041 | 0.4256 / 0.4262 | 76.2 % | -0.6518 |
| `typical_mimss/125C/3.63V` | -1.383 to 1.263 | 76.2 % | 0.8517 / 0.8683 | 0.3701 / 0.3706 | 70.0 % | -0.6557 |
| `ss/-40C/3.30V` | -1.374 to 1.253 | 83.2 % | 0.8583 / 0.8535 | 0.2861 / 0.2878 | 76.4 % | -0.6433 |
| `ss/-40C/3.63V` | -1.414 to 1.267 | 77.9 % | 0.8178 / 0.816 | 0.2755 / 0.2723 | 70.3 % | -0.6481 |
| `ss_mimff/-40C/3.30V` | -1.383 to 1.242 | 83.8 % | 0.8636 / 0.86 | 0.2896 / 0.2889 | 75.2 % | -0.6433 |
| `ss_mimff/-40C/3.63V` | -1.374 to 1.252 | 75.7 % | 0.7963 / 0.7918 | 0.2769 / 0.2756 | 69.7 % | -0.6481 |
| `ss_mimss/-40C/3.30V` | -1.386 to 1.27 | 84.0 % | 0.8662 / 0.8616 | 0.2852 / 0.2874 | 77.1 % | -0.6433 |
| `ss_mimss/-40C/3.63V` | -1.402 to 1.299 | 77.2 % | 0.8121 / 0.8075 | 0.2705 / 0.2766 | 71.0 % | -0.6481 |
| `fs/-40C/3.30V` | -1.396 to 1.271 | 84.6 % | 0.8763 / 0.8721 | 0.3188 / 0.3173 | 77.8 % | -0.6485 |
| `fs/-40C/3.63V` | -1.408 to 1.287 | 77.6 % | 0.8278 / 0.8263 | 0.3056 / 0.3052 | 71.3 % | -0.6537 |
| `fs_mimff/-40C/3.30V` | -1.38 to 1.256 | 83.7 % | 0.8671 / 0.8628 | 0.3234 / 0.3194 | 77.4 % | -0.6485 |
| `fs_mimff/-40C/3.63V` | -1.419 to 1.295 | 78.2 % | 0.8321 / 0.8346 | 0.3113 / 0.3154 | 70.6 % | -0.6537 |
| `fs_mimss/-40C/3.30V` | -1.408 to 1.285 | 85.3 % | 0.8842 / 0.8798 | 0.3186 / 0.3161 | 78.3 % | -0.6485 |
| `fs_mimss/-40C/3.63V` | -1.446 to 1.32 | 79.6 % | 0.848 / 0.8502 | 0.3079 / 0.3118 | 72.1 % | -0.6537 |
| `sf/-40C/3.30V` | -1.394 to 1.272 | 84.5 % | 0.8499 / 0.8594 | 0.3134 / 0.3155 | 77.6 % | -0.6492 |
| `sf/-40C/3.63V` | -1.405 to 1.278 | 77.4 % | 0.8071 / 0.8159 | 0.3008 / 0.3027 | 71.2 % | -0.6545 |
| `sf_mimff/-40C/3.30V` | -1.379 to 1.264 | 83.6 % | 0.8401 / 0.8507 | 0.32 / 0.3199 | 76.4 % | -0.6492 |
| `sf_mimff/-40C/3.63V` | -1.39 to 1.265 | 76.6 % | 0.798 / 0.808 | 0.3055 / 0.3041 | 70.3 % | -0.6545 |
| `sf_mimss/-40C/3.30V` | -1.407 to 1.288 | 85.3 % | 0.8581 / 0.8668 | 0.3103 / 0.3161 | 78.5 % | -0.6492 |
| `sf_mimss/-40C/3.63V` | -1.417 to 1.292 | 78.1 % | 0.8147 / 0.8226 | 0.3029 / 0.3006 | 71.8 % | -0.6545 |
| `ff/-40C/3.30V` | -1.41 to 1.296 | 85.5 % | 0.8668 / 0.8787 | 0.3501 / 0.354 | 78.8 % | -0.6547 |
| `ff/-40C/3.63V` | -1.419 to 1.294 | 78.2 % | 0.8285 / 0.8399 | 0.3421 / 0.3391 | 72.2 % | -0.6604 |
| `ff_mimff/-40C/3.30V` | -1.421 to 1.282 | 86.1 % | 0.8696 / 0.8892 | 0.3569 / 0.3587 | 77.9 % | -0.6547 |
| `ff_mimff/-40C/3.63V` | -1.43 to 1.282 | 78.8 % | 0.8305 / 0.8504 | 0.347 / 0.3452 | 71.1 % | -0.6604 |
| `ff_mimss/-40C/3.30V` | -1.447 to 1.308 | 87.7 % | 0.8871 / 0.9031 | 0.3518 / 0.3516 | 79.5 % | -0.6547 |
| `ff_mimss/-40C/3.63V` | -1.456 to 1.307 | 80.2 % | 0.8472 / 0.864 | 0.341 / 0.3375 | 72.2 % | -0.6604 |
| `typical/-40C/3.30V` | -1.419 to 1.272 | 86.0 % | 0.8755 / 0.8823 | 0.319 / 0.3146 | 77.7 % | -0.6488 |
| `typical/-40C/3.63V` | -1.431 to 1.28 | 78.8 % | 0.8296 / 0.8378 | 0.3067 / 0.3026 | 71.2 % | -0.654 |
| `typical_mimff/-40C/3.30V` | -1.38 to 1.256 | 83.6 % | 0.8524 / 0.8566 | 0.3218 / 0.318 | 76.9 % | -0.6488 |
| `typical_mimff/-40C/3.63V` | -1.392 to 1.276 | 76.7 % | 0.8088 / 0.8131 | 0.3093 / 0.3085 | 70.4 % | -0.654 |
| `typical_mimss/-40C/3.30V` | -1.406 to 1.282 | 85.2 % | 0.8691 / 0.8722 | 0.3155 / 0.3143 | 78.5 % | -0.6488 |
| `typical_mimss/-40C/3.63V` | -1.417 to 1.303 | 78.1 % | 0.8242 / 0.8274 | 0.3037 / 0.3043 | 72.0 % | -0.654 |
| `ss/27C/3.30V` | -1.351 to 1.23 | 81.9 % | 0.8877 / 0.8876 | 0.3137 / 0.3181 | 75.2 % | -0.6448 |
| `ss/27C/3.63V` | -1.37 to 1.255 | 75.5 % | 0.7822 / 0.7824 | 0.2858 / 0.2852 | 69.2 % | -0.649 |
| `ss_mimff/27C/3.30V` | -1.361 to 1.215 | 82.5 % | 0.8933 / 0.8951 | 0.3209 / 0.3194 | 74.3 % | -0.6448 |
| `ss_mimff/27C/3.63V` | -1.355 to 1.239 | 74.7 % | 0.7736 / 0.7742 | 0.2848 / 0.2895 | 68.4 % | -0.649 |
| `ss_mimss/27C/3.30V` | -1.365 to 1.241 | 82.7 % | 0.8969 / 0.8965 | 0.3175 / 0.3132 | 76.0 % | -0.6448 |
| `ss_mimss/27C/3.63V` | -1.408 to 1.26 | 77.6 % | 0.8021 / 0.8058 | 0.2854 / 0.2818 | 70.0 % | -0.649 |
| `fs/27C/3.30V` | -1.404 to 1.259 | 85.1 % | 0.9152 / 0.9201 | 0.3507 / 0.3514 | 76.8 % | -0.6495 |
| `fs/27C/3.63V` | -1.392 to 1.277 | 76.7 % | 0.7931 / 0.7959 | 0.3147 / 0.3159 | 70.5 % | -0.654 |
| `fs_mimff/27C/3.30V` | -1.364 to 1.244 | 82.7 % | 0.8904 / 0.8921 | 0.3533 / 0.3532 | 75.8 % | -0.6495 |
| `fs_mimff/27C/3.63V` | -1.403 to 1.264 | 77.3 % | 0.7963 / 0.805 | 0.3188 / 0.3218 | 69.2 % | -0.654 |
| `fs_mimss/27C/3.30V` | -1.417 to 1.27 | 85.9 % | 0.924 / 0.928 | 0.3489 / 0.348 | 77.6 % | -0.6495 |
| `fs_mimss/27C/3.63V` | -1.405 to 1.282 | 77.4 % | 0.8 / 0.8028 | 0.3128 / 0.3105 | 71.1 % | -0.654 |
| `sf/27C/3.30V` | -1.376 to 1.254 | 83.4 % | 0.8676 / 0.8804 | 0.3426 / 0.3402 | 76.6 % | -0.6503 |
| `sf/27C/3.63V` | -1.413 to 1.266 | 77.9 % | 0.7936 / 0.8137 | 0.3187 / 0.3154 | 70.1 % | -0.6549 |
| `sf_mimff/27C/3.30V` | -1.386 to 1.246 | 84.0 % | 0.8703 / 0.8902 | 0.3474 / 0.3478 | 75.7 % | -0.6503 |
| `sf_mimff/27C/3.63V` | -1.374 to 1.253 | 75.7 % | 0.774 / 0.7888 | 0.3187 / 0.3181 | 69.5 % | -0.6549 |
| `sf_mimss/27C/3.30V` | -1.414 to 1.271 | 85.7 % | 0.89 / 0.9061 | 0.3436 / 0.3431 | 77.3 % | -0.6503 |
| `sf_mimss/27C/3.63V` | -1.401 to 1.286 | 77.2 % | 0.7904 / 0.8028 | 0.3138 / 0.3188 | 70.9 % | -0.6549 |
| `ff/27C/3.30V` | -1.395 to 1.27 | 84.6 % | 0.8763 / 0.8931 | 0.3792 / 0.3756 | 77.7 % | -0.6553 |
| `ff/27C/3.63V` | -1.431 to 1.292 | 78.9 % | 0.8031 / 0.8264 | 0.3507 / 0.35 | 71.5 % | -0.6603 |
| `ff_mimff/27C/3.30V` | -1.382 to 1.266 | 83.7 % | 0.8665 / 0.8852 | 0.3817 / 0.3847 | 77.0 % | -0.6553 |
| `ff_mimff/27C/3.63V` | -1.417 to 1.278 | 78.1 % | 0.794 / 0.8194 | 0.3568 / 0.3525 | 70.5 % | -0.6603 |
| `ff_mimss/27C/3.30V` | -1.408 to 1.282 | 85.3 % | 0.8852 / 0.9 | 0.3788 / 0.3739 | 78.1 % | -0.6553 |
| `ff_mimss/27C/3.63V` | -1.443 to 1.296 | 79.5 % | 0.8105 / 0.8323 | 0.3488 / 0.3499 | 72.1 % | -0.6603 |
| `typical/27C/3.30V` | -1.377 to 1.256 | 83.5 % | 0.8816 / 0.8899 | 0.3469 / 0.3452 | 76.7 % | -0.6499 |
| `typical/27C/3.63V` | -1.415 to 1.275 | 78.0 % | 0.7984 / 0.8125 | 0.3146 / 0.3146 | 70.4 % | -0.6544 |
| `typical_mimff/27C/3.30V` | -1.362 to 1.241 | 82.6 % | 0.8715 / 0.8809 | 0.3516 / 0.3476 | 75.9 % | -0.6499 |
| `typical_mimff/27C/3.63V` | -1.376 to 1.256 | 75.8 % | 0.7786 / 0.7877 | 0.3159 / 0.3176 | 69.5 % | -0.6544 |
| `typical_mimss/27C/3.30V` | -1.414 to 1.275 | 85.7 % | 0.9031 / 0.9154 | 0.3466 / 0.3465 | 77.3 % | -0.6499 |
| `typical_mimss/27C/3.63V` | -1.402 to 1.289 | 77.3 % | 0.7944 / 0.8017 | 0.311 / 0.3158 | 71.1 % | -0.6544 |

**The negative peak at 3.30 V and 3.63 V: 90 points.** At 3.63 V ([first
record](modulator/records/20261228-050517-c8f5bfe-swing_peak_neg.md), jobs
`klt-sim-2b96644cb203` and `klt-sim-9cb27d0efe2f`, launched 03:21 and 04:09 UTC,
2,564 to 2,661 s per unit; [units
8-15](modulator/records/20261228-161936-7bfa6b8-swing_peak_neg.md), job
`klt-sim-9dce6a80b537`, on an `m7i.4xlarge`, launched 11:22 UTC, 1,981 to 2,066
s per unit; [units
24-30](modulator/records/20261228-104535-0fac132-swing_peak_neg.md), job
`klt-sim-aa49ab9eb414`, launched 09:59 UTC, 2,567 to 2,672 s per unit; [units
31-37](modulator/records/20261228-090010-9ae5698-swing_peak_neg.md), job
`klt-sim-16753113d087`, launched 04:59 UTC, 2,543 to 2,629 s per unit; [units
38-44](modulator/records/20261228-171534-7bfa6b8-swing_peak_neg.md), job
`klt-sim-0ab2623064d1`, on an `m6i.4xlarge`, launched 16:29 UTC, 2,527 to 2,639
s per unit) and at 3.30 V ([units
0-7](modulator/records/20261228-102523-0fac132-swing_peak_neg.md), job
`klt-sim-926e4da6d35a`, launched 09:40 UTC, 2,546 to 2,660 s per unit; [units
8-15](modulator/records/20261228-072738-cbe390d-swing_peak_neg.md), job
`klt-sim-b5b7fb243390`, launched 04:17 UTC, 2,516 to 2,686 s per unit; [units
16-23](modulator/records/20261228-095402-f7d350b-swing_peak_neg.md), job
`klt-sim-761ed651eb22`, launched 09:06 UTC, 2,487 to 2,703 s per unit; [units
24-30](modulator/records/20261228-090019-9ae5698-swing_peak_neg.md), job
`klt-sim-4daeefde2614`, launched 05:04 UTC, 2,556 to 2,629 s per unit; [units
31-37](modulator/records/20261228-104537-0fac132-swing_peak_neg.md), job
`klt-sim-3fc5e3bd62b6`, launched 10:00 UTC, 2,513 to 2,587 s per unit; [units
38-44](modulator/records/20261228-095405-f7d350b-swing_peak_neg.md), job
`klt-sim-c5e4512ab588`, launched 09:09 UTC, 2,517 to 2,596 s per unit).
All 90 units reached 4.01 ms and none disagreed with its own `x2` by more than 5
mV in 16,384 clocks. The records grade 16, 8, 7, 7, 7, 8, 8, 8, 7, 7 and 7 of
135 points, mark 29 `lost_shard` in the first record at 3.63 V, and fail row 2.9
at every point:

The negative peak start costs 73.3 to 87.7 % of VDD over the 90 points,
`ff_mimss/-40C/3.30V` the widest, 5.7 to 8.8 points of VDD above the rising zero
crossing at every point: 80.4 to 85.1 % at 3.30 V and 125 C, 83.2 to 87.7 % at
3.30 V and -40 C, 80.9 to 85.7 % at 3.30 V and 27 C, 73.3 to 78.5 % at 3.63 V
and 125 C, 76.5 to 79.6 % at 3.63 V and -40 C and 75.7 to 78.9 % at 3.63 V and
27 C. Both `x1` nodes exceed the 70 % limit at every point. Of the 180 node
measurements, 21 exceed the full OTA linear range. The fractions are 0.972 to
1.04 at 3.30 V and 125 C, 0.84 to 0.903 at 3.30 V and -40 C, 0.857 to 0.911 at
3.30 V and 27 C, 0.833 to 0.883 at 3.63 V and 125 C, 0.798 to 0.858 at 3.63 V
and -40 C and 0.774 to 0.826 at 3.63 V and 27 C. The `x2` nodes pass at every
point (0.272 to 0.465), and the differential `x2` swing is 19.4 to 23.4 % of VDD
(the 19.4 is `ss_mimff/125C/3.63V`, the 23.4 `ff_mimss/-40C/3.30V`). The supply
current is the rising zero crossing's at every point (0.643 to 0.661 mA). None
of the units disagreed with its own `x2` by more than 5 mV in 16,384 clocks. The
negative peak is recorded at all 45 points at each supply. The nominal anchor
`typical/27C/3.30V` costs 83.5 % of VDD, against 83.4 % for the archived
near-peak start and 76.8 % for the rising zero crossing; the fast anchor
`ff/-40C/3.63V` 79.6 %, against 79.5 % and 72.0 %.

| Point | `x1` (V) | `x1_vdd_frac` | `x1p` / `x1n` of range | `x2p` / `x2n` of range | Rising zero crossing, `x1_vdd_frac` | `idd_avg` (mA) |
|---|---|---:|---|---|---:|---:|
| `ss/125C/3.30V` | -1.204 to 1.327 | 80.4 % | 1.02 / 1.011 | 0.4009 / 0.405 | 73.5 % | -0.647 |
| `ss/125C/3.63V` | -1.222 to 1.371 | 75.5 % | 0.8829 / 0.8658 | 0.344 / 0.3482 | 67.9 % | -0.6506 |
| `ss_mimff/125C/3.30V` | -1.198 to 1.336 | 81.0 % | 1.03 / 1.014 | 0.4115 / 0.4088 | 72.2 % | -0.647 |
| `ss_mimff/125C/3.63V` | -1.207 to 1.33 | 73.3 % | 0.854 / 0.8422 | 0.3489 / 0.3492 | 67.1 % | -0.6506 |
| `ss_mimss/125C/3.30V` | -1.216 to 1.34 | 81.2 % | 1.029 / 1.021 | 0.4016 / 0.3958 | 74.4 % | -0.647 |
| `ss_mimss/125C/3.63V` | -1.24 to 1.359 | 74.9 % | 0.8713 / 0.8616 | 0.3462 / 0.3444 | 68.6 % | -0.6506 |
| `fs/125C/3.30V` | -1.235 to 1.358 | 82.3 % | 1.031 / 1.021 | 0.4393 / 0.4368 | 75.5 % | -0.6515 |
| `fs/125C/3.63V` | -1.25 to 1.397 | 77.0 % | 0.8684 / 0.8488 | 0.3635 / 0.3677 | 69.4 % | -0.6554 |
| `fs_mimff/125C/3.30V` | -1.221 to 1.368 | 82.9 % | 1.043 / 1.024 | 0.4394 / 0.4421 | 74.6 % | -0.6515 |
| `fs_mimff/125C/3.63V` | -1.235 to 1.381 | 76.1 % | 0.8596 / 0.8384 | 0.3663 / 0.3704 | 68.5 % | -0.6554 |
| `fs_mimss/125C/3.30V` | -1.253 to 1.371 | 83.1 % | 1.04 / 1.031 | 0.4367 / 0.4321 | 76.3 % | -0.6515 |
| `fs_mimss/125C/3.63V` | -1.265 to 1.41 | 77.7 % | 0.8756 / 0.8574 | 0.3647 / 0.3646 | 70.1 % | -0.6554 |
| `sf/125C/3.30V` | -1.237 to 1.356 | 82.2 % | 0.9949 / 0.9725 | 0.4249 / 0.4222 | 75.3 % | -0.6522 |
| `sf/125C/3.63V` | -1.246 to 1.368 | 75.4 % | 0.875 / 0.8529 | 0.3797 / 0.3836 | 69.2 % | -0.6562 |
| `sf_mimff/125C/3.30V` | -1.216 to 1.365 | 82.7 % | 1.006 / 0.9747 | 0.4242 / 0.4288 | 74.5 % | -0.6522 |
| `sf_mimff/125C/3.63V` | -1.239 to 1.353 | 74.6 % | 0.8673 / 0.842 | 0.3865 / 0.3832 | 68.9 % | -0.6562 |
| `sf_mimss/125C/3.30V` | -1.246 to 1.369 | 83.0 % | 1.004 / 0.9826 | 0.4167 / 0.4161 | 76.1 % | -0.6522 |
| `sf_mimss/125C/3.63V` | -1.263 to 1.381 | 76.1 % | 0.8825 / 0.8618 | 0.3779 / 0.3761 | 69.9 % | -0.6562 |
| `ff/125C/3.30V` | -1.26 to 1.403 | 85.1 % | 1.021 / 0.9866 | 0.4601 / 0.4592 | 76.9 % | -0.6569 |
| `ff/125C/3.63V` | -1.27 to 1.412 | 77.8 % | 0.8775 / 0.8427 | 0.4061 / 0.4027 | 70.2 % | -0.6613 |
| `ff_mimff/125C/3.30V` | -1.25 to 1.388 | 84.1 % | 1.012 / 0.9743 | 0.4614 / 0.465 | 75.9 % | -0.6569 |
| `ff_mimff/125C/3.63V` | -1.252 to 1.399 | 77.1 % | 0.8704 / 0.8327 | 0.4117 / 0.4106 | 69.4 % | -0.6613 |
| `ff_mimss/125C/3.30V` | -1.271 to 1.391 | 84.3 % | 1.006 / 0.9835 | 0.4519 / 0.4534 | 77.5 % | -0.6569 |
| `ff_mimss/125C/3.63V` | -1.284 to 1.424 | 78.5 % | 0.8834 / 0.8515 | 0.4035 / 0.3991 | 70.9 % | -0.6613 |
| `typical/125C/3.30V` | -1.235 to 1.356 | 82.2 % | 1.011 / 0.9925 | 0.4285 / 0.4312 | 75.4 % | -0.6518 |
| `typical/125C/3.63V` | -1.248 to 1.37 | 75.5 % | 0.8611 / 0.8433 | 0.3731 / 0.372 | 69.3 % | -0.6557 |
| `typical_mimff/125C/3.30V` | -1.218 to 1.341 | 81.3 % | 1.001 / 0.9805 | 0.43 / 0.4319 | 74.4 % | -0.6518 |
| `typical_mimff/125C/3.63V` | -1.233 to 1.355 | 74.6 % | 0.8524 / 0.833 | 0.3784 / 0.378 | 68.4 % | -0.6557 |
| `typical_mimss/125C/3.30V` | -1.251 to 1.393 | 84.4 % | 1.041 / 1.017 | 0.4261 / 0.4256 | 76.2 % | -0.6518 |
| `typical_mimss/125C/3.63V` | -1.263 to 1.383 | 76.2 % | 0.8683 / 0.8517 | 0.3713 / 0.3698 | 70.0 % | -0.6557 |
| `ss/-40C/3.30V` | -1.253 to 1.374 | 83.2 % | 0.8535 / 0.8583 | 0.2878 / 0.2861 | 76.4 % | -0.6433 |
| `ss/-40C/3.63V` | -1.269 to 1.389 | 76.5 % | 0.8003 / 0.8048 | 0.2753 / 0.2775 | 70.3 % | -0.6481 |
| `ss_mimff/-40C/3.30V` | -1.242 to 1.383 | 83.8 % | 0.86 / 0.8636 | 0.2886 / 0.2896 | 75.2 % | -0.6433 |
| `ss_mimff/-40C/3.63V` | -1.252 to 1.399 | 77.1 % | 0.8076 / 0.8092 | 0.275 / 0.2769 | 69.7 % | -0.6481 |
| `ss_mimss/-40C/3.30V` | -1.26 to 1.411 | 85.5 % | 0.8777 / 0.8811 | 0.2832 / 0.2872 | 77.1 % | -0.6433 |
| `ss_mimss/-40C/3.63V` | -1.299 to 1.402 | 77.2 % | 0.8075 / 0.8121 | 0.2767 / 0.2719 | 71.0 % | -0.6482 |
| `fs/-40C/3.30V` | -1.272 to 1.396 | 84.6 % | 0.8721 / 0.8763 | 0.3223 / 0.3189 | 77.8 % | -0.6485 |
| `fs/-40C/3.63V` | -1.287 to 1.408 | 77.6 % | 0.8263 / 0.8278 | 0.3053 / 0.3068 | 71.3 % | -0.6537 |
| `fs_mimff/-40C/3.30V` | -1.256 to 1.406 | 85.2 % | 0.8799 / 0.8813 | 0.3195 / 0.3231 | 77.4 % | -0.6485 |
| `fs_mimff/-40C/3.63V` | -1.295 to 1.419 | 78.2 % | 0.8346 / 0.8321 | 0.3154 / 0.3113 | 70.6 % | -0.6537 |
| `fs_mimss/-40C/3.30V` | -1.285 to 1.408 | 85.3 % | 0.8798 / 0.8842 | 0.3161 / 0.3185 | 78.3 % | -0.6485 |
| `fs_mimss/-40C/3.63V` | -1.32 to 1.42 | 78.3 % | 0.8334 / 0.835 | 0.3117 / 0.3061 | 72.1 % | -0.6537 |
| `sf/-40C/3.30V` | -1.272 to 1.394 | 84.5 % | 0.8594 / 0.8499 | 0.3155 / 0.3135 | 77.6 % | -0.6492 |
| `sf/-40C/3.63V` | -1.278 to 1.405 | 77.4 % | 0.8159 / 0.8071 | 0.3027 / 0.3008 | 71.2 % | -0.6545 |
| `sf_mimff/-40C/3.30V` | -1.264 to 1.379 | 83.6 % | 0.8507 / 0.8401 | 0.3215 / 0.32 | 76.4 % | -0.6492 |
| `sf_mimff/-40C/3.63V` | -1.265 to 1.39 | 76.6 % | 0.808 / 0.798 | 0.3041 / 0.3055 | 70.3 % | -0.6545 |
| `sf_mimss/-40C/3.30V` | -1.291 to 1.407 | 85.3 % | 0.8668 / 0.8581 | 0.3183 / 0.3103 | 78.5 % | -0.6492 |
| `sf_mimss/-40C/3.63V` | -1.292 to 1.417 | 78.1 % | 0.8226 / 0.8147 | 0.302 / 0.3018 | 71.8 % | -0.6545 |
| `ff/-40C/3.30V` | -1.296 to 1.41 | 85.5 % | 0.8787 / 0.8668 | 0.354 / 0.35 | 78.8 % | -0.6547 |
| `ff/-40C/3.63V` | -1.301 to 1.444 | 79.6 % | 0.8579 / 0.8397 | 0.345 / 0.3437 | 72.2 % | -0.6604 |
| `ff_mimff/-40C/3.30V` | -1.282 to 1.421 | 86.1 % | 0.8892 / 0.8696 | 0.3587 / 0.3569 | 77.9 % | -0.6547 |
| `ff_mimff/-40C/3.63V` | -1.282 to 1.405 | 77.4 % | 0.8321 / 0.8194 | 0.3447 / 0.3471 | 71.1 % | -0.6604 |
| `ff_mimss/-40C/3.30V` | -1.308 to 1.447 | 87.7 % | 0.9031 / 0.8871 | 0.3524 / 0.3518 | 79.5 % | -0.6547 |
| `ff_mimss/-40C/3.63V` | -1.307 to 1.431 | 78.8 % | 0.8462 / 0.836 | 0.3376 / 0.3393 | 72.2 % | -0.6604 |
| `typical/-40C/3.30V` | -1.272 to 1.419 | 86.0 % | 0.8823 / 0.8755 | 0.3158 / 0.319 | 77.7 % | -0.6488 |
| `typical/-40C/3.63V` | -1.291 to 1.431 | 78.8 % | 0.8378 / 0.8296 | 0.306 / 0.3067 | 71.2 % | -0.654 |
| `typical_mimff/-40C/3.30V` | -1.256 to 1.38 | 83.6 % | 0.8566 / 0.8524 | 0.318 / 0.3218 | 76.9 % | -0.6488 |
| `typical_mimff/-40C/3.63V` | -1.276 to 1.392 | 76.7 % | 0.8131 / 0.8088 | 0.3085 / 0.3094 | 70.4 % | -0.654 |
| `typical_mimss/-40C/3.30V` | -1.282 to 1.431 | 86.7 % | 0.8893 / 0.883 | 0.3143 / 0.3173 | 78.5 % | -0.6488 |
| `typical_mimss/-40C/3.63V` | -1.303 to 1.417 | 78.1 % | 0.8274 / 0.8242 | 0.3043 / 0.3037 | 72.0 % | -0.654 |
| `ss/27C/3.30V` | -1.23 to 1.351 | 81.9 % | 0.8876 / 0.8877 | 0.3181 / 0.3239 | 75.2 % | -0.6448 |
| `ss/27C/3.63V` | -1.244 to 1.396 | 76.9 % | 0.7992 / 0.795 | 0.2832 / 0.2869 | 69.2 % | -0.649 |
| `ss_mimff/27C/3.30V` | -1.221 to 1.336 | 80.9 % | 0.8772 / 0.8777 | 0.3208 / 0.3194 | 74.3 % | -0.6448 |
| `ss_mimff/27C/3.63V` | -1.231 to 1.381 | 76.1 % | 0.791 / 0.7863 | 0.2865 / 0.2888 | 68.4 % | -0.649 |
| `ss_mimss/27C/3.30V` | -1.243 to 1.365 | 82.7 % | 0.8965 / 0.8969 | 0.3164 / 0.3175 | 76.0 % | -0.6448 |
| `ss_mimss/27C/3.63V` | -1.26 to 1.408 | 77.6 % | 0.8058 / 0.8021 | 0.2818 / 0.2854 | 70.0 % | -0.649 |
| `fs/27C/3.30V` | -1.259 to 1.379 | 83.6 % | 0.9017 / 0.9007 | 0.3511 / 0.3489 | 76.8 % | -0.6495 |
| `fs/27C/3.63V` | -1.277 to 1.392 | 76.7 % | 0.7959 / 0.7931 | 0.3159 / 0.3147 | 70.5 % | -0.654 |
| `fs_mimff/27C/3.30V` | -1.244 to 1.389 | 84.2 % | 0.9107 / 0.9049 | 0.3533 / 0.3528 | 75.8 % | -0.6495 |
| `fs_mimff/27C/3.63V` | -1.264 to 1.403 | 77.3 % | 0.805 / 0.7963 | 0.3218 / 0.3188 | 69.2 % | -0.654 |
| `fs_mimss/27C/3.30V` | -1.266 to 1.392 | 84.4 % | 0.9098 / 0.9094 | 0.3446 / 0.3446 | 77.6 % | -0.6495 |
| `fs_mimss/27C/3.63V` | -1.282 to 1.405 | 77.4 % | 0.8028 / 0.8 | 0.3105 / 0.3128 | 71.1 % | -0.654 |
| `sf/27C/3.30V` | -1.254 to 1.376 | 83.4 % | 0.8804 / 0.8676 | 0.345 / 0.3427 | 76.6 % | -0.6503 |
| `sf/27C/3.63V` | -1.264 to 1.388 | 76.5 % | 0.7961 / 0.7828 | 0.3149 / 0.316 | 70.1 % | -0.6549 |
| `sf_mimff/27C/3.30V` | -1.235 to 1.361 | 82.5 % | 0.872 / 0.857 | 0.344 / 0.3455 | 75.7 % | -0.6503 |
| `sf_mimff/27C/3.63V` | -1.253 to 1.374 | 75.7 % | 0.7888 / 0.774 | 0.3171 / 0.3193 | 69.5 % | -0.6549 |
| `sf_mimss/27C/3.30V` | -1.271 to 1.414 | 85.7 % | 0.9061 / 0.89 | 0.3423 / 0.3426 | 77.3 % | -0.6503 |
| `sf_mimss/27C/3.63V` | -1.286 to 1.401 | 77.2 % | 0.8028 / 0.7904 | 0.3188 / 0.3156 | 70.9 % | -0.6549 |
| `ff/27C/3.30V` | -1.27 to 1.395 | 84.6 % | 0.8931 / 0.8763 | 0.3755 / 0.3792 | 77.7 % | -0.6553 |
| `ff/27C/3.63V` | -1.292 to 1.431 | 78.9 % | 0.8264 / 0.8031 | 0.3499 / 0.3507 | 71.5 % | -0.6603 |
| `ff_mimff/27C/3.30V` | -1.266 to 1.406 | 85.2 % | 0.9048 / 0.8782 | 0.3846 / 0.3845 | 77.0 % | -0.6553 |
| `ff_mimff/27C/3.63V` | -1.278 to 1.417 | 78.1 % | 0.8194 / 0.794 | 0.3525 / 0.3569 | 70.5 % | -0.6603 |
| `ff_mimss/27C/3.30V` | -1.282 to 1.408 | 85.3 % | 0.9 / 0.8852 | 0.374 / 0.3788 | 78.1 % | -0.6553 |
| `ff_mimss/27C/3.63V` | -1.3 to 1.418 | 78.1 % | 0.8142 / 0.8003 | 0.3499 / 0.3488 | 72.1 % | -0.6603 |
| `typical/27C/3.30V` | -1.252 to 1.377 | 83.5 % | 0.8899 / 0.8816 | 0.3449 / 0.3456 | 76.7 % | -0.6499 |
| `typical/27C/3.63V` | -1.275 to 1.415 | 78.0 % | 0.8125 / 0.7984 | 0.3146 / 0.3146 | 70.4 % | -0.6544 |
| `typical_mimff/27C/3.30V` | -1.241 to 1.362 | 82.6 % | 0.8809 / 0.8715 | 0.3503 / 0.3516 | 75.9 % | -0.6499 |
| `typical_mimff/27C/3.63V` | -1.256 to 1.376 | 75.8 % | 0.7877 / 0.7786 | 0.3176 / 0.3159 | 69.5 % | -0.6544 |
| `typical_mimss/27C/3.30V` | -1.269 to 1.389 | 84.2 % | 0.8972 / 0.8898 | 0.3455 / 0.3434 | 77.3 % | -0.6499 |
| `typical_mimss/27C/3.63V` | -1.289 to 1.402 | 77.3 % | 0.8017 / 0.7944 | 0.3159 / 0.311 | 71.1 % | -0.6544 |

**The two peaks against each other at 3.30 V and 3.63 V.** Both peaks are
measured at 90 points (30 at 125 C, 30 at -40 C and 30 at 27 C). At 51 the
differential `x1` extrema mirror within 1.4 mV and `x1_vdd_frac` is the same to
a tenth of a point. At `ss/125C/3.63V`, `ss_mimss/125C/3.30V`, `fs/-40C/3.30V`,
`sf_mimss/-40C/3.30V`, `typical/-40C/3.63V` and `typical/27C/3.30V` they differ
by 1.6 to 10.9 mV with the same `x1_vdd_frac` to a tenth of a point. At the
other 33 they differ by 24.3 to 26.0 mV, 1.3 to 1.6 points of VDD, with the
positive start the wider at nineteen and the negative start at fourteen.

The `x1` node voltages, each compared with the other start's opposite node,
follow the same pattern (at most 0.75 mV apart at the 51, 0.9 to 5.5 mV at the
six, 12.9 to 17.4 mV at the other 33). The `x2` node voltages, compared the same
way, mirror less closely: up to 7.8 mV apart at the 51, 1.0 to 4.0 mV at the six
and 4.4 to 22.1 mV at the other 33. As at 2.97 V, the differential `x1` mirror
is not a statement about every node voltage.

**What the supplies show.** The peak start costs about the same swing in volts
at every supply: `x1` is 2.65 to 2.81 Vpp at 3.30 V and 125 C, 2.75 to 2.89 Vpp
at 3.30 V and -40 C, 2.67 to 2.83 Vpp at 3.30 V and 27 C, 2.66 to 2.85 Vpp at
3.63 V and 125 C, 2.75 to 2.91 Vpp at 3.63 V and -40 C and 2.71 to 2.89 Vpp at
3.63 V and 27 C, against 2.53 to 2.87 Vpp at 2.97 V. Its share of VDD therefore
falls with the supply, from 85.3 to 96.8 % at 2.97 V to 73.3 to 87.7 % here, and
its margin over the rising zero crossing from 7.2 to 9.7 points to 5.7 to 8.8.
The OTA's range grows faster than the node swing (0.72 to 1.21 Vpp at 2.97 V,
1.31 to 1.76 Vpp at 3.30 V and above), so the `x1` node fractions fall from
1.132 to 1.891 at 2.97 V to 0.774 to 1.062 here, and the `x2` nodes come under
their limit. Both row 2.9 metrics still miss at every one of the 180 points, so
the exact peaks fail row 2.9 at all 270 points measured of 270 (every point of
the grid).

## The FFT record (`pcm_capture_*`)

`analysis/spectrum.py` needs the tone bin more than 4 bins from DC and from
8 kHz, so at 1 kHz and 32 kS/s the shortest record it grades is 512 words
(tone bin 16). With the 16 discarded words that is 67584 post-reset clocks
through the DR-0003 chain (CIC4 divide by 32, 53-tap FIR divide by 4). Run
once, the decks cost 0.12 to 0.14 s per clock on the shared host. The fleet
run of 2026-12-27 (below) reached 71 to 73 % of the record in the job's
7,100 s, which puts an anchor at about 9,700 to 10,000 s there: beyond the
longest job ceiling (7200 s). The record therefore ran as two rounds
("A transient that spans two jobs", below) and is
[recorded](modulator/records/20261227-164734-9aa318b-pcm_capture.md) at all
three anchors ("The FFT record", below).

**Capture decks.** `python3 sim/modulator/pcm_capture.py` writes
`testbench/pcm_capture_<anchor>.spice` for `tt/27C/3.30V`, `ss/125C/2.97V`
and `ff/-40C/3.63V` on `mimcap_typical`, and `pcm_capture.request.json`, a
deck-list request (`--check` is a unit test). Each deck is `sd_mod_fast`
under the DR-0001 drive, a 1 kHz differential sine at -3 dBFS (0 dBFS is the
2.0 V reference span, so 1.4159 V peak) that starts at a rising zero crossing
when the reset is released, at the `swing_tone` deck's 5 ns largest step. A
control block runs the transient, resamples the latch `q` and the comparator
input `x2` every 24.4140625 ns, a tenth of the clock period (`linearize`,
which interpolates on the `.tran` step), and writes `bits.txt` (`wrdata`):
row `10 s` of that file is taken at `s` clock periods and reads the decision
of strobe `s - 1`, which the latch holds until the next strobe; row
`10 (s - 1) + 1` reads `x2` 24.414 ns into that strobe's clock, in the hold
between `phi2` falling (22.95 ns) and `phi1` strobing (28.19 ns). `wrdata`
repeats the time before each vector, so a row is `<time> <v(q)> <time>
<v(x2)>`. One settled bit and one held voltage per clock leave the
simulator, 16.5 ms of circuit in about 55 MB (the decks wrote 8 kB of
decisions alone until 2026-12-27). Of the grids that print exactly in the
deck's seven decimals, a tenth is the coarsest that puts a row in the hold,
so every clock edge and the record's end fall on the grid. The control block
ends in
`quit`: under `ngspice -b` a deck whose control block says `run` and that
also carries a `.tran` card simulates the transient twice, the second time
for nothing, and these decks did until 2026-12-26 (the 422-clock probe's
116 s was a double run). Only `q`, `x1`, `x2` and `i(vdd)` are saved, the
vectors the capture and the `.meas` cards read: the record holds about 82
million solver samples. The request is a deck list because
the corner engine composes its own control block after the netlist's, runs
the transient there and ends in `quit`: a netlist that runs its own transient
would be simulated twice, the first time at the deck's nominal supply. A deck
list ships each deck byte-for-byte with its include closure and brings the
declared outputs home. The stager refuses a `..`-climbing include, so the
modulator netlist is reached through the link `testbench/sd_mod.spice`. The
`.meas` cards (capture end, both integrators' envelopes and the mean VDD
current, for row 2.8) are in each unit's stdout.

`analysis/pcm_eval.capture` reads one decision per clock at VDD/2 from every
tenth row after the reset release. Each timestamp must be finite and within
0.0001 grid steps of its expected time. This allows for accumulated rounding
in `linearize` and detects a dropped or repeated row. Both copies of a row's
timestamp must agree. The sampled latch voltage and held comparator input
must be finite, and a latch read between 0.1 and 0.9 VDD is unresolved.
Any of these errors marks the anchor incomplete. A four-column file needs
at least two rows per clock so the held input can be sampled.
`capture_bits` returns the decisions alone.
`decision_errors` counts, as `equiv_eval` does, the decisions that a deck
makes against its own `x2` by more than 5 mV, with the largest `|x2|` among
them, and `capture_figures` grades the decisions through `figures` and
carries both counts (`n/a` in a two-column file). `read_rows` splits a
capture into rows, and `capture_rows` and `capture_figures_rows` are
`capture` and `capture_figures` on rows a caller already split, the way
`sim/record_pcm.py` grades every capture. The read is 3.78 ns before
the strobe, so the latch's kickback onto `x2`, 11 to 13 mV over the
regeneration, is not in it. `sim/record_pcm.py`
is the record's reduction (NumPy and SciPy, like the decimator model; the
command is in its docstring). It verifies the committed decks and request
against the generator, binds each unit to them and to the committed netlists
through the report's digests and `bits.txt` to its recorded digest, and
marks a unit incomplete that did not pass, brought no capture home, stopped
before the record's end or holds another clock count. The record names the
drive, MIM section, analog transient, digital discard, retained words,
coherent bin, decimator revision (the behavioral model, the pinned RTL
and the reduction modules by digest) and the decision accounting beside the
figures, `decision_errors` and `decision_error_max_abs_x2_v` among them. No
limit is applied: the SNDR, ENOB and SFDR rows are proposed.
`test_record_pcm.py` exercises it on synthetic captures of the record's
length, and on a unit collected from the fleet, whose content hashes are in
its completion record (`unit.json`, below).

A report the client collected from the fleet (`--attach`) carries each
unit's deck digest but `null` for its content hashes: the worker wrote
`output_sha256` (the digest of each declared output) and the include
closure to `<unit>/unit.json` when the unit completed, after its outputs
were on disk, and the merged report keeps the deck digest alone. A report
of a local run carries them in `units[]`. The recorder reads each unit's
hashes from the report, or from that completion record when the report has
none; the record must name the unit and agree with the report on the deck
digest, the status and the exit code, and the recorder then checks the
include closure against the committed netlists and `bits.txt` (or
`state.raw`) on disk against the recorded digest, as for a local report.
Every completion record read is archived under `unit_records` and listed
in the record's Markdown by digest. Before 2026-12-27 the recorder read
`include_sha256` only from `units[]` and refused every collected fleet
report ("the unit's include closure differs from the committed netlists");
its tests built that shape by hand.

**Local probe, not a record** (dispatch host, ngspice 47, `num_threads` 1,
`klt sim` with the `local` backend, two workers, 2026-12-27): the three decks
at 1024 post-reset clocks with and without the `x2` column, from the same
generator. The decisions are identical at every anchor, clock for clock, and
the latch voltages agree to the printed digit apart from rounding of about
1e-17 V, so the finer `linearize` grid and the second vector change nothing
the record grades; each file holds 10,641 rows, the record's end on the
grid, with no extra row. No deck decides against its own `x2` at the three
anchors over 1024 clocks at the capture's 5 ns step, and no read is
unresolved. The `x2` read 24.414 ns into each clock is within 1.6 µV of
`x2` at the strobe (nominal anchor, 128 clocks, every raw sample of a run
that saved `x2`, `phi1` and `phi2`), so the hold's own settling is not in
the read either. The 1024-clock decks took 117 to 127 s each, 2 to 4 s more
than the two-column ones.

**Local probe, not a record** (dispatch host, ngspice 47, `num_threads` 1,
2026-12-26, before the `quit`: a double run). The three decks over 422
post-reset clocks (116 s at the nominal point) through `klt sim` with the
`local` backend bring `bits.txt`
home with 422 resolved reads at each anchor; the unit record carries the
deck's SHA-256 and those of `sd_mod.spice` and `sd_mod_ideal_clk.spice`. At
the nominal anchor a run of the same transient that also saved every sample
of `q` and `phi2` gives the same 422 decisions through `pcm_eval.bitstream`,
a raw-waveform reader since retired
([source as used](https://github.com/2AMLogic/gf180-sigma-delta-adc/blob/0232ffea21237555275404c365ba3036c9ae50eb/sim/analysis/pcm_eval.py#L34-L45));
the nominal and fast anchors decide alike on all 422 clocks, and the slow
anchor opens with the complementary idle pattern and holds 257 ones, as both others do.
A `--dry-run` of the batch request is valid: three units, the include
closure staged, `$PDK_ROOT` resolved on the worker, a 7200 s job bound at the
`simlong` ceiling.

**Run time and the step.** The solver's own step control sets the cost, not
the largest step: 0.25 s per clock for 462 clocks at the nominal point on
the shared host at 5 ns, 0.23 s at 20 ns with 11 % fewer accepted steps.
Both were double runs. Run once, the same 462 clocks take about 58 s, and
the 64-clock decks take 17.7 to 18.1 s where the double ones took 30.4 to
32.1 s, with `bits.txt` byte-identical at all three anchors: 0.12 to 0.14 s
per clock here. The estimate from the 120-clock `equiv` units, which the
fleet's workers ran 1.6 times faster than this host (256 to 286 s against
412 s), put the record at about 5,100 to 5,900 s per anchor there. The
fleet run of 2026-12-27 says otherwise: in the unit's 7,100 s the nominal
anchor reached 11.786 ms of the 16.510 ms transient and the slow anchor
12.068 ms (ngspice's last progress values in the preserved stdout), 0.147
and 0.144 s per clock, so the deck does not run faster there than here and
an anchor needs about 9,700 to 10,000 s. The transient's progress was
steady, so the figure is an extrapolation of 71 to 73 %, not a timed record.
The coarser step is not free: it
changes 4 of 422 decisions and the `x2` minimum by 0.7 mV, so the step is
part of any PCM record and 20 ns is not a faster deck. No solver option was
found that makes the deck twice as fast without changing its decisions. The
record needs a transient that spans jobs or a ceiling above 7,200 s
([klayout-tools #11347](https://github.com/2AMLogic/klayout-tools/issues/11347));
three anchors on one `m6i.4xlarge` did not fit it.

**A transient that spans two jobs.** ngspice keeps no checkpoint, but this
circuit has no inductor, so its state is its node voltages: 90 at each
anchor (116 vectors with the 26 branch currents). The record now runs as two
rounds (`python3 sim/modulator/pcm_capture.py`; `--check` is a unit test).
Round A, `pcm_capture_a.request.json`, runs per anchor a head deck
(`pcm_capture_<anchor>_head.spice`, the one-job deck to the splice,
`t_a` = 8,260,009.765625 ns: 33,792 post-reset decisions, then the boundary
sample, which reads the strobe before the splice) and a state deck
(`_state.spice`): the same transient with `.save all` and `.tran tstart` two
grid steps before the splice. ngspice stores nothing before `tstart`, so the
deck holds a few kilobytes, and its last point, written as a binary raw file
(`state.raw`), is the whole state there at full double precision. Round B,
`pcm_capture_b.request.json`, is written by `--tail <round A report>` from
the states a collected report brings home: per anchor a tail deck
(`_tail.spice`) that sets every node voltage (`.ic`), runs with `uic`, counts
its time from the splice, starts the drive at its phase there (the sine is
`SIN(1.65 A 1k 0 0 PHASE)`) with the reset released, and captures the other
33,791 decisions; its `.meas` windows start at its first instant. A state
that does not end at the splice is refused. Both rounds are deck lists at the
one-job request's options, with `options.max_workers` at their unit count
(6 and 3): without it the worker's pool falls back to `os.cpu_count() // 8`,
two decks at a time on a 16-vCPU instance, and round A would take three waves
of about 4,970 s, past the job ceiling (`klt sim --dry-run` warns of exactly
that estimate). At 0.147 s per clock each unit is about 4,970 s of its 7,100 s
timeout and the six units of round A run at once on one instance, so the
fleet cost is two instance-rounds, the second after the first's states.
Every request asks for `batch.capacity: on-demand`: a round runs about 83
minutes and the fleet has seen Spot reclaims 60 to 70 minutes into a run,
which would lose a transient that has no checkpoint.
`analysis/pcm_eval.splice_rows` joins a head's capture to its tail's as
rows (`read_rows`): the tail's first row is the splice instant, which the
head's last row already holds, and the two must agree within 10 µV or the
tail did not restart from the head's state; the splice is added to the
tail's times from its second row on, printed to thirteen digits. `splice`
is the same join as the text `pcm_eval.capture` reads. `record_pcm.py
--round-a <round A report> <round B report>` grades the two rounds into
one record: it binds every head, state and tail unit to the generator and
the committed netlists, requires the tail deck to be the one the state
writes and the state to end at the splice, joins the captures' rows and
grades them as it grades a one-job capture's (`capture_figures_rows`),
combines the two halves' envelopes and weights their supply currents by
their durations, and archives both reports and the states in hex
(`test_record_pcm.py` exercises it on synthetic two-round captures whose
table is the one-job record's of the same loop). Until 2026-12-28 the
recorder built the joined text and split it back into rows to grade it,
with the text live through the grading; on the nominal anchor's real round
A head (27 MB) joined to a synthetic tail of round B's length, grading
from the rows took the peak RSS of the join and grade from 605 to 379 MiB
and its time from 3.0 to 2.0 s, with the same figures and the same text
from `splice`.
The recorder compares a deck's `capture_end_s` with the exact decimal instant
it must have reached (`measureprec` 12 prints every instant of this record
without loss); the binary product and difference of the period sit an ulp
either side of it at some clock counts and refused a tail that had reached
its end.

**Round A on the fleet.** The first submission (`klt-sim-61784ca88314`,
Spot `m6i.4xlarge` `i-0367f86a3c217dba3`, launched 12:36 UTC on 2026-12-27
after five `shared_vcpu_budget` refusals from 12:21) was cancelled from
outside this step at 13:03 UTC, 27 minutes into its run (`klt sim
--cancel`; this step cancelled nothing), and brought nothing home. The
second submission, `klt-sim-befe9ed1880a`, on demand (`m6i.4xlarge`
`i-03632aed9172714f2`), went in at 13:05 UTC and launched at once: six
units in a pool of six, 4,812 to 5,079 s each, all passed, collected at
14:31 UTC. Every head's `capture_end_s` is the splice
(8.260009765625 ms) and every state file holds 90 node voltages there.
Over the first 33,793 strobes of each anchor the fast deck decides
against its own `x2` by more than 5 mV **nowhere**: 0 at
`tt/27C/3.30V`, `ss/125C/2.97V` and `ff/-40C/3.63V`, where the real-clock
`sd_mod` deck misdecided 55 of 120 at the slow anchor (`equiv_dc`). The
heads' envelopes to the splice: `x1` from -1.2193 to 1.2156 V (nominal),
-1.1324 to 1.1359 V (slow), -1.2596 to 1.2609 V (fast); `x2` within
±0.361, ±0.333 and ±0.376 V; `idd_avg` -0.650, -0.643 and -0.661 mA.
This is half a record: round B (`pcm_capture_b.request.json`, written by
`--tail` from these states; `klt-sim-712b8cf9b5d1`, on demand) holds the
other 33,791 strobes, and the 512-word spectrum is graded only when both
are home. Round A's report and artifacts were collected under
`/tmp/gf180-sdadc-issue3-pcm/a` on the dispatch host; without them,
`klt sim sim/modulator/testbench/pcm_capture_a.request.json --attach
klt-sim-befe9ed1880a -o <empty dir>` (with `$PDK_ROOT` set) collects
them again.

**Local end-to-end probe of the two-job flow on real `klt sim` reports, not
a record** (dispatch host, ngspice 47, 2026-12-27; the generator's decks at
`--clocks 64` and `--clocks 192`, each round through `klt sim` with the
`local` backend and `max_workers` 1, so one deck at a time; 8 to 10 s per
deck at 64 clocks, about 14 s at 192). `pcm_capture.py --tail <report>`
read the three states from the collected round A report (90 node voltages
each, at the splice), round B ran the tail decks it wrote, and
`record_pcm.grade_two_job` graded the three anchors from the two reports:
192 post-reset decisions at each, the tail deck on disk the one the state
writes, no decision against its own `x2`. Before the two fixes above this
probe failed twice: `--tail` raised `AttributeError` on the report's
`outputs` (a list of names, read as a dict) and the recorder refused the
tail's end (`7.568359375000e-06` against a bound of `7.568359375000003e-06`).

**Local probe of the two-job decks, not a record** (dispatch host, ngspice
47, `num_threads` 1, 2026-12-27; the generator's decks at `--clocks 256`
against its one-job deck at the same 256 clocks, each anchor's head, state
and tail run one after another). At `tt/27C/3.30V`, `ss/125C/2.97V` and
`ff/-40C/3.63V` the spliced capture reads 256 decisions where the one-job
deck reads 256, the first 129 the head's, and no decision differs; neither
capture decides against its own `x2`. The head's rows are the one-job deck's
to every printed digit. After the splice the `x2` reads differ from the
one-job deck's by at most 10.1 µV (nominal), 3.8 µV (slow) and 14.1 µV
(fast) over 127 rows each: the solver restarts without its step history, and
the loop's state follows to within that. A probe of the same mechanism on a
two-capacitor RC restarts within 0.6 µV of a 6-digit state. Each state file
holds 90 node voltages at 41,259.765625 ns, the splice.

**Round B on the fleet** (`klt-sim-712b8cf9b5d1`, on demand `m6i.4xlarge`,
launched 14:33 UTC on 2026-12-27, done at 15:59 UTC after 5,127 s): three
tail units in a pool of three, all passed, 4,876 to 5,115 s each. Collected
at 16:06 UTC by `klt sim ... --attach` into `/tmp/gf180-sdadc-issue3-pcm/b`
with round A's report and artifacts still under
`/tmp/gf180-sdadc-issue3-pcm/a`. Every tail's `capture_end_s` is its end,
8.249755859375 ms (33,791 clocks after the splice), and at the seam the
tail's first row is the head's last within 0.66 µV on `q` and 3.9 µV on
`x2` at every anchor (the recorder requires 10 µV). The head's and the
tail's mean supply currents agree to within 1e-9 A at each anchor.

**The FFT record**
([record](modulator/records/20261227-164734-9aa318b-pcm_capture.md), written by
`record_pcm.py --round-a`; PASS, 3/3 anchors graded, 0 incomplete). The
DR-0001 drive, 1 kHz differential at -3 dBFS (1.4159 V peak) from a rising
zero crossing at the reset release, on `mimcap_typical`; 67,584 post-reset
clocks (16.5097656 ms) at the 5 ns largest step in two jobs; 16 words
discarded, 512 retained, coherent at bin 16, graded over 0-8 kHz. The
splice (8.26 ms) lies inside the graded window. Decisions against the
deck's own `x2` by more than 5 mV: 0 of 67,584 at each anchor, the
whole-capture count that the 120-clock and 2,048-clock `equiv` windows
could not give. The figures:

| Anchor | QD SNDR (dB) | ENOB (bits) | SFDR (dB) | Spur (kHz) | `x1` (V) | `x2` (V) | `idd_avg` (mA) | SNDR with budget (dB, estimate) |
|---|---:|---:|---:|---:|---|---|---:|---:|
| `tt/27C/3.30V` | 95.96 | 15.65 | 100.43 | 3.1875 | -1.2310 to 1.2311 | -0.3602 to 0.3606 | -0.650 | 78.53 |
| `ss/125C/2.97V` | 95.48 | 15.57 | 103.35 | 5.9375 | -1.1324 to 1.1360 | -0.3344 to 0.3334 | -0.643 | 78.52 |
| `ff/-40C/3.63V` | 92.68 | 15.10 | 94.95 | 2.875 | -1.2597 to 1.2615 | -0.3749 to 0.3754 | -0.660 | 78.45 |

`qd_*` are quantization plus distortion of the ideal-phase deck, without
noise. The last column adds the analytic 125 C budget (RSS 117.4 uV rms:
`kT/C` 9.8, first-OTA thermal 73.9, flicker 56.3, second integrator 17.8
and the jitter/reference/charge-injection/settling/decimator allocation
69.0 uV rms; the record lists each term with its basis) to the residual;
it is an estimate that errs low, since the allocation rows may overlap
what the transient already carries. The OTA thermal term is a first-order
estimate on a planning load, and three of the five rows are allocations,
not extracted. Against the proposed rows (2.4 SNDR >= 74 dB, ENOB >=
12.0 bits; 2.5 DR >= 78 dB; 2.6 SFDR >= 80 dB) the quantization-plus-distortion
figures and the estimate are above row 2.4 and 2.6, but this is a 512-word
record at three anchors on one MIM section with ideal references, no
mismatch and no circuit noise: rows 2.4 to 2.6 stay pending on the
protocol of spec section 4 and DR-0001 section 4 (2^17 samples, all 45
points with model cross-checks, the `-2 dBFS` drive, the DR at -60 dBFS,
a bound on MIM ratio distortion, local mismatch and post-layout anchors).
At -3 dBFS the `x1` envelopes are 2.46, 2.27 and 2.52 Vpp differential and
`x2` 0.72, 0.67 and 0.75 Vpp, 2.4 to 3.7 % and 1.4 to 1.9 % below the
2.52, 2.34, 2.62 and 0.73, 0.68, 0.77 Vpp the `swing_tone` record measures
at the same three points on typical MIM at -2 dBFS; the mean supply
currents agree to four digits. `idd_avg` is kept for row 2.8.

## The FFT reduction and its budget

`analysis/pcm_eval.py` (modulator FFT, with `analysis/noise_budget.py`
beside it) grades the `pcm_capture` record above, synthetic data and the
local captures (the fleet run of 2026-12-27 that ran to its ceiling produced
none).
Its `decision_errors` is the FFT record's account of the comparator: the
decisions the fast deck makes against its own input over the whole capture,
which the `equiv_*` records establish only over their windows.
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
  every printed digit. That record ran at a 0.5 ns largest step, and its
  misses are at the cold and fast points where that step decides the
  `comparator_trip` decisions; it has not been re-run at a finer step.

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

## Row 2.9 design options (`modulator/swing_options.py`)

`modulator/swing_options.py` edits copies of `sd_mod.spice` and of the
`ota_settle` bench for each design option of decision record 0004 (series
resistance in the charge-transfer paths, capacitance at the first amplifier's
input, first- and second-integrator scaling), and builds their decks at five
screening points as one `klt sim` deck list. `design/` is not written.

```sh
W=.klt/options   # inside the repository, so klt can stage the includes
python3 sim/modulator/swing_options.py generate $W --clocks 384 \
    --drives swing_peak_pos,swing_peak_neg --options base,rsw10k
klt sim $W/decks.json --wait-for-capacity 600 -o $W/out
python3 sim/modulator/swing_options.py record $W
```

`record` takes further work directories and keeps each unit's longest window.
It takes the unchanged circuit (`base`) from the committed 2^14-clock swing and
`ota_settle` records. A short window can reject an option; only 2^14 clocks
from all three start phases can report it within 70 %. The records are under
`modulator/options/records/`, outside `modulator/records/`, so the row 2.9
grade of the committed circuit does not read them.

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: `ota_ac` and `ota_slew` select `mimcap_typical` only. `ota_settle` has
  `ff` and `ss` variants; a corner counts as covered only where `records/`
  holds its record. `swing_tone` covers all three MIM sections at all 45
  PVT points; the `equiv_*` and `pcm_capture` records are at
  `mimcap_typical` only.
- No mismatch: comparator offset and hysteresis are systematic values only.
- Noise and layout parasitics are outside these runs. For row 2.9 the
  `ota_range` range is the OTA's at ideal common-mode feedback, not measured
  inside the switched-capacitor integrator.
- Ideal references, common-mode voltage, supply and bias current.
- The assembled modulator has the DAC step sign check at one nominal point;
  the `equiv_dc`, `equiv_tone` and `equiv_dc_fine` records at three anchors
  over 120 clocks; the `equiv_tone_half` record over the row 2.9 tone's first
  half-wave and the `equiv_tone_half_neg` record over the negative half-wave
  from a falling zero crossing at the reset release (the rising start's own
  second half-wave, the other 42 PVT points and the other MIM sections are
  not compared); endpoint-verified captures at all 135
  `swing_tone` points (every one over the row 2.9 limit on the `x1` nodes;
  the 16 archived extrema are among them); and the late-window threshold
  comparison over 16,384 clocks at three anchors from a rising zero crossing
  and near both peaks (`swing_decision`, `swing_peak_pos`, `swing_peak_neg`),
  at all 45 points at 2.97 V from each exact peak (`swing_peak_pos` and
  `swing_peak_neg`, 85.3 to 95.5 % and 85.3 to 96.8 % of VDD, every point
  over the `x1` node limit) and at both DC endpoints' three anchors
  (`swing_dc_pos`, `swing_dc_neg`), none with a late-window disagreement.
  At 3.30 V and 3.63 V the exact peaks are captured at 90 (positive) and 90
  (negative) of 90 points each, 73.3 to 87.7 % of VDD, every point over the
  `x1` node limit, none with a late-window disagreement; both exact peaks are
  measured at the fast and the nominal anchor, and with the 45 at 2.97 V at
  all 270 points of the grid. The zero-input and half-level DC decks
  (`swing_dc_zero`, `swing_dc_p08`, `swing_dc_n08`) are recorded at the three
  anchors: zero input costs 48.8 to 53.2 % of VDD, +0.8 V 62.0 to 70.8 % and
  -0.8 V 64.3 to 70.8 % of VDD, with the slow anchor over the `x1` node limit at all
  three levels. The other 124 DC levels, the DC endpoints, zero input and the
  half-levels at the other 132 points, and probe coverage
  at the other PVT points and the other MIM sections are pending. The
  `ref_swing_*` records run `sd_mod` over 2048 clocks (one point over 512) at
  22 points only
  ("Open points run on `sd_mod` itself"). The
  FFT record is the preliminary three-anchor evidence (512 words, typical
  MIM, ideal phases): the `equiv_*` records bind the fast deck to `sd_mod` on
  differential envelopes within 5 % but not on `x2` node envelopes, so its
  figures describe the ideal-phase loop. Spec rows 1.x and 2.x stay
  pending.
