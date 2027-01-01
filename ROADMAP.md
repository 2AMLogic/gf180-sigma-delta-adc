# Roadmap

Status as of 2027-01-01, `main` @ [`b68ad57`](https://github.com/2AMLogic/gf180-sigma-delta-adc/commit/b68ad577fc5796123c4f2de495a74f10ba304ba4).

The next decisions for the 3.3 V gf180mcu delta-sigma ADC are which analog
measurements to pursue and how to fit the digital decimator alongside the
modulator. [Block overview](README.md) · [#3][analog] · [#33][area]

This file orders the work. The [target specification](spec/target-spec.md)
defines the rows and their ratification status. The [work plan](WORK_PLAN.md)
is a tracker snapshot. Keep results in the append-only records and report
klayout-tools gaps upstream as described in the [project instructions](CLAUDE.md).

## Where it stands

- **Whole converter.** The README reports design stage `spec` and area
  `not yet measured`. The analog netlists include the OTA, clock generator,
  comparator and switched-capacitor modulator. Transistor-level runs on the
  reference modulator show integrator swing outside proposed row 2.9. The
  three-anchor PCM spectra use ideal clock phases. Qualification of the
  reference circuit across 45 PVT corners remains open. [README status](README.md#status) · [netlists](design/netlist/) · [swing record](sim/modulator/records/20261229-234235-fefcb70-ref_swing_tone.md) · [PCM record](sim/modulator/records/20261227-164734-9aa318b-pcm_capture.md) · [#3][analog]
- **Specification and RTL.** Rows 2.1, 2.11, 3.6 and 3.8 are ratified. The
  32 kS/s rate and decimator rows 2.2, 2.3, 3.1–3.5 and 3.7 are proposed.
  The pinned RTL implements
  the DR-0003 chain (CIC4 ÷32, then a 53-tap FIR ÷4). CI runs the reuse check,
  behavioral tests and cocotb/Icarus regressions. [Spec](spec/target-spec.md) · [DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md) · [RTL verification](verification/decimator/README.md) · [reuse lock](reuse.lock.json) · [CI workflow](.github/workflows/ci.yml) · [check script](scripts/check.sh)
- **Digital layout.** The place-and-route request names `decimator` as its
  top level. Its routed die occupies 411,394 µm², already above the proposed
  whole-macro area in row 2.10. The flow records timing, DRC, LVS, ERC and
  power for this block. Its klayout-tools pin at `e26fc891` requires
  `synthesize`, `place-and-route`, `sta`, `drc`, `lvs` and `erc`.
  [Routing request](flow/request-par.json) · [route report](flow/reports/20261226T202115Z-par.json) · [flow results and coverage](flow/README.md) · [toolchain pin](layout/toolchain.json)

## Now

1. **Set the scope of analog qualification** ([#3][analog], `loom:operator`).
   At the fast, −40 °C, 3.63 V corner, both half-level DC drives (±0.8 V)
   stayed within the swing limit for 2,048 clocks. A passing verdict needs
   16,384 clocks. Coherent spectra from `sd_mod` with its transistor clock
   generator are also outstanding. Decide whether to narrow the criteria,
   move them to a follow-up after the circuit choice, or fund longer captures.
   DR-0004 records the swing options tried and remains proposed.
   [DC results](sim/README.md#row-29-grade-over-the-grid) · [DR-0004](spec/decision-records/0004-integrator-swing-options.md) · [operator decision request](https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/3#issuecomment-8212364008)
2. **Decide the area budget** ([#33][area], `loom:operator`). This decision
   can proceed alongside #3. Choose a smaller digital implementation with room
   for the modulator, a revision to proposed row 2.10, or both. Record the
   choice before rerouting or changing the specification. [Area comparison](flow/README.md) · [ratification procedure](CLAUDE.md)

## Next

- **While the decisions are pending, review the simulation tooling proposals.**
  [#93][coverage] would have the recorder build the coverage grid from the
  grading request it already checked. [#97][misses] would count swing misses
  from one scan of the completed records per drive. Both await review as
  `loom:hermit` proposals. [#89][capture] needs an operator ruling on retiring
  the supported one-job PCM capture path. The recorded spectra used two jobs.
  [Recorder](sim/record_subblocks.py) · [swing grader](sim/analysis/reduced_deck_bound.py) · [capture record](sim/modulator/records/20261227-164734-9aa318b-pcm_capture.md)
- **Qualify the decimator on circuit data** ([#24][qualification]). Agree with
  #3 on the blocker captures, non-ideal bitstreams and first settled input
  edge it will supply. Use those inputs to grade alias rejection (row 3.4),
  folded noise (3.5) and reset-to-valid timing (3.7).
  [Existing RTL results and pending checks](verification/decimator/README.md)
- **Prepare the first tagged release** ([#94][release]). First integrate the
  modulator and routed decimator and commit a top-level layout that passes DRC
  and LVS. Drawing that layout needs its own work item. Once the shared
  packer is available, use it to publish the layout, renders and signoff
  files. Mark the release as a pre-release if any Bronze (T1) items remain
  unmet. [Release prerequisites][release] · [shared packer][packer]

## Blocked and waiting

| Issue | What allows work to proceed |
|---|---|
| [#3][analog] · `loom:operator` | An operator decision on the two remaining measurements and the simulation time or follow-up needed. |
| [#33][area] · `loom:operator` | An operator choice of digital area reduction, a spec revision, or both. |
| [#89][capture] · `loom:hermit` | An operator ruling on withdrawing the one-job capture interface. |
| [#24][qualification] · `loom:blocked` | Circuit-derived streams and settling information from [#3][analog]. |
| [#94][release] · `loom:blocked` | Both [2AMLogic/klayout-tools#12407][packer] and a committed DRC-clean, LVS-matched layout of the complete ADC. |

## Later

With the integrated layout, verify the extracted circuit at the anchors in
the [target specification](spec/target-spec.md). Silicon characterization
follows a tape-out. [Design-stage ladder](README.md#status) · [measurements](measurements/README.md)

## Not planned

The README places the bandgap reference, reference buffer, input multiplexer
and programmable-gain front end outside the present block. [Block scope](README.md#status)

## Open direction questions

- Who will take on analog layout, top-level integration and extracted
  verification? The release issue consumes the signed-off layout. [#94][release]
- Which follow-up will align the README’s draft table and its “16 kS/s” and
  “sinc³” descriptions with the selected chain? [README](README.md) · [spec reconciliation](spec/target-spec.md#5-readme-parity)
- Does the project extend through tape-out and silicon characterization, or
  stop at extracted verification? [Stage ladder](README.md#status) · [measurement scope](measurements/README.md)

[analog]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/3
[qualification]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/24
[area]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/33
[capture]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/89
[coverage]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/93
[release]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/94
[misses]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/97
[packer]: https://github.com/2AMLogic/klayout-tools/issues/12407
