# flow

Synthesis and place-and-route recipes (Yosys, OpenROAD), driven through klt.

## Structural power delivery (T1 item 11)

**Every `klt place-and-route` request in this directory carries a `power`
block, and every digital claim built on one is gated on three reads, not
one.** Without `request.power`, `klt place-and-route` still reaches
`target_stage: "route"` and reports `status: "ok"` having run no `tapcell`,
no `global_connect`, no `pdngen` and no filler placement — the routed DEF
has no `SPECIALNETS` section at all, and gate-level LVS still reports
`match`, because a signal-only compare has nothing to say about power. That
is the exact shape `sky130-fpga#41` and `sky130-usb2-phy#59` shipped with.

**`power.row_rail.emitted: true` in a response is not evidence of a PDN
either.** It is a `sky130_fd_sc_hd`-only routing-obstruction fallback
(klayout-tools issue #1442): a real, drawn row-rail shape that keeps the
router from treating a standard cell's own `VPWR`/`VGND` rail as open space
even when `request.power` was omitted entirely. It draws no strap grid, runs
no `tapcell`, and inserts no filler — `emitted: true` only means the
fallback fired, never that a PDN exists.

The three gates, and where each is read:

1. **`power.pdn: true`** in the P&R response, with a named tapcell master.
2. **`power_connectivity.status: "match"`** in a `klt lvs` response — which
   requires `reference.form: "gate-level-verilog"`, the only reference form
   for which `klt lvs` runs the power/ground half of the compare at all.
   Gate on **both** `status` and `power_connectivity.status`; the exit code
   reflects the signal verdict only.
3. **A `klt erc` supply read** declaring `power_net`/`ground_net` as
   `"kind": "supply"` over every strap layer, reporting one electrical
   island per supply and zero `missing_tie`.

`request-par.json` in this directory carries this PDK's default PDN strap
geometry in its `power` block (`power_net`/`ground_net` plus `straps[]`,
layers listed bottom-to-top) — gate 1 above. It started as a starter with
placeholder top-level and netlist names; issue #4 filled in the real ones
(§ Command order). One edit to the `power` block was needed: the starter's
ORFS `split_cuts {Metal3 0.128}` on the `Metal1`–`Metal4` connect is
omitted, because `klt` measures that tuning DRC-dirty on this library
(klayout-tools #4301, #9239: overlapping and off-grid via cuts, 2,624
`klt drc` hits on their `gcd`) and its own `gf180mcu_9t_6M` preset omits it
for that reason. Gates 2 and 3 have their own requests,
`request-lvs.json` (`reference.form: "gate-level-verilog"` and
`options.power_connectivity`) and the supply spec `erc-supply.json`.

## Command order (issue #4)

Every step is one committed request plus its committed report. From a
clean checkout, with `klt` at the pin in `layout/toolchain.json`
(`e26fc891`), Yosys 0.67 and OpenROAD 26Q3-1510 on `PATH`:

```
rm -rf flow/build
klt synthesize flow/request-synth.json --pdk gf180mcuD --format json > <report>
klt place-and-route flow/request-par.json --pdk gf180mcuD --format json > <report>
klt sta flow/request-sta.json --pdk gf180mcuD --format json > <report>
klt drc flow/request-drc.json --format json > <report>
klt lvs flow/request-lvs.json --format json > <report>
klt erc flow/build/par/decimator.gds flow/erc-supply.json --top decimator \
    --pdk gf180mcu --deck gf180mcu --omit-antenna-tables -o <report> --format json
```

`flow/build/` is scratch and git-ignored: synthesis writes its netlist to
`flow/build/syn/decimator_synth.v`, and place-and-route writes the routed
`decimator.def`, `decimator.gds` and the as-built `decimator.v` to
`flow/build/par/`. Each later request names those paths, so the chain
reproduces on a clean checkout without committing the artifacts. Both
`outputs.dir` directories must be empty or absent when a step starts; the
step refuses to overwrite a populated one. The synthesized netlist is
byte-reproducible (`netlist_sha256` in the synthesis report); the routed
result is seeded (`seed: 1`) and single-threaded (`klt` runs OpenROAD with
`-threads 1`).

| Step | Request | Reads | Report |
|---|---|---|---|
| Synthesize | `request-synth.json` | `rtl/decimator.v`, `rtl/decimator_coef.v` | `reports/<time>-synth.json` |
| Place and route | `request-par.json` | `build/syn/decimator_synth.v` | `reports/<time>-par.json` |
| STA, five corners | `request-sta.json` | `build/par/decimator.def` | `reports/<time>-sta.json` |
| DRC | `request-drc.json` | `build/par/decimator.gds` | `reports/<time>-drc.json` |
| LVS | `request-lvs.json` | `build/par/decimator.gds`, `.def`, `.v` | `reports/<time>-lvs.json` |
| ERC supply and antenna | `erc-supply.json` | `build/par/decimator.gds` | `reports/<time>-erc.json` |

Reports are named by the UTC time of the run and are append-only: a
re-run adds a file and never replaces one. The gates of the first section
are read from the reports as follows.

- Gate 1: `power.pdn == true` and `power.tapcell_master` in the P&R report.
- Gate 2: `status == "match"` **and** `power_connectivity.status ==
  "match"` in the LVS report. The exit code reflects only `status`.
- Gate 3: `erc_status`, `nets[].matched_islands` and the
  `erc.missing_tie` entries of `erc_coverage.checked` in the ERC report.

## Results of record (2026-12-26, `klt` `e26fc891`)

Reports are under `reports/`, stamped `20261226T183940Z` to
`20261226T202321Z`. The reports carry the input content hashes; the
routed GDS is `sha256:a66a13b2…a6fe8`, the DEF `e58c2585…d0a2` and the
as-built netlist `9a035d7f…afa6`.

**Synthesis.** 9,170 cells, 277,300.8 µm² of standard cells (0.277 mm²,
107,872 µm² sequential, 1,365 `dffq_1`), mapped at `tt_025C_3v30` with
the ratified 244.140625 ns period as ABC's delay target. ABC's
region-local estimate of the critical path is 32.75 ns. `structural` is
clean (no latch, loop or multi-driven net); the 54-entry sample memory
`sr` is lowered to registers, as the RTL intends.

**Place and route.** `target_stage: "route"` reached. Die 411,394 µm²
(0.411 mm², 641.4 µm square), core 393,025 µm², instance utilization
75.4 % after tap cells, clock tree and repair buffers, routed wire length
475,108 µm, `route_drc_violation_count` 0, `antenna_violation_count` 0,
global-route overflow 0, `timing_status: "constrained"`. Gate 1 holds:
the response's `power.pdn` is `true`, `global_connect` is `true`, the
tapcell master is `gf180mcu_fd_sc_mcu9t5v0__filltie` at the built-in
15 µm pitch with `gf180mcu_fd_sc_mcu9t5v0__endcap` end caps, and
`power.placed.status` is `complete` (2,709 tap cells, 248 end caps,
11,136 fillers; `SPECIALNETS` `VDD` and `VSS` each carry followpin
segments, stripes and vias). The response was assembled by
`--resume`: the first invocation was killed in the post-route SPEF
extraction after the route stage had committed, and the resume re-used
all four stage records (`resume.resumed_stages`).

**Area against spec row 2.10** (report, not a gate; the row is proposed
and covers modulator plus decimator). The routed digital block alone is
0.411 mm² of bounding box, 2.8 % above the 0.40 mm² whole-macro row and
above the 0.30–0.35 mm² DR-0003 placed estimate, because the synthesized
cell area is 0.277 mm² against DR-0003's 0.22 mm² planning figure.

**STA** (`request-sta.json`: the same routed DEF and its extracted
SPEF at every corner, clock tree propagated, period 244.140625 ns).
SPEF annotation is complete (8,880 of 8,880 design nets, no reader
warnings).

| Liberty corner | Worst setup slack | Worst hold slack | Setup / hold viol. | `fmax` | Clock latency |
|---|---:|---:|---:|---:|---:|
| `tt_025C_3v30` | 203.66 ns | −1.93 ns | 0 / 62 | 24.70 MHz | 1.89 ns |
| `ss_n40C_3v00` | 189.05 ns | −2.68 ns | 0 / 127 | 18.15 MHz | 2.57 ns |
| `ss_125C_3v00` | 163.63 ns | −3.68 ns | 0 / 128 | 12.42 MHz | 3.59 ns |
| `ff_n40C_3v60` | 220.62 ns | −1.17 ns | 0 / 62 | 42.52 MHz | 1.15 ns |
| `ff_125C_3v60` | 209.91 ns | −1.58 ns | 0 / 59 | 29.21 MHz | 1.56 ns |

The five timed Liberty corners span 3.00 V (`ss`) to 3.60 V (`ff`). The
`gf180mcu_fd_sc_mcu9t5v0` library lacks `ss` at 2.97 V for the setup bound
and `ff` at 3.63 V for the hold bound. Both supply limits in
[spec row 1.1](../spec/target-spec.md#1-operating-conditions) are outside this STA sweep.

Setup closes at every tested corner with at least 163 ns of margin, and the
worst register-to-register path is `fc[1]` → `acc[38]` (the FIR
accumulator). The hold violations are the block-boundary check, not an
internal path: the request sets input and output delays to 0 ns, the
tightest interface assumption, so the 17 output ports are timed rather
than unconstrained. With `din` assumed to change exactly at the clock
edge, its shortest path (`din` → one `aoi21_1` → `dffq_1` D, 0.19 ns)
loses to the clock tree's insertion delay. An external source holding
`din` and `rst` stable for at least 3.68 ns after the clock edge clears
every tested corner; the modulator's comparator, which drives `din`, has to
guarantee that. No clock constraint was relaxed. The in-flow sweep of the
P&R run, which times the inputs as unconstrained, reports setup 161.8 to
220.1 ns and hold 0.60 to 2.04 ns with zero violations at the same five
corners, and its own SPEF session agrees with the `tt` row (203.66 ns).

The earlier `20261226T195503Z-sta.json` is the same request without the
SPEF (wire capacitance from the LEF layers only, optimistic): setup
173.0 to 223.5 ns, the same boundary hold deficit at 0.97 to 3.05 ns,
clock latency 0.92 to 2.89 ns. The extracted parasitics add up to 9.4 ns
to the worst setup path and 0.7 ns to the clock latency.

**DRC.** `klt drc --deck gf180mcu`, curated engine (klt's own
Region-primitive deck, KLayout module 0.30.14, no standalone `klayout`
binary): `status: "clean"`, 0 violations, deck content hash
`sha256:1818c7d2…d415`. 82 rules checked on the 18 drawn layers; 54 are
inapplicable to the drawn layers and 736 DRM rules are unmodeled by the
curated engine (`coverage.unmodeled_rules`), so this is a clean run of
klt's deck, not of the foundry deck. The PDK-native `--engine klayout`
deck was not run.

**LVS.** `status: "match"`, `error_count` 0, and
`power_connectivity.status: "match"` over 23,056 instances with
`expected_nets` `VDD → VDD`, `VSS → VSS`, derivation corroborated across
43 instantiated masters. The five `mismatches[]` entries are warnings:
three device classes that the abstracted layout does not extract, the
pruned power-only cells (`endcap`, `filltie`, `fill_*`) and the 20
top-level pins anchored by name. Gate 2 holds. The abstract cells carry
`VDD`/`VSS` pins only; the well ties `VNW`/`VPW` are not in the compare.

**ERC.** `erc_status: "clean"`, antenna `status: "clean"`: VDD and VSS
each resolve to one electrical island, `erc.missing_tie` is checked for
the n-well (`NWM`, N+ tap) and the p-substrate (complement of `NWM`, P+
tap) with zero findings, and all 18,897 gate nets pass the gf180mcu
antenna ratios on `Metal1`–`Metal5` (worst ratio 132.6 on `Metal4`/`Metal5`).
Gate 3 holds. The recorded ERC spec hash includes the original `_comment`.
The rerun path in that comment was corrected after the run.

## Activity-based power (issue #73)

`power/run_power.py` reads the outputs of the place-and-route step under
`build/par/`, simulates the as-built netlist with a modulator bitstream
(`power/tb_power.v`), checks its output words against the bit-exact model and
reports OpenROAD/OpenSTA power from the VCD with the extracted wiring:

```
python3 flow/power/run_power.py --out flow/reports/<UTC>-power.json
```

It needs `iverilog`, `vvp`, `openroad` and `PDK_ROOT`. The result of record is
the `reports/<time>-power.md` with its `.json`; `reports/<time>-power-par.json`
is the place-and-route replay it was computed from. `klt sta` takes no VCD, so
the script calls OpenROAD directly
([klayout-tools #12032](https://github.com/2AMLogic/klayout-tools/issues/12032)).

The [current power record](reports/20261230T013300Z-power.md) gives preliminary
nominal channel totals of 5.313 mW for the −3 dBFS tone and 4.988 mW at zero
input, using extracted wiring and zero-delay digital activity. Both exceed
the proposed 3.5 mW budget. The record withdraws the earlier delay-annotated
result and revises the history clock-gating estimate. A [corrected SDF capture
with placement-estimated wiring](reports/20261230T013827Z-power-placement.md)
gives 5.276 mW digital for the tone. A corresponding SDF capture with the
original routed-GDS SPEF is pending.

Each invocation keeps its simulation and OpenROAD logs in its own directory
under `build/power/`. A single writer publishes complete JSON checkpoints to
the requested output name. Extracted rows require complete VCD and loaded
design-net parasitic coverage in the power session. With OpenROAD on `PATH` and
`PDK_ROOT` set, `python3 -IB flow/power/test_run_power.py` also runs the
one-flop integration test against the GF180 library and a 10 fF extracted load.

## Choices recorded

- **Utilization 70 %.** DR-0003 plans 65–75 %. The starter's 40 % would
  give a 0.73 mm² die for 0.277 mm² of cells; 70 % gives the 0.411 mm²
  die above. Three place-stage attempts at 60 %, 65 % and 70 % all ended
  with `DPL-0701` until the next item was applied; utilization was not
  the cause, so the value within the band was kept.
- **`library.dont_use` (and the same `constraints.dont_use` in
  synthesis).** The built-in `tapcell -distance 15` on this library
  leaves a 28 µm gap between tap cells, and `repair_design` picked
  `buf_20`, which is wider than the gap. The legalizer could not place it
  and the `place` stage failed. The eight masters wider than the gap
  (`buf_20`, `bufz_16`, `clkbuf_20`, `invz_12`, `invz_16`, `oai222_4`,
  `oai33_4`, `sdffrsnq_4`) are excluded in both requests, as klt
  documents (klayout-tools #10883). Synthesis never maps onto them; the
  netlist digest is the same with and without the exclusion.
- **Clock period 244.140625 ns**, the exact row 2.1 value, replacing the
  starter's rounded 244.14.
- **No `split_cuts`** on the PDN connect (first section).

## Friction met (filed at `2AMLogic/klayout-tools`)

- [`klt place-and-route`: `--resume` cannot skip or continue a killed
  `post_route_spef` pass](https://github.com/2AMLogic/klayout-tools/issues/11401).
  On this 0.64 mm block the pass spent 40 minutes in
  `klt extract --parasitics` after a 47-minute single-threaded route;
  the first invocation was killed there and `--resume` had to repeat the
  whole pass, because the request hash covers the field. Both are paid
  once more on a clean-checkout re-run.
- [Under `--format json` the tap-cell-gap pre-flight warning is missing
  from the failure](https://github.com/2AMLogic/klayout-tools/issues/11402).
  The three `DPL-0701` place failures above arrived without the hint that
  would have named the fix.
