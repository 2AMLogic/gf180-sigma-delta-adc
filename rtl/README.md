# rtl

Verilog sources.

- `decimator.v` — the 32 kS/s decimation filter of DR-0003 (CIC order 4, R = 32;
  53-tap FIR ÷ 4), retargeted from [`sky130-sigma-delta-adc`](../REUSE.md) at
  `6185d49a`; every upstream-to-local change is listed in
  [`reuse.lock.json`](../reuse.lock.json) and checked by
  `python3 -I scripts/reuse-check.py`.
- `decimator_coef.v` — generated from the DR-0003 tap integers by
  `verification/decimator/gen_coef.py`; do not edit by hand.

Verification, schedule, arithmetic sizing and the recorded results:
[`verification/decimator/`](../verification/decimator/README.md). Top-level
name for the physical flow (#4): `decimator`, ports `clk`, `rst`, `din`,
`dout[15:0]`, `dout_valid`.
