# Mixed-signal signoff baseline

**Below T1 · 3 of 22 T1 rows met.** The [pinned grader][pin] reports
`tier: null` for the [block manifest](block-manifest.json). Its
[JSON report](tier-report.json) grades the analog modulator (`sd_mod`)
and digital decimator (`decimator`) separately. All three passes are digital.
There is no integrated layout claim. [#94][release] tracks the release that
will include this baseline.

The [target specification][spec] is **partially RATIFIED**. Only 2.1, 2.11,
3.6 and 3.8 carry that mark. The manifest follows the spec's default of
`proposed` for all unmarked rows, including the four operating conditions
in §1. The offline check compares these statuses independently of the grader.

## What passed

| Item | Scope of the recorded result |
|---|---|
| 1 digital | [Synthesis](../flow/reports/20261226T183940Z-synth.json) succeeded. The offline check reproduces the combined input hash from both RTL files in the [synthesis request](../flow/request-synth.json). |
| 3 digital | [DRC](../flow/reports/20261226T195503Z-drc.json) found zero violations under the curated deck. The manifest lists its scope, seven layers without rules and 54 skipped rules. The deck leaves 736 rules unmodeled. |
| 4 digital | [LVS](../flow/reports/20261226T195503Z-lvs.json) matched signals and VDD/VSS pins. Warnings cover unextracted BJT, NFET and PFET classes, pruned power-only cells and 20 pins matched by name. Well ties were outside this compare. |

The GDS, DEF and gate-level netlists live in ignored `flow/build/`. Items 3
and 4 say `input_verified: null`. The grader read matching GDS hashes from
the reports without re-hashing a committed layout. The LVS reference is
also unavailable. See [flow results and coverage][flow] for the run details.

## Remaining T1 work

The grader returns `no_evidence` for 17 rows. The other two reasons appear
in the table. An uncited row can have partial work in the tree.

| Item | What would close it |
|---|---|
| 1 analog | Attest the [schematics and derived netlists](../design/) with a passing regeneration check. |
| 2 analog | Commit the modulator layout with generation instructions or provenance and attest its stream. Integration is a prerequisite for [#94][release]. |
| 2 digital | Resolve the area budget in [#33][area], then commit and attest the reproducible routed stream. |
| 3 analog | Run DRC on the modulator layout, resolve violations and disclose deck coverage. |
| 4 analog | Match the extracted modulator against its schematic netlist with LVS and disclose warnings. |
| 5 analog | Ratify the remaining targets and report per-row corner results across the 45 PVT points, including swing and spectra [#3][analog]. |
| 5 digital | `check_failed` — [STA](../flow/reports/20261226T202321Z-sta.json) failed boundary hold at all five corners (worst −3.68 ns). Close hold, show passing setup and hold, and record bit-exact functional results against ratified requirements [#24][digital]. |
| 6 analog | Supply seeded Monte Carlo yield evidence with a negative control for matching, including row 2.7 [#3][analog]. |
| 6 digital | Partition the ratified spec rows and document why no digital row is statistical, or supply yield evidence for any that are. |
| 7 analog | Repeat the spec suite on extracted parasitics with the routed decimator in place and switching, and report schematic-to-extracted deltas. |
| 7 digital | Run the functional suite on the post-route gate netlist with SDF timing and commit the annotated verification report. |
| 8 analog | Aggregate per-row characterization across conditions and link each result to its record [#3][analog]. |
| 8 digital | Aggregate functional, Fmax, area and power results by corner, including circuit-driven qualification [#24][digital] and the area decision [#33][area]. |
| 9 analog | Attest the analog benches with cold-start commands, pinned PDK and tool versions. |
| 9 digital | Attest the [decimator benches](../verification/decimator/) and their cold-start runs with pinned dependencies. |
| 10 analog | Attest the README, spec, license, analog reproduction instructions and CI checks. |
| 10 digital | Attest the corresponding digital documentation, license and CI checks for the RTL and flow. |
| 11 analog | Provide supply ERC showing connected rails and checked ties, plus LVS pairing each supply to its reference net. |
| 11 digital | `stale_evidence` — rerun supply ERC with the current spec and cite it alongside matching power-aware LVS and the routed PDN report. |

For 11 digital, the [ERC report](../flow/reports/20261226T195503Z-erc.json)
recorded a clean run against supply spec `31f39b27…`. Commit `e4ba9f1` corrected
the rerun path in the `_comment` of [that file](../flow/erc-supply.json),
changing its hash to `e92b6b5c…`. The [route](../flow/reports/20261226T202115Z-par.json)
and LVS reports alone cannot satisfy this item.

## Check and regenerate

From the repository root, run the same offline check and negative controls
as [CI](../scripts/check.sh). These need only Python's standard library.

```sh
python3 -IB signoff/run_signoff.py --check
python3 -IB signoff/test_signoff.py
```

A citation's `content_hash` identifies the input consumed by the run.
[Freshness pins](freshness.json) also cover the bytes of each report,
including every part of item 11, the manifest, the spec, the RTL sources
and the grader output. The check follows the [SAR ADC runner][sar] and
[modexp spec check][modexp]. It detects changes without rerunning the grader.

After reviewing any input changes, regenerate the report and pins with
`uvx` at the revision in [layout/toolchain.json][pin]. Update the verdict
and table above if the results change. To verify the report independently,
run the second command with `jq` installed. If the default uv tool
directory is read-only, first run `export UV_TOOL_DIR="$PWD/.klt/uv-tools"`.

```sh
python3 -IB signoff/run_signoff.py --regen
uvx --from "$(jq -r .klt_install layout/toolchain.json)" klt signoff \
  --manifest signoff/block-manifest.json --check signoff/tier-report.json --format json
```

Grading exits 3 for a below-T1 verdict, which the runner accepts. The
independent `--check` should exit 0 with `status: match` even below T1.
Neither command runs a design flow or changes the evidence in `flow/reports/`.

[pin]: ../layout/toolchain.json
[spec]: ../spec/target-spec.md
[flow]: ../flow/README.md
[analog]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/3
[digital]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/24
[area]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/33
[release]: https://github.com/2AMLogic/gf180-sigma-delta-adc/issues/94
[sar]: https://github.com/2AMLogic/gf180-sar-adc/blob/main/signoff/run_signoff.py
[modexp]: https://github.com/2AMLogic/gf180-modexp/blob/main/signoff/check_signoff.py
