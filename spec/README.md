# spec

Target specification and decision records. A change to a spec row or bound
goes through a decision record with EE and market review, and is ratified
only when its pull request is merged (`CLAUDE.md` § ratification).

- [`target-spec.md`](target-spec.md) — the converter's single target table,
  **partially RATIFIED** (issue #1; rows 2.1, 2.11, 3.6 and 3.8 only, all
  others proposed): operating conditions, converter targets and the digital
  decimation filter rows, with README parity and sources. Rows 2.2, 2.3 and
  3.1–3.5, 3.7 carry the 32 kS/s decimator selection of DR-0003.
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
    for the withdrawn 16 kS/s candidates; its selection content is
    superseded by DR-0003.
  - [`0003-output-rate-and-decimator-selection.md`](decision-records/0003-output-rate-and-decimator-selection.md)
    (**proposed**, issue #1): the 32 kS/s output rate (`f_out = 4·f_B`),
    the selected CIC4 `R = 32` plus 53-tap FIR ÷ 4 chain, the folding rows
    graded on 2,129 exact DC orbits, the schedule, start-up and planning cost.
