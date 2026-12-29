# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. The `_Generated:` stamp at the top of the generated region dates the snapshot; `git log -1 -- WORK_PLAN.md` finds the merge that wrote it.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

<!-- guide:plan-body:start -->
_Generated: 2026-12-29T01:29:16Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#3**: Design gf180mcuD 3.3 V OTA, non-overlapping clock generator, comparator, and 2nd-order SC modulator across 45 PVT corners

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#3**: Design gf180mcuD 3.3 V OTA, non-overlapping clock generator, comparator, and 2nd-order SC modulator across 45 PVT corners

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

_None._

## Proposed

Issues carrying `loom:curated`.

- **#3**: Design gf180mcuD 3.3 V OTA, non-overlapping clock generator, comparator, and 2nd-order SC modulator across 45 PVT corners *(curated)*

## Proposed (Architect / Hermit)

- **#28**: Remove the unused per-edge MAC iterator from the decimator model *(hermit)* *(held)*
- **#34**: Remove the test-only swing waveform adapter and exercise the recorder measurements *(hermit)* *(held)*
- **#58**: Share PCM capture endpoint clock counts between the generator and recorder *(hermit)*
- **#59**: Retire the raw-waveform PCM probe reader *(hermit)*
- **#60**: Reuse clock-phase intervals across deadtime and on-time measurements *(hermit)*
- **#64**: Remove discarded strobe interpolations from the modulator equivalence evaluator *(hermit)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 0 |
| Important | 1 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 1 |
| Held, no other bucket | 3 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 0 |
| Curated | 1 |
| Architect / Hermit proposals | 6 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
