# design

xschem schematics of the analog half, on `gf180mcuD` 3.3 V devices and
M4-M5 MIM capacitors. All sizing is pre-layout and nothing here is ratified
by being drawn.

| Cell | Contents |
|---|---|
| `sd_clkgen` | non-overlapping generator: `phi1`, `phi1d`, `phi2`, `phi2d` and complements (`sd_delay`, `sd_nor2`, `sd_inv*`) |
| `sd_comparator` | StrongARM latch, isolation inverters, NOR SR latch; `q = 1` means `inp > inn` |
| `sd_ota` | fully differential folded-cascode OTA, NMOS input, 20 uA external bias current |
| `sd_cmfb` | switched-capacitor CMFB, 200 fF sense and 50 fF refresh capacitors per side |
| `sd_tg` | transmission-gate switch |
| `sd_dac` | DAC reference selection: `q = 1` (`y = +1`) puts `V_REFN` on the p side and `V_REFP` on the n side (spec row 3.6) |
| `sd_mod` | modulator top level: two delaying integrators (samplers 1 pF into 16 pF; 6 and 1 units of 0.125 pF into 64), comparator clocked on `phi1`, clock generator, per-integrator reset switches |

`sd_mod` uses two 20 uA bias inputs, one per OTA. Its netlist carries its own
copy of every cell, so include it alone.

`netlist/` holds the committed netlists. Regenerate, or check for drift, from
the repository root (add `--check` to check):

```
klt netlist design/<cell>.sch -o design/netlist/<cell>.spice \
    --rcfile design/xschemrc --block --relative-paths --canonical-wrap \
    --pdk gf180mcuD
```
