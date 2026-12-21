# Roadmap

This repository is an open-source canary block: a 3.3 V switched-capacitor
second-order delta-sigma ADC and its digital decimation filter on the gf180mcu
open PDK, designed and verified by AI agents with the open-source flow and
[klayout-tools](https://github.com/2AMLogic/klayout-tools)
([`README.md`](README.md), [`CLAUDE.md`](CLAUDE.md)). It is driving toward a
ratified target specification and then recorded evidence, one rung at a time,
up the README's design-stage ladder: `spec`, `schematic-sim`,
`layout-DRC-LVS-clean`, `extracted-verified`, `silicon`. Its second job is the
friction protocol: every klayout-tools gap met on the way is filed against the
tool, generically ([`CLAUDE.md`](CLAUDE.md)).

Status as of 2026-12-21, `main` @ `771849e`. This file orders the work. It is
not evidence and it sets no targets: the targets are the README's draft table
until [`spec/`](spec/README.md) holds a ratified specification, and results of
record are the append-only records under `sim/`, `verification/`, `flow/` and
`layout/`. `WORK_PLAN.md` is a generated snapshot of the tracker, not direction.

## Where it stands

- **Design stage: `spec`. Area: not yet measured** ([`README.md`](README.md)
  § Status). Nothing is designed, taped out or measured.
- **The target specification is a draft.** The README table (supply, clock and
  oversampling ratio, SNDR/ENOB, dynamic range, input range, power, area) is
  marked "DRAFT, engineering to ratify". [`spec/`](spec/README.md),
  [`design/`](design/README.md), [`rtl/`](rtl/README.md),
  [`verification/`](verification/README.md) and
  [`measurements/`](measurements/README.md) hold only their README on `main`.
- **What is on `main`:** the generic simulation harness
  ([`sim/harness/`](sim/harness/README.md)), the structural power-delivery
  gates for the digital flow ([`flow/README.md`](flow/README.md)), a starter
  place-and-route request with a placeholder top-level name
  ([`flow/request-par.json`](flow/request-par.json)) and a bootstrap klt pin
  that requires only `drc` ([`layout/toolchain.json`](layout/toolchain.json)).
- **Decimator CI is pending (#2).** [CodeQL's Python analysis](https://github.com/2AMLogic/gf180-sigma-delta-adc/actions/runs/50761536954/job/156641888651)
  passed on `771849e`. That commit has no checked-in `.github/workflows/`.
  Issue #2 calls for CI to run the reuse check and the cocotb decimator tests.
- **The specification work is in an open, unmerged pull request, #5.** It is
  not on `main` and nothing in it is ratified. As its own description reports:
  all rows remain proposed; the modulator coefficients and `kT/C` budget have
  behavioral (ideal-loop, no SPICE, no RTL) evidence; and every decimator
  candidate evaluated so far has been rejected or withdrawn against the
  proposed response and folded-noise rows, so the decimator architecture is
  still open in #1.

## Now

1. **Select a decimator architecture that meets the proposed rows, and bring
   the target specification to ratification** (#1, `loom:very-important`;
   PR #5, `loom:changes-requested` and holding an operator decision). Per #5,
   a replacement needs a conservative bound on folded noise across the
   admitted DC levels, input/DAC gains and loop ratios, then throughput,
   startup, power and area estimates and an updated reuse plan. Open the spec
   PR with `Status: proposed`. Before requesting review, push `Status: RATIFIED`
   for the full spec or mark only the rows proposed for partial ratification.
   An EE reviewer and a separate market reviewer review that commit. Neither
   may have authored the PR or the design. The operator then ratifies the
   reviewed commit. Merge it once `2am/ratification` is green. A new push
   requires fresh reviews before operator ratification ([`CLAUDE.md`](CLAUDE.md)).

## Next

In dependency order, as the tracker records it. All three are parked
(`loom:blocked`) today; see the next section.

2. **Pin the reused decimator RTL and verify it in cocotb + Icarus** (#2):
   a hash lock and `REUSE.md` for the files taken from
   [`sky130-sigma-delta-adc`](https://github.com/2AMLogic/sky130-sigma-delta-adc),
   a reuse check, bit-true and FFT SNDR tests against the spec's rows, results
   recorded as "simulated RTL, no timing", and a CI job to run them.
3. **Design the analog half across the 45 PVT corners** (#3): gf180mcuD 3.3 V
   OTA, non-overlapping clock generator, comparator and the second-order
   switched-capacitor modulator, holding the `<= 70%` OTA output-swing rule up
   to `-2 dBFS` and budgeting or simulating thermal noise explicitly
   ([`CLAUDE.md`](CLAUDE.md)). This is the work that moves the design stage to
   `schematic-sim`.
4. **Take the pinned decimator through synthesis, place-and-route, STA and
   signoff** (#4): `power.pdn == true`, gate-level LVS with
   `power_connectivity.status == "match"`, one ERC island per supply, DRC
   clean ([`flow/README.md`](flow/README.md)), with the klt pin extended to
   every command the flow calls.

## Later

The README's stage ladder and layout name these, but no issue covers them yet:

- Analog layout and a DRC-clean, LVS-matched macro of modulator plus routed
  decimator, which is what allows the README's "Area (measured, post-layout)"
  field to be filled in and the stage to read `layout-DRC-LVS-clean`.
- Extracted verification against the ratified rows (`extracted-verified`).
- Silicon characterization: [`measurements/`](measurements/README.md) is
  "empty until tape-out".
- Re-pointing the README target table at `spec/target-spec.md` once that file
  is on `main`; PR #5 notes this as a follow-up and leaves the README unedited.

## Blocked and waiting

| Item | Waiting on |
|---|---|
| PR #5 (`loom:operator`) | The operator decision posted in #5: seek partial ratification of six interface rows now, or keep every row proposed until a passing decimator is selected. |
| #2 | #1: which filter to port is a spec choice. The curator found the source decimator is a CIC-plus-FIR chain, not the `sinc³` the README and `CLAUDE.md` name, so the RTL cannot be pinned before the decimator rows are settled. |
| #3 | #1 (parked by the curator on the specification). |
| #4 | #2: it consumes the pinned RTL and the top-level name #2 fixes. |

A settlement recorded on #1 on 2026-12-21 permits feasibility work in #2 and
#3 to start against the proposed interface, with rework accepted as the risk.
#1 states that this option was auto-selected and is not an operator ruling,
and #2 and #3 still carry `loom:blocked`.

## Not planned

Only what the repository already rules out:

- An on-die bandgap voltage reference and low-noise reference buffer.
  `VREFP`/`VREFN` and `VCM` are supplied externally or from the sibling
  [`gf180-bandgap`](https://github.com/2AMLogic/gf180-bandgap) and
  [`gf180-opamp`](https://github.com/2AMLogic/gf180-opamp)
  ([`README.md`](README.md) § "Not being built yet").
- A multi-channel input multiplexer or programmable-gain instrumentation
  front end (same section).
- Relaxing a ratified spec row to make a result pass, or deleting a recorded
  result; a result is superseded only by a later record that says why
  ([`CLAUDE.md`](CLAUDE.md)).
- Design-specific detail in klayout-tools issues; a tool gap is described
  generically ([`CLAUDE.md`](CLAUDE.md)).

## Open direction questions

1. The settlement on #1 that lets feasibility work in #2 and #3 start against
   the proposed interface was auto-selected, not an operator ruling. Does the
   operator confirm it, and should `loom:blocked` then come off #2 and #3?
2. PR #5 reports a placed digital area estimate of 0.46-0.53 mm² for the
   withdrawn decimator candidate, above the README's `<= 0.40 mm²` target for
   the whole macro. If no decimator that meets the proposed folded-noise row
   fits the area target, which gives way: the area row, the folded-noise row,
   or the 16 kS/s / 8 kHz interface?
3. The README and `CLAUDE.md` both describe a `sinc³` decimation filter.
   The README gives `OSR = 128`. #2 and PR #5 find the source filter is CIC
   plus FIR and the decimation ratio the 16 kS/s output needs is 256. Should
   the README and `CLAUDE.md` wording be corrected when the specification is
   ratified, and under which issue?
4. No issue covers analog layout, modulator-plus-decimator integration or
   extracted verification. Should these be opened now as blocked placeholders,
   or only once #3 and #4 have produced evidence?
5. The stage ladder ends at `silicon` and `measurements/` waits on a tape-out,
   but the repository records no tape-out plan. Is silicon in scope for this
   canary, or does it stop at `extracted-verified`?
