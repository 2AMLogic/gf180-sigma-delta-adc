v {xschem version=3.4.7 file_version=1.2
* non-inverting delay cell: two long-L inverters with MOS-capacitor loads
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=a}
C {devices/opin.sym} -300 -560 0 0 {name=P2 lab=y}
C {devices/iopin.sym} -300 -520 0 0 {name=P3 lab=vdd}
C {devices/iopin.sym} -300 -480 0 0 {name=P4 lab=vss}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=MP0
L=1.0u
W=1.2u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l1 lab=vdd}
C {devices/lab_pin.sym} 20 30 0 0 {name=l2 lab=m}
C {devices/lab_pin.sym} -20 0 0 0 {name=l3 lab=a}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=vdd}
C {symbols/nfet_03v3.sym} 260 0 0 0 {name=MN0
L=1.0u
W=0.5u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 -30 0 0 {name=l5 lab=m}
C {devices/lab_pin.sym} 280 30 0 0 {name=l6 lab=vss}
C {devices/lab_pin.sym} 240 0 0 0 {name=l7 lab=a}
C {devices/lab_pin.sym} 280 0 0 0 {name=l8 lab=vss}
C {symbols/nfet_03v3.sym} 520 0 0 0 {name=MC0
L=1.0u
W=3u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 -30 0 0 {name=l9 lab=vss}
C {devices/lab_pin.sym} 540 30 0 0 {name=l10 lab=vss}
C {devices/lab_pin.sym} 500 0 0 0 {name=l11 lab=m}
C {devices/lab_pin.sym} 540 0 0 0 {name=l12 lab=vss}
C {symbols/pfet_03v3.sym} 780 0 0 0 {name=MP1
L=1.0u
W=1.2u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 -30 0 0 {name=l13 lab=vdd}
C {devices/lab_pin.sym} 800 30 0 0 {name=l14 lab=z}
C {devices/lab_pin.sym} 760 0 0 0 {name=l15 lab=m}
C {devices/lab_pin.sym} 800 0 0 0 {name=l16 lab=vdd}
C {symbols/nfet_03v3.sym} 1040 0 0 0 {name=MN1
L=1.0u
W=0.5u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 -30 0 0 {name=l17 lab=z}
C {devices/lab_pin.sym} 1060 30 0 0 {name=l18 lab=vss}
C {devices/lab_pin.sym} 1020 0 0 0 {name=l19 lab=m}
C {devices/lab_pin.sym} 1060 0 0 0 {name=l20 lab=vss}
C {symbols/nfet_03v3.sym} 1300 0 0 0 {name=MC1
L=1.0u
W=3u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1320 -30 0 0 {name=l21 lab=vss}
C {devices/lab_pin.sym} 1320 30 0 0 {name=l22 lab=vss}
C {devices/lab_pin.sym} 1280 0 0 0 {name=l23 lab=z}
C {devices/lab_pin.sym} 1320 0 0 0 {name=l24 lab=vss}
C {symbols/pfet_03v3.sym} 0 200 0 0 {name=MPO
L=0.28u
W=3u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 170 0 0 {name=l25 lab=vdd}
C {devices/lab_pin.sym} 20 230 0 0 {name=l26 lab=y}
C {devices/lab_pin.sym} -20 200 0 0 {name=l27 lab=zb}
C {devices/lab_pin.sym} 20 200 0 0 {name=l28 lab=vdd}
C {symbols/nfet_03v3.sym} 260 200 0 0 {name=MNO
L=0.28u
W=1u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 170 0 0 {name=l29 lab=y}
C {devices/lab_pin.sym} 280 230 0 0 {name=l30 lab=vss}
C {devices/lab_pin.sym} 240 200 0 0 {name=l31 lab=zb}
C {devices/lab_pin.sym} 280 200 0 0 {name=l32 lab=vss}
C {symbols/pfet_03v3.sym} 520 200 0 0 {name=MPB
L=0.28u
W=3u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 170 0 0 {name=l33 lab=vdd}
C {devices/lab_pin.sym} 540 230 0 0 {name=l34 lab=zb}
C {devices/lab_pin.sym} 500 200 0 0 {name=l35 lab=z}
C {devices/lab_pin.sym} 540 200 0 0 {name=l36 lab=vdd}
C {symbols/nfet_03v3.sym} 780 200 0 0 {name=MNB
L=0.28u
W=1u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 170 0 0 {name=l37 lab=zb}
C {devices/lab_pin.sym} 800 230 0 0 {name=l38 lab=vss}
C {devices/lab_pin.sym} 760 200 0 0 {name=l39 lab=z}
C {devices/lab_pin.sym} 800 200 0 0 {name=l40 lab=vss}
