v {xschem version=3.4.7 file_version=1.2
* fully differential folded-cascode OTA (NMOS input) with its bias branches; CMFB input vcmfb steers half of the NMOS sinks
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=inp}
C {devices/ipin.sym} -300 -560 0 0 {name=P2 lab=inn}
C {devices/ipin.sym} -300 -520 0 0 {name=P3 lab=vcmfb}
C {devices/ipin.sym} -300 -480 0 0 {name=P4 lab=ibias}
C {devices/opin.sym} -300 -440 0 0 {name=P5 lab=outp}
C {devices/opin.sym} -300 -400 0 0 {name=P6 lab=outn}
C {devices/iopin.sym} -300 -360 0 0 {name=P7 lab=vdd}
C {devices/iopin.sym} -300 -320 0 0 {name=P8 lab=vss}
C {symbols/nfet_03v3.sym} 0 0 0 0 {name=MB1
L=1.0u
W=4u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l1 lab=ibias}
C {devices/lab_pin.sym} 20 30 0 0 {name=l2 lab=vss}
C {devices/lab_pin.sym} -20 0 0 0 {name=l3 lab=ibias}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=vss}
C {symbols/nfet_03v3.sym} 260 0 0 0 {name=MB2
L=1.0u
W=4u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 -30 0 0 {name=l5 lab=vbp}
C {devices/lab_pin.sym} 280 30 0 0 {name=l6 lab=vss}
C {devices/lab_pin.sym} 240 0 0 0 {name=l7 lab=ibias}
C {devices/lab_pin.sym} 280 0 0 0 {name=l8 lab=vss}
C {symbols/pfet_03v3.sym} 520 0 0 0 {name=MB3
L=1.0u
W=10u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 -30 0 0 {name=l9 lab=vdd}
C {devices/lab_pin.sym} 540 30 0 0 {name=l10 lab=vbp}
C {devices/lab_pin.sym} 500 0 0 0 {name=l11 lab=vbp}
C {devices/lab_pin.sym} 540 0 0 0 {name=l12 lab=vdd}
C {symbols/pfet_03v3.sym} 780 0 0 0 {name=MB4
L=1.0u
W=10u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 -30 0 0 {name=l13 lab=vdd}
C {devices/lab_pin.sym} 800 30 0 0 {name=l14 lab=vbnc}
C {devices/lab_pin.sym} 760 0 0 0 {name=l15 lab=vbp}
C {devices/lab_pin.sym} 800 0 0 0 {name=l16 lab=vdd}
C {symbols/nfet_03v3.sym} 1040 0 0 0 {name=MB5
L=2.0u
W=1.3u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 -30 0 0 {name=l17 lab=vbnc}
C {devices/lab_pin.sym} 1060 30 0 0 {name=l18 lab=vss}
C {devices/lab_pin.sym} 1020 0 0 0 {name=l19 lab=vbnc}
C {devices/lab_pin.sym} 1060 0 0 0 {name=l20 lab=vss}
C {symbols/nfet_03v3.sym} 1300 0 0 0 {name=MB6
L=1.0u
W=4u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1320 -30 0 0 {name=l21 lab=vbpc}
C {devices/lab_pin.sym} 1320 30 0 0 {name=l22 lab=vss}
C {devices/lab_pin.sym} 1280 0 0 0 {name=l23 lab=ibias}
C {devices/lab_pin.sym} 1320 0 0 0 {name=l24 lab=vss}
C {symbols/pfet_03v3.sym} 0 200 0 0 {name=MB7
L=2.0u
W=3.6u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 170 0 0 {name=l25 lab=vdd}
C {devices/lab_pin.sym} 20 230 0 0 {name=l26 lab=vbpc}
C {devices/lab_pin.sym} -20 200 0 0 {name=l27 lab=vbpc}
C {devices/lab_pin.sym} 20 200 0 0 {name=l28 lab=vdd}
C {symbols/nfet_03v3.sym} 260 200 0 0 {name=MT
L=1.0u
W=4u
nf=1
m=6
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 170 0 0 {name=l29 lab=tail}
C {devices/lab_pin.sym} 280 230 0 0 {name=l30 lab=vss}
C {devices/lab_pin.sym} 240 200 0 0 {name=l31 lab=ibias}
C {devices/lab_pin.sym} 280 200 0 0 {name=l32 lab=vss}
C {symbols/nfet_03v3.sym} 520 200 0 0 {name=M1
L=0.5u
W=12u
nf=1
m=2
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 170 0 0 {name=l33 lab=fn}
C {devices/lab_pin.sym} 540 230 0 0 {name=l34 lab=tail}
C {devices/lab_pin.sym} 500 200 0 0 {name=l35 lab=inp}
C {devices/lab_pin.sym} 540 200 0 0 {name=l36 lab=vss}
C {symbols/nfet_03v3.sym} 780 200 0 0 {name=M2
L=0.5u
W=12u
nf=1
m=2
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 170 0 0 {name=l37 lab=fp}
C {devices/lab_pin.sym} 800 230 0 0 {name=l38 lab=tail}
C {devices/lab_pin.sym} 760 200 0 0 {name=l39 lab=inn}
C {devices/lab_pin.sym} 800 200 0 0 {name=l40 lab=vss}
C {symbols/pfet_03v3.sym} 1040 200 0 0 {name=M3
L=1.0u
W=10u
nf=1
m=6
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 170 0 0 {name=l41 lab=vdd}
C {devices/lab_pin.sym} 1060 230 0 0 {name=l42 lab=fn}
C {devices/lab_pin.sym} 1020 200 0 0 {name=l43 lab=vbp}
C {devices/lab_pin.sym} 1060 200 0 0 {name=l44 lab=vdd}
C {symbols/pfet_03v3.sym} 1300 200 0 0 {name=M4
L=1.0u
W=10u
nf=1
m=6
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1320 170 0 0 {name=l45 lab=vdd}
C {devices/lab_pin.sym} 1320 230 0 0 {name=l46 lab=fp}
C {devices/lab_pin.sym} 1280 200 0 0 {name=l47 lab=vbp}
C {devices/lab_pin.sym} 1320 200 0 0 {name=l48 lab=vdd}
C {symbols/pfet_03v3.sym} 0 400 0 0 {name=M5
L=0.5u
W=10u
nf=1
m=4
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 370 0 0 {name=l49 lab=fn}
C {devices/lab_pin.sym} 20 430 0 0 {name=l50 lab=outn}
C {devices/lab_pin.sym} -20 400 0 0 {name=l51 lab=vbpc}
C {devices/lab_pin.sym} 20 400 0 0 {name=l52 lab=vdd}
C {symbols/pfet_03v3.sym} 260 400 0 0 {name=M6
L=0.5u
W=10u
nf=1
m=4
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 370 0 0 {name=l53 lab=fp}
C {devices/lab_pin.sym} 280 430 0 0 {name=l54 lab=outp}
C {devices/lab_pin.sym} 240 400 0 0 {name=l55 lab=vbpc}
C {devices/lab_pin.sym} 280 400 0 0 {name=l56 lab=vdd}
C {symbols/nfet_03v3.sym} 520 400 0 0 {name=M7
L=0.5u
W=10u
nf=1
m=2
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 370 0 0 {name=l57 lab=outn}
C {devices/lab_pin.sym} 540 430 0 0 {name=l58 lab=sn}
C {devices/lab_pin.sym} 500 400 0 0 {name=l59 lab=vbnc}
C {devices/lab_pin.sym} 540 400 0 0 {name=l60 lab=vss}
C {symbols/nfet_03v3.sym} 780 400 0 0 {name=M8
L=0.5u
W=10u
nf=1
m=2
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 370 0 0 {name=l61 lab=outp}
C {devices/lab_pin.sym} 800 430 0 0 {name=l62 lab=sp}
C {devices/lab_pin.sym} 760 400 0 0 {name=l63 lab=vbnc}
C {devices/lab_pin.sym} 800 400 0 0 {name=l64 lab=vss}
C {symbols/nfet_03v3.sym} 1040 400 0 0 {name=M9A
L=1.0u
W=6u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 370 0 0 {name=l65 lab=sn}
C {devices/lab_pin.sym} 1060 430 0 0 {name=l66 lab=vss}
C {devices/lab_pin.sym} 1020 400 0 0 {name=l67 lab=ibias}
C {devices/lab_pin.sym} 1060 400 0 0 {name=l68 lab=vss}
C {symbols/nfet_03v3.sym} 1300 400 0 0 {name=M9B
L=1.0u
W=6u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1320 370 0 0 {name=l69 lab=sn}
C {devices/lab_pin.sym} 1320 430 0 0 {name=l70 lab=vss}
C {devices/lab_pin.sym} 1280 400 0 0 {name=l71 lab=vcmfb}
C {devices/lab_pin.sym} 1320 400 0 0 {name=l72 lab=vss}
C {symbols/nfet_03v3.sym} 0 600 0 0 {name=M10A
L=1.0u
W=6u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 570 0 0 {name=l73 lab=sp}
C {devices/lab_pin.sym} 20 630 0 0 {name=l74 lab=vss}
C {devices/lab_pin.sym} -20 600 0 0 {name=l75 lab=ibias}
C {devices/lab_pin.sym} 20 600 0 0 {name=l76 lab=vss}
C {symbols/nfet_03v3.sym} 260 600 0 0 {name=M10B
L=1.0u
W=6u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 570 0 0 {name=l77 lab=sp}
C {devices/lab_pin.sym} 280 630 0 0 {name=l78 lab=vss}
C {devices/lab_pin.sym} 240 600 0 0 {name=l79 lab=vcmfb}
C {devices/lab_pin.sym} 280 600 0 0 {name=l80 lab=vss}
