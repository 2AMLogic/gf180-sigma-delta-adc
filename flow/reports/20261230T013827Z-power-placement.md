# Nominal tone power with corrected SDF and placement-estimated wiring

**Preliminary.** The as-built decimator consumed **5.276 mW** in the corrected
nominal delay simulation with placement-estimated wiring. Adding 2.144904 mW
for the −3 dBFS analog tone gives **7.421 mW** for one channel. This
measurement supersedes the interpretation of the earlier 5.278 mW SDF result
for contributor ranking and clock-gating calculations under this wiring model.
The delay-annotated result with the original routed-GDS SPEF remains pending.
[Capture data](20261230T013827Z-power-placement.json) ·
[Extracted zero-delay results and analog sources](20261230T013300Z-power.md)

| Nominal −3 dBFS tone | Power (mW) |
|---|---:|
| Clock tree | 0.8684 |
| History flops | 1.3506 |
| History hold/shift logic | 0.1989 |
| Other flops | 0.3675 |
| Other combinational logic | 2.4909 |
| Physical cells | 0.000064 |
| **Digital total** | **5.2764** |

Internal power is 3.3225 mW, switching is 1.9532 mW and leakage is
0.000738 mW. Arithmetic, history read multiplexers and other combinational
logic form the largest group at 2.491 mW. History flops plus their clock-tree
share consume 1.979 mW.

The settled zero-input, zero-delay capture with the same wiring gives
1.3029 mW of history internal power and zero Q switching. Using that
clock-only baseline, the weighted dynamic clock-tree share of 0.6284 mW
and the gate-cost assumptions in the correction record gives **1.807–2.006 mW
saved**. Estimated gated power is **3.271–3.470 mW digital** and
**5.416–5.615 mW including analog**. Both ends exceed the proposed 3.5 mW
channel budget.

## Timing and activity evidence

- The reproduced synthesized netlist and post-CTS Verilog export match the
  recorded synthesized and as-built netlist SHA-256 values, respectively.
  The physical input was the committed flow's post-CTS DEF. OpenROAD used
  Metal2 wire RC and placement distances for both SDF and power at
  `tt_025C_3v30`. This estimate omits detailed-route geometry and filler
  placement. The [first replay report](20261230T003323Z-power-par.json)
  records the separately extracted layout.
- OpenSTA wrote typical delays and Icarus selected them. On the root clock
  buffer `clkbuf_0_clk`, the VCD shows 598 ps from I to Z on a rising edge
  and 463 ps on a falling edge. Both equal the SDF values. Icarus rejected
  3,614 of 54,828 cell paths and 16 interconnect annotations. Unmatched cell
  paths retain their Verilog model delays.
- The ideal-loop bitstreams match the earlier stimulus hashes. Each run
  matched all 48 output strobes and words, including 32 in the 4,096-clock
  capture after 2,048 warmup clocks. OpenSTA annotated 30,646 VCD pins with
  zero unannotated pins in each power session.

To reproduce these two rows, stage the canonical replay's synthesized
netlist, as-built netlist and GDS under `flow/build/` in a fresh checkout.
Use its `decimator.cts.def` as `flow/build/par/decimator.def` in that
checkout. Run the standard power entry point with `--parasitics
placement-estimate --sdf-corners tt_025C_3v30 --out <new-file>`. The
zero-input zero-delay row supplies the gating baseline and the nominal
tone SDF row supplies the digital result above.
