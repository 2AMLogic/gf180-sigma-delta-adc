# sim

Testbenches and PVT corner results (ngspice). harness/ carries the generic sim-harness-core scaffold (see harness/README.md); analog testbenches and results are empty until there is something to simulate.

behavioral/ holds the behavioral model of the ideal modulator loop and its records (see behavioral/README.md): `python3 -I sim/behavioral/modulator_check.py` gates the integrator swing and the ideal in-band SQNR behind the proposed spec, standard library only, no SPICE.
