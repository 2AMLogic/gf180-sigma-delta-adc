v {xschem version=3.4.7 file_version=1.2
* output phase driver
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
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=MP
L=0.28u
W=36u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l1 lab=vdd}
C {devices/lab_pin.sym} 20 30 0 0 {name=l2 lab=y}
C {devices/lab_pin.sym} -20 0 0 0 {name=l3 lab=a}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=vdd}
C {symbols/nfet_03v3.sym} 260 0 0 0 {name=MN
L=0.28u
W=12u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 -30 0 0 {name=l5 lab=y}
C {devices/lab_pin.sym} 280 30 0 0 {name=l6 lab=vss}
C {devices/lab_pin.sym} 240 0 0 0 {name=l7 lab=a}
C {devices/lab_pin.sym} 280 0 0 0 {name=l8 lab=vss}
