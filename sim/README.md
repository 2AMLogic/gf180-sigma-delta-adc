# sim

Testbenches and PVT corner results (ngspice).

| Directory | Contents |
|---|---|
| `behavioral/` | ideal-loop model and its records (`behavioral/README.md`): `python3 -I sim/behavioral/modulator_check.py`, standard library only, no SPICE |
| `analysis/` | waveform and spectrum reductions with unit tests: non-overlap deadtime, integrator settling, closed-loop DAC step, integrator swing (row 2.9), bitstream to PCM through the DR-0003 chain, coherent SNDR/ENOB/SFDR (DR-0001 §4), analytic 125 C noise budget (DR-0001 §3) |
| `clkgen/`, `comparator/`, `ota/` | transistor-level benches (`testbench/`) and append-only 45-point records (`records/`), including the loaded OTA linear range that the row 2.9 swing check needs |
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

``<bench>` is `clkgen`, `comparator`, `ota_ac`, `ota_slew`, `ota_range`,
`ota_settle`, `ota_settle_mimff`, `ota_settle_mimss`, `equiv_dc`,
`equiv_tone`, `equiv_dc_fine` or `swing_tone`. The two settling `_*` requests
run the `ota_settle` deck with the `mimcap_ff` and `mimcap_ss` sections (spec
row 1.4). `swing_tone` reads each point's linear range from the newest
`ota_range` record under `sim/ota/records/`.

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

`equiv_dc.spice` (u = 0, where `x2` lands on 0 every fourth clock and every
such decision is inside the comparator trip region) and `equiv_tone.spice`
(the row 2.9 drive) run both decks from reset in one transient and
`analysis/equiv_eval.py` compares them: the state difference over the clocks
whose decisions agree, the `|x2|` at the first decision that differs, and the
node envelopes. The `_fine` request repeats `equiv_dc` at a 1 ns step. Limits
are 1 mV on the settled-state difference (0.14 % of the smallest per-node
linear range on the grid), 5 mV on the `|x2|` of a differing decision (the
`comparator` record puts hysteresis at 3.65 mV and offset at 1.03 mV at
worst) and 5 % of the reference envelope on each node envelope: the
charge-transfer excursion below follows the clock edges' shape, which the
ideal phases do not copy.

The records (120 clocks after reset) pass at `typical/27C/3.30V` and fail at
the other two anchors, each for a reason of its own:

- `typical/27C/3.30V`: settled states within 0.06 mV; every tone decision
  agrees; at u = 0 the decisions differ only from the strobe where `x2` =
  0.3 uV; envelopes within 1.2 % (`x1`) and 3.2 % (`x2`).
- `ss/125C/2.97V`: the transistor generator strobes 4.96 ns later than the
  nominal edges, and its `phi1` rises in 0.40 ns (10-90 %; 0.15 ns at
  nominal, 0.12 ns ideal) with 0.09 V of undershoot and 0.13 V of overshoot.
  The reference decides against its own `x2` by more than 5 mV at 54 of 119
  strobes (up to 36 mV; the first at `x2` = +31 mV, where `x2` dips 17 mV
  while the latch regenerates) and the fast deck at none, at both the 5 ns
  and the 1 ns step. The StrongARM latch precharges only its outputs, not
  its internal nodes, so with a slow strobe the previous decision outlasts
  a 36 mV input; the `comparator` bench, with an ideal 0.2 ns clock, sees
  this only as 0.5 mV history dependence. The fast deck masks it. `x1` node
  envelopes differ by 12 %.
- `ff/-40C/3.63V`: the generator strobes 2.65 ns early. Settled states within
  0.09 mV and every tone decision agrees, but the `x2` node envelopes differ
  by 33 %: the common-mode transient of the switched CMFB at the phase edges
  follows the edge shape, and the differential envelopes agree to 1 %.

So the fast deck holds the settled loop (states, decisions away from the ss
trip problem) but not the per-node transient envelopes at the extremes.
`equiv_dc_fine` repeats `equiv_dc` at a 1 ns step and finds the same
envelope differences, so they are the clock generator's doing, not the
step's.

## Row 2.9 swing record (`swing_tone`)

`swing_tone.spice` drives the fast deck with a 1 kHz, 1.6 V peak differential
sine (the row 2.7 endpoint, -2 dBFS) that starts at a rising zero crossing
when the reset is released, for 2^14 clocks. ngspice takes each node's
maximum and minimum over every sample from the release on (`.meas`), so no
waveform leaves the fleet; `swing_eval.from_extrema` grades them with the
`ota_range` range of the same PVT point (the range bench has no MIM capacitor,
so it serves all three MIM sections; both integrators use the same `sd_ota`).
The request is 135 units in 17 `simlong` jobs of 8 (`batch.job_timeout_s`
7200): 16424 clocks cost about 46 min per unit at the nominal point.

The first fleet job (`klt-sim-bc57337e02ca`, the `ff` MOS corner at the
typical and `ff` MIM sections, 8 of 135 points) fails every point: `x1`'s
differential envelope is 2.32 to 2.83 Vpp (`x1_vdd_frac` 0.70 to 0.86), each
`x1` node moves 1.33 to 2.67 Vpp against a 1.70 Vpp linear range
(`x1p_range_frac` 0.78 to 1.57) and `x2`'s nodes stay within their range
except at `ff_mimff/125C/2.97V` (0.77). The mean VDD current is 650 to 661
uA. The other 127 points are not yet run, and the per-node figures carry the
envelope uncertainty above; the `x1` margins (12 % to 124 % over the limit)
mostly exceed it.

What the probe shows, before any record: the integrator output does not step
to its new value. At the charge transfer the dumped charge moves the OTA
input by about 0.35 V (the 2 pF of sampling capacitors against the input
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
transistor clock generator, with its equivalence to `sd_mod` shown above.

## What these records do not cover

- Every limit in these benches is a design target taken from issue #3 or
  chosen for the bench, not a ratified spec row.
- MIM: `ota_ac` and `ota_slew` select `mimcap_typical` only. `ota_settle` has
  `ff` and `ss` variants; a corner counts as covered only where `records/`
  holds its record. No loaded swing is simulated at any MIM corner.
- No mismatch: comparator offset and hysteresis are systematic values only.
- No noise, no layout parasitics and no integrator swing (row 2.9). The
  `ota_range` range is the OTA's at ideal common-mode feedback, not measured
  inside the switched-capacitor integrator.
- Ideal references, common-mode voltage, supply and bias current.
- The assembled modulator has the DAC step sign check at one nominal point,
  the `equiv_dc` and `equiv_tone` records at three anchors, and 8 of 135
  `swing_tone` points. `equiv_dc_fine` and the other 127 points are not run
  (fleet capacity); the FFT record is beyond the job ceiling (above). Spec
  rows 1.x and 2.x stay pending.
