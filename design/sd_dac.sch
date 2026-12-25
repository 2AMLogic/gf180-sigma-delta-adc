v {xschem version=3.4.7 file_version=1.2
* 1-bit DAC reference selection: q=1 (y=+1) puts refn on the p side and refp on the n side
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -500 -600 0 0 {name=P1 lab=q}
C {devices/ipin.sym} -500 -560 0 0 {name=P2 lab=qb}
C {devices/ipin.sym} -500 -520 0 0 {name=P3 lab=refp}
C {devices/ipin.sym} -500 -480 0 0 {name=P4 lab=refn}
C {devices/opin.sym} -500 -440 0 0 {name=P5 lab=dacp}
C {devices/opin.sym} -500 -400 0 0 {name=P6 lab=dacn}
C {devices/iopin.sym} -500 -360 0 0 {name=P7 lab=vdd}
C {devices/iopin.sym} -500 -320 0 0 {name=P8 lab=vss}
C {sd_tg.sym} 0 0 0 0 {name=XPN}
C {devices/lab_pin.sym} -60 -30 0 0 {name=l1 lab=refn}
C {devices/lab_pin.sym} -60 -10 0 0 {name=l2 lab=q}
C {devices/lab_pin.sym} -60 10 0 0 {name=l3 lab=qb}
C {devices/lab_pin.sym} 60 -30 0 0 {name=l4 lab=dacp}
C {devices/lab_pin.sym} 60 -10 0 0 {name=l5 lab=vdd}
C {devices/lab_pin.sym} 60 10 0 0 {name=l6 lab=vss}
C {sd_tg.sym} 280 0 0 0 {name=XPP}
C {devices/lab_pin.sym} 220 -30 0 0 {name=l7 lab=refp}
C {devices/lab_pin.sym} 220 -10 0 0 {name=l8 lab=qb}
C {devices/lab_pin.sym} 220 10 0 0 {name=l9 lab=q}
C {devices/lab_pin.sym} 340 -30 0 0 {name=l10 lab=dacp}
C {devices/lab_pin.sym} 340 -10 0 0 {name=l11 lab=vdd}
C {devices/lab_pin.sym} 340 10 0 0 {name=l12 lab=vss}
C {sd_tg.sym} 560 0 0 0 {name=XNP}
C {devices/lab_pin.sym} 500 -30 0 0 {name=l13 lab=refp}
C {devices/lab_pin.sym} 500 -10 0 0 {name=l14 lab=q}
C {devices/lab_pin.sym} 500 10 0 0 {name=l15 lab=qb}
C {devices/lab_pin.sym} 620 -30 0 0 {name=l16 lab=dacn}
C {devices/lab_pin.sym} 620 -10 0 0 {name=l17 lab=vdd}
C {devices/lab_pin.sym} 620 10 0 0 {name=l18 lab=vss}
C {sd_tg.sym} 840 0 0 0 {name=XNN}
C {devices/lab_pin.sym} 780 -30 0 0 {name=l19 lab=refn}
C {devices/lab_pin.sym} 780 -10 0 0 {name=l20 lab=qb}
C {devices/lab_pin.sym} 780 10 0 0 {name=l21 lab=q}
C {devices/lab_pin.sym} 900 -30 0 0 {name=l22 lab=dacn}
C {devices/lab_pin.sym} 900 -10 0 0 {name=l23 lab=vdd}
C {devices/lab_pin.sym} 900 10 0 0 {name=l24 lab=vss}
