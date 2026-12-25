# gf180-sigma-delta-adc

A 3.3 V switched-capacitor second-order delta-sigma ADC and digital decimation filter on the [gf180mcu](https://github.com/google/gf180mcu-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — cocotb + Icarus and Yosys/OpenROAD on the digital side, xschem + ngspice
on the analog side.

It oversamples a differential analog sensor signal with a 3.3 V switched-capacitor second-order delta-sigma modulator and filters the 1-bit bitstream through a digital `sinc³` decimation filter to produce high-resolution 16-bit PCM conversion words.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Just opened, specification phase.** Nothing is designed yet, nothing has been
taped out, and nothing has been measured.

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

## Target specification (DRAFT — engineering to ratify, see issue #1)

| Parameter | Target | Stretch |
|---|---|---|
| Supply voltage (`VDD` / `VSS`) | 3.3 V ± 10% (`2.97–3.63 V`) across `-40 °C` to `125 °C` (`gf180mcuD` 3.3 V CMOS + MIM) | — |
| Modulator clock (`f_s`) & oversampling ratio (`OSR`) | `f_s = 4.096 MHz`, `OSR = 128` (`16 kS/s` Nyquist output rate, `8 kHz` input bandwidth) | `OSR = 256` |
| Peak SNDR / ENOB (`f_in = 1 kHz`, `-3 dBFS` differential, `8 kHz` BW) | `SNDR >= 74 dB` (`ENOB >= 12.0 bits`) across PVT | `SNDR >= 84 dB` (`13.7 bits`) |
| Dynamic range (input-referred thermal + quantization noise in `8 kHz` BW) | `>= 78 dB` | `>= 86 dB` |
| Differential full-scale input range (`V_REFP - V_REFN = 2.0 V` around `VCM = 1.65 V`) | `±1.60 V` differential (`-2 dBFS` linear overload margin) | — |
| Total active power (analog modulator + digital `sinc³` decimator, `tt`, `27 °C`) | `<= 3.5 mW` | `<= 2.0 mW` |
| Macro area (modulator + routed digital decimator) | `<= 0.40 mm²` | `<= 0.25 mm²` |

Issue #1 takes this target spec through review. A separate EE reviewer and a
separate market reviewer, neither the author of the PR or of the design, read centrally pinned
instructions and record their reviews against the PR's current head; the
operator then ratifies, and the `2am/ratification` status turns green. The
review instructions are not stored in this repo, and a new push to the PR
starts the reviews over.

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
