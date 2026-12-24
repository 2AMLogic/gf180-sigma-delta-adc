# spec

Target specification and decision records. A change to a spec row or bound
goes through a decision record with EE and market review, and is ratified
only when its pull request is merged (`CLAUDE.md` § ratification).

- [`target-spec.md`](target-spec.md) — the converter's single target table,
  **partially RATIFIED** (issue #1; rows 2.1, 2.2, 2.11, 3.6 and 3.8 only, all
  others proposed): operating conditions, converter targets and the digital
  decimation filter rows, with README parity and sources.
- `decision-records/` — one file per decision,
  `NNNN-<slug>.md` (Status / Context / Decision / Alternatives considered /
  Consequences):
  - [`0001-modulator-coefficients-and-ktc-budget.md`](decision-records/0001-modulator-coefficients-and-ktc-budget.md)
    (**proposed**, issue #1): loop coefficients, the 70 % integrator swing
    rule and its behavioral result, the `kT/C` floor on the gf180mcu MIM
    capacitor, and the in-band noise budget behind the dynamic-range row.
  - [`0002-decimator-architecture.md`](decision-records/0002-decimator-architecture.md)
    (**proposed**, issue #1): the evaluated filters at a total ratio of 256,
    their passband, stopband and folded-noise results, the 1-bit encoding
    and the architecture selection still due in #1.
