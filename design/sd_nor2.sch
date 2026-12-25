v {xschem version=3.4.7 file_version=1.2
* 2-input NOR
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=a}
C {devices/ipin.sym} -300 -560 0 0 {name=P2 lab=b}
C {devices/opin.sym} -300 -520 0 0 {name=P3 lab=y}
C {devices/iopin.sym} -300 -480 0 0 {name=P4 lab=vdd}
C {devices/iopin.sym} -300 -440 0 0 {name=P5 lab=vss}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=MPA
L=0.28u
W=6u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l1 lab=vdd}
C {devices/lab_pin.sym} 20 30 0 0 {name=l2 lab=mid}
C {devices/lab_pin.sym} -20 0 0 0 {name=l3 lab=a}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=vdd}
C {symbols/pfet_03v3.sym} 260 0 0 0 {name=MPB
L=0.28u
W=6u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 -30 0 0 {name=l5 lab=mid}
C {devices/lab_pin.sym} 280 30 0 0 {name=l6 lab=y}
C {devices/lab_pin.sym} 240 0 0 0 {name=l7 lab=b}
C {devices/lab_pin.sym} 280 0 0 0 {name=l8 lab=vdd}
C {symbols/nfet_03v3.sym} 520 0 0 0 {name=MNA
L=0.28u
W=1u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 -30 0 0 {name=l9 lab=y}
C {devices/lab_pin.sym} 540 30 0 0 {name=l10 lab=vss}
C {devices/lab_pin.sym} 500 0 0 0 {name=l11 lab=a}
C {devices/lab_pin.sym} 540 0 0 0 {name=l12 lab=vss}
C {symbols/nfet_03v3.sym} 780 0 0 0 {name=MNB
L=0.28u
W=1u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 -30 0 0 {name=l13 lab=y}
C {devices/lab_pin.sym} 800 30 0 0 {name=l14 lab=vss}
C {devices/lab_pin.sym} 760 0 0 0 {name=l15 lab=b}
C {devices/lab_pin.sym} 800 0 0 0 {name=l16 lab=vss}
