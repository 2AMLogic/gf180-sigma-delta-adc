# gf180-sigma-delta-adc

A 3.3 V switched-capacitor second-order delta-sigma ADC and digital decimation filter on the [gf180mcu](https://github.com/google/gf180mcu-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — cocotb + Icarus and Yosys/OpenROAD on the digital side, xschem + ngspice
on the analog side.

It oversamples a differential analog sensor signal with a 3.3 V switched-capacitor second-order delta-sigma modulator and filters the 1-bit bitstream through a digital decimation filter (CIC4 ÷32, then a 53-tap FIR ÷4, selected in [DR-0003](spec/decision-records/0003-output-rate-and-decimator-selection.md)) to produce high-resolution 16-bit PCM conversion words.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above describe the whole converter, not its sub-blocks, and
     are only to be kept current: a sub-block's own netlist, simulation record or
     layout does not change them. They are a fixed-location summary a chip-level
     integrator reads without parsing the prose below, so the keys, their
     spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Sub-blocks designed, converter not integrated.** No layout of the complete
converter exists yet, nothing has been taped out, and nothing has been measured
on silicon.

- **Analog.** Transistor-level [netlists](design/netlist/) and
  [simulation records](sim/README.md) exist for the OTA, clock generator,
  comparator and switched-capacitor modulator. None of them has a layout.
  Qualification over the 45 PVT corners is still open
  ([#3](https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/3)), and the
  integrator swing recorded on the sine test tone exceeds the proposed limit
  (spec row 2.9).
- **Digital.** The decimator is routed on its own, and its layout is clean in
  `klt` DRC and ERC and matches in LVS ([results and coverage](flow/README.md)).
  Its die is 0.411 mm², which already exceeds the proposed 0.40 mm² for the
  whole macro. That decision is open in
  [#33](https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/33).

**Not being built yet:**
- **On-die bandgap voltage reference and low-noise reference buffer.** Clean `VREFP`/`VREFN` and `VCM` rails are supplied externally or from sibling [`gf180-bandgap`](https://github.com/2AMLogic/gf180-bandgap) and [`gf180-opamp`](https://github.com/2AMLogic/gf180-opamp).
- **Multi-channel input multiplexer or programmable-gain instrumentation front end.**

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using gf180mcu, not just this repo.

## Target specification (partially ratified)

Only the interface rows 2.1 (modulator clock), 2.11 (output word), 3.6 (1-bit
input encoding) and 3.8 (output format) of the
[target specification](spec/target-spec.md) are ratified. Of the values in this
table, that covers only `f_s = 4.096 MHz`. Everything else here is proposed.

| Parameter | Target | Stretch |
|---|---|---|
| Supply voltage (`VDD` / `VSS`) | 3.3 V ± 10% (`2.97–3.63 V`) across `-40 °C` to `125 °C` (`gf180mcuD` 3.3 V CMOS + MIM) | — |
| Modulator clock (`f_s`) & oversampling ratio (`OSR`) | `f_s = 4.096 MHz`, `OSR = 128` (`32 kS/s` output rate, `8 kHz` input bandwidth) | `OSR = 256` |
| Peak SNDR / ENOB (`f_in = 1 kHz`, `-3 dBFS` differential, `8 kHz` BW) | `SNDR >= 74 dB` (`ENOB >= 12.0 bits`) across PVT | `SNDR >= 84 dB` (`13.7 bits`) |
| Dynamic range (input-referred thermal + quantization noise in `8 kHz` BW) | `>= 78 dB` | `>= 86 dB` |
| Differential full-scale input range (`V_REFP - V_REFN = 2.0 V` around `VCM = 1.65 V`) | `±1.60 V` differential (`-2 dBFS` linear overload margin) | — |
| Total active power (analog modulator + digital CIC4 ÷32 + 53-tap FIR ÷4 decimator, `tt`, `27 °C`) | `<= 3.5 mW` | `<= 2.0 mW` |
| Macro area (modulator + routed digital decimator) | `<= 0.40 mm²` | `<= 0.25 mm²` |

Each remaining row is ratified by a merged PR that marks it. A separate EE
reviewer and a separate market reviewer, neither the author of the PR or of the
design, read centrally pinned instructions and record their reviews against the
PR's current head; the operator then ratifies, and the `2am/ratification`
status turns green. The review instructions are not stored in this repo, and a
new push to the PR starts the reviews over.

## Repo layout

```
design/        schematics (xschem)
flow/          synthesis + place-and-route (Yosys, OpenROAD)
layout/        physical verification (DRC/LVS) + its tooling; artifact locations set by the adopted flow
measurements/  silicon characterization (empty until tape-out)
rtl/           Verilog sources
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
verification/  cocotb testbenches
scripts/       the check script that CI and `npm test` run
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
