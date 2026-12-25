v {xschem version=3.4.7 file_version=1.2
* StrongARM latch with isolation inverters and NOR SR latch; q=1 means inp>inn
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=inp}
C {devices/ipin.sym} -300 -560 0 0 {name=P2 lab=inn}
C {devices/ipin.sym} -300 -520 0 0 {name=P3 lab=clk}
C {devices/opin.sym} -300 -480 0 0 {name=P4 lab=q}
C {devices/opin.sym} -300 -440 0 0 {name=P5 lab=qb}
C {devices/iopin.sym} -300 -400 0 0 {name=P6 lab=vdd}
C {devices/iopin.sym} -300 -360 0 0 {name=P7 lab=vss}
C {symbols/nfet_03v3.sym} 0 0 0 0 {name=MTL
L=0.5u
W=16u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l1 lab=tail}
C {devices/lab_pin.sym} 20 30 0 0 {name=l2 lab=vss}
C {devices/lab_pin.sym} -20 0 0 0 {name=l3 lab=clk}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=vss}
C {symbols/nfet_03v3.sym} 260 0 0 0 {name=M1
L=0.5u
W=16u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 -30 0 0 {name=l5 lab=mn}
C {devices/lab_pin.sym} 280 30 0 0 {name=l6 lab=tail}
C {devices/lab_pin.sym} 240 0 0 0 {name=l7 lab=inp}
C {devices/lab_pin.sym} 280 0 0 0 {name=l8 lab=vss}
C {symbols/nfet_03v3.sym} 520 0 0 0 {name=M2
L=0.5u
W=16u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 -30 0 0 {name=l9 lab=mp}
C {devices/lab_pin.sym} 540 30 0 0 {name=l10 lab=tail}
C {devices/lab_pin.sym} 500 0 0 0 {name=l11 lab=inn}
C {devices/lab_pin.sym} 540 0 0 0 {name=l12 lab=vss}
C {symbols/nfet_03v3.sym} 780 0 0 0 {name=M3
L=0.28u
W=8u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 -30 0 0 {name=l13 lab=on}
C {devices/lab_pin.sym} 800 30 0 0 {name=l14 lab=mn}
C {devices/lab_pin.sym} 760 0 0 0 {name=l15 lab=op}
C {devices/lab_pin.sym} 800 0 0 0 {name=l16 lab=vss}
C {symbols/nfet_03v3.sym} 1040 0 0 0 {name=M4
L=0.28u
W=8u
nf=1
m=1
model=nfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 -30 0 0 {name=l17 lab=op}
C {devices/lab_pin.sym} 1060 30 0 0 {name=l18 lab=mp}
C {devices/lab_pin.sym} 1020 0 0 0 {name=l19 lab=on}
C {devices/lab_pin.sym} 1060 0 0 0 {name=l20 lab=vss}
C {symbols/pfet_03v3.sym} 1300 0 0 0 {name=M5
L=0.28u
W=8u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1320 -30 0 0 {name=l21 lab=vdd}
C {devices/lab_pin.sym} 1320 30 0 0 {name=l22 lab=on}
C {devices/lab_pin.sym} 1280 0 0 0 {name=l23 lab=op}
C {devices/lab_pin.sym} 1320 0 0 0 {name=l24 lab=vdd}
C {symbols/pfet_03v3.sym} 0 200 0 0 {name=M6
L=0.28u
W=8u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 20 170 0 0 {name=l25 lab=vdd}
C {devices/lab_pin.sym} 20 230 0 0 {name=l26 lab=op}
C {devices/lab_pin.sym} -20 200 0 0 {name=l27 lab=on}
C {devices/lab_pin.sym} 20 200 0 0 {name=l28 lab=vdd}
C {symbols/pfet_03v3.sym} 260 200 0 0 {name=MPR0
L=0.28u
W=4u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 280 170 0 0 {name=l29 lab=vdd}
C {devices/lab_pin.sym} 280 230 0 0 {name=l30 lab=on}
C {devices/lab_pin.sym} 240 200 0 0 {name=l31 lab=clk}
C {devices/lab_pin.sym} 280 200 0 0 {name=l32 lab=vdd}
C {symbols/pfet_03v3.sym} 520 200 0 0 {name=MPR1
L=0.28u
W=4u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 540 170 0 0 {name=l33 lab=vdd}
C {devices/lab_pin.sym} 540 230 0 0 {name=l34 lab=op}
C {devices/lab_pin.sym} 500 200 0 0 {name=l35 lab=clk}
C {devices/lab_pin.sym} 540 200 0 0 {name=l36 lab=vdd}
C {symbols/pfet_03v3.sym} 780 200 0 0 {name=MPR2
L=0.28u
W=4u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 800 170 0 0 {name=l37 lab=vdd}
C {devices/lab_pin.sym} 800 230 0 0 {name=l38 lab=mn}
C {devices/lab_pin.sym} 760 200 0 0 {name=l39 lab=clk}
C {devices/lab_pin.sym} 800 200 0 0 {name=l40 lab=vdd}
C {symbols/pfet_03v3.sym} 1040 200 0 0 {name=MPR3
L=0.28u
W=4u
nf=1
m=1
model=pfet_03v3
spiceprefix=X
}
C {devices/lab_pin.sym} 1060 170 0 0 {name=l41 lab=vdd}
C {devices/lab_pin.sym} 1060 230 0 0 {name=l42 lab=mp}
C {devices/lab_pin.sym} 1020 200 0 0 {name=l43 lab=clk}
C {devices/lab_pin.sym} 1060 200 0 0 {name=l44 lab=vdd}
C {sd_inv.sym} 1300 200 0 0 {name=XIS}
C {devices/lab_pin.sym} 1240 170 0 0 {name=l45 lab=on}
C {devices/lab_pin.sym} 1360 170 0 0 {name=l46 lab=set}
C {devices/lab_pin.sym} 1360 190 0 0 {name=l47 lab=vdd}
C {devices/lab_pin.sym} 1360 210 0 0 {name=l48 lab=vss}
C {sd_inv.sym} 0 400 0 0 {name=XIR}
C {devices/lab_pin.sym} -60 370 0 0 {name=l49 lab=op}
C {devices/lab_pin.sym} 60 370 0 0 {name=l50 lab=rst}
C {devices/lab_pin.sym} 60 390 0 0 {name=l51 lab=vdd}
C {devices/lab_pin.sym} 60 410 0 0 {name=l52 lab=vss}
C {sd_nor2.sym} 260 400 0 0 {name=XQ}
C {devices/lab_pin.sym} 200 370 0 0 {name=l53 lab=rst}
C {devices/lab_pin.sym} 200 390 0 0 {name=l54 lab=qb}
C {devices/lab_pin.sym} 320 370 0 0 {name=l55 lab=q}
C {devices/lab_pin.sym} 320 390 0 0 {name=l56 lab=vdd}
C {devices/lab_pin.sym} 320 410 0 0 {name=l57 lab=vss}
C {sd_nor2.sym} 520 400 0 0 {name=XQB}
C {devices/lab_pin.sym} 460 370 0 0 {name=l58 lab=set}
C {devices/lab_pin.sym} 460 390 0 0 {name=l59 lab=q}
C {devices/lab_pin.sym} 580 370 0 0 {name=l60 lab=qb}
C {devices/lab_pin.sym} 580 390 0 0 {name=l61 lab=vdd}
C {devices/lab_pin.sym} 580 410 0 0 {name=l62 lab=vss}
