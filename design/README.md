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

Not drawn yet: the integrator and modulator top level (the settling bench in
`sim/ota` assembles one integrator from these cells) and the DAC switching
logic.

`netlist/` holds the committed netlists. Regenerate, or check for drift, from
the repository root (add `--check` to check):

```
klt netlist design/<cell>.sch -o design/netlist/<cell>.spice \
    --rcfile design/xschemrc --block --relative-paths --canonical-wrap \
    --pdk gf180mcuD
```
