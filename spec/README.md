# spec

Target specification and decision records. A change to a spec row or bound
goes through a decision record with EE and market review, and is ratified
only when its pull request is merged (`CLAUDE.md` § ratification).

- [`target-spec.md`](target-spec.md) — the converter's single target table,
  **proposed** (issue #1): operating conditions, converter targets and the
  digital decimation filter rows, with README parity and sources.
- `decision-records/` — one file per decision,
  `NNNN-<slug>.md` (Status / Context / Decision / Alternatives considered /
  Consequences):
  - [`0001-modulator-coefficients-and-ktc-budget.md`](decision-records/0001-modulator-coefficients-and-ktc-budget.md)
    (**proposed**, issue #1): loop coefficients, the 70 % integrator swing
    rule and its behavioral result, the `kT/C` floor on the gf180mcu MIM
    capacitor, and the in-band noise budget behind the dynamic-range row.
  - [`0002-decimator-architecture.md`](decision-records/0002-decimator-architecture.md)
    (**proposed**, issue #1): the CIC-plus-FIR decimation chain retargeted to
    a total ratio of 256, its passband, stopband and folded-noise rows, the
    1-bit encoding, timing and reset behavior.
