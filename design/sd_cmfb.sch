v {xschem version=3.4.7 file_version=1.2
* switched-capacitor CMFB: C1 = 200 fF continuous sense, C2 = 50 fF connected across C1 on phi1 and refreshed to VCM - VBIAS on phi2
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=outp}
C {devices/ipin.sym} -300 -560 0 0 {name=P2 lab=outn}
C {devices/ipin.sym} -300 -520 0 0 {name=P3 lab=vcm}
C {devices/ipin.sym} -300 -480 0 0 {name=P4 lab=vbias}
C {devices/ipin.sym} -300 -440 0 0 {name=P5 lab=phi1}
C {devices/ipin.sym} -300 -400 0 0 {name=P6 lab=phi1b}
C {devices/ipin.sym} -300 -360 0 0 {name=P7 lab=phi2}
C {devices/ipin.sym} -300 -320 0 0 {name=P8 lab=phi2b}
C {devices/opin.sym} -300 -280 0 0 {name=P9 lab=vcmfb}
C {devices/iopin.sym} -300 -240 0 0 {name=P10 lab=vdd}
C {devices/iopin.sym} -300 -200 0 0 {name=P11 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 0 0 0 0 {name=C1P
W=9.8e-6
L=9.8e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 0 -30 0 0 {name=l1 lab=outp}
C {devices/lab_pin.sym} 0 30 0 0 {name=l2 lab=vcmfb}
C {symbols/cap_mim_2f0fF.sym} 260 0 0 0 {name=C2P
W=4.8e-6
L=4.8e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 260 -30 0 0 {name=l3 lab=tP}
C {devices/lab_pin.sym} 260 30 0 0 {name=l4 lab=bP}
C {sd_tg.sym} 520 0 0 0 {name=XSOTP}
C {devices/lab_pin.sym} 460 -30 0 0 {name=l5 lab=outp}
C {devices/lab_pin.sym} 460 -10 0 0 {name=l6 lab=phi1}
C {devices/lab_pin.sym} 460 10 0 0 {name=l7 lab=phi1b}
C {devices/lab_pin.sym} 580 -30 0 0 {name=l8 lab=tP}
C {devices/lab_pin.sym} 580 -10 0 0 {name=l9 lab=vdd}
C {devices/lab_pin.sym} 580 10 0 0 {name=l10 lab=vss}
C {sd_tg.sym} 780 0 0 0 {name=XSOBP}
C {devices/lab_pin.sym} 720 -30 0 0 {name=l11 lab=vcmfb}
C {devices/lab_pin.sym} 720 -10 0 0 {name=l12 lab=phi1}
C {devices/lab_pin.sym} 720 10 0 0 {name=l13 lab=phi1b}
C {devices/lab_pin.sym} 840 -30 0 0 {name=l14 lab=bP}
C {devices/lab_pin.sym} 840 -10 0 0 {name=l15 lab=vdd}
C {devices/lab_pin.sym} 840 10 0 0 {name=l16 lab=vss}
C {sd_tg.sym} 1040 0 0 0 {name=XSRTP}
C {devices/lab_pin.sym} 980 -30 0 0 {name=l17 lab=vcm}
C {devices/lab_pin.sym} 980 -10 0 0 {name=l18 lab=phi2}
C {devices/lab_pin.sym} 980 10 0 0 {name=l19 lab=phi2b}
C {devices/lab_pin.sym} 1100 -30 0 0 {name=l20 lab=tP}
C {devices/lab_pin.sym} 1100 -10 0 0 {name=l21 lab=vdd}
C {devices/lab_pin.sym} 1100 10 0 0 {name=l22 lab=vss}
C {sd_tg.sym} 1300 0 0 0 {name=XSRBP}
C {devices/lab_pin.sym} 1240 -30 0 0 {name=l23 lab=vbias}
C {devices/lab_pin.sym} 1240 -10 0 0 {name=l24 lab=phi2}
C {devices/lab_pin.sym} 1240 10 0 0 {name=l25 lab=phi2b}
C {devices/lab_pin.sym} 1360 -30 0 0 {name=l26 lab=bP}
C {devices/lab_pin.sym} 1360 -10 0 0 {name=l27 lab=vdd}
C {devices/lab_pin.sym} 1360 10 0 0 {name=l28 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 0 200 0 0 {name=C1N
W=9.8e-6
L=9.8e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 0 170 0 0 {name=l29 lab=outn}
C {devices/lab_pin.sym} 0 230 0 0 {name=l30 lab=vcmfb}
C {symbols/cap_mim_2f0fF.sym} 260 200 0 0 {name=C2N
W=4.8e-6
L=4.8e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 260 170 0 0 {name=l31 lab=tN}
C {devices/lab_pin.sym} 260 230 0 0 {name=l32 lab=bN}
C {sd_tg.sym} 520 200 0 0 {name=XSOTN}
C {devices/lab_pin.sym} 460 170 0 0 {name=l33 lab=outn}
C {devices/lab_pin.sym} 460 190 0 0 {name=l34 lab=phi1}
C {devices/lab_pin.sym} 460 210 0 0 {name=l35 lab=phi1b}
C {devices/lab_pin.sym} 580 170 0 0 {name=l36 lab=tN}
C {devices/lab_pin.sym} 580 190 0 0 {name=l37 lab=vdd}
C {devices/lab_pin.sym} 580 210 0 0 {name=l38 lab=vss}
C {sd_tg.sym} 780 200 0 0 {name=XSOBN}
C {devices/lab_pin.sym} 720 170 0 0 {name=l39 lab=vcmfb}
C {devices/lab_pin.sym} 720 190 0 0 {name=l40 lab=phi1}
C {devices/lab_pin.sym} 720 210 0 0 {name=l41 lab=phi1b}
C {devices/lab_pin.sym} 840 170 0 0 {name=l42 lab=bN}
C {devices/lab_pin.sym} 840 190 0 0 {name=l43 lab=vdd}
C {devices/lab_pin.sym} 840 210 0 0 {name=l44 lab=vss}
C {sd_tg.sym} 1040 200 0 0 {name=XSRTN}
C {devices/lab_pin.sym} 980 170 0 0 {name=l45 lab=vcm}
C {devices/lab_pin.sym} 980 190 0 0 {name=l46 lab=phi2}
C {devices/lab_pin.sym} 980 210 0 0 {name=l47 lab=phi2b}
C {devices/lab_pin.sym} 1100 170 0 0 {name=l48 lab=tN}
C {devices/lab_pin.sym} 1100 190 0 0 {name=l49 lab=vdd}
C {devices/lab_pin.sym} 1100 210 0 0 {name=l50 lab=vss}
C {sd_tg.sym} 1300 200 0 0 {name=XSRBN}
C {devices/lab_pin.sym} 1240 170 0 0 {name=l51 lab=vbias}
C {devices/lab_pin.sym} 1240 190 0 0 {name=l52 lab=phi2}
C {devices/lab_pin.sym} 1240 210 0 0 {name=l53 lab=phi2b}
C {devices/lab_pin.sym} 1360 170 0 0 {name=l54 lab=bN}
C {devices/lab_pin.sym} 1360 190 0 0 {name=l55 lab=vdd}
C {devices/lab_pin.sym} 1360 210 0 0 {name=l56 lab=vss}
