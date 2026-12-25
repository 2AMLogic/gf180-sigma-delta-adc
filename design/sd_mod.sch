v {xschem version=3.4.7 file_version=1.2
* second-order 1-bit SC modulator, DR-0001 coefficients b1=a1=1/16, c1=3/32, a2=1/64
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -500 -600 0 0 {name=P1 lab=clk}
C {devices/ipin.sym} -500 -560 0 0 {name=P2 lab=vinp}
C {devices/ipin.sym} -500 -520 0 0 {name=P3 lab=vinn}
C {devices/ipin.sym} -500 -480 0 0 {name=P4 lab=refp}
C {devices/ipin.sym} -500 -440 0 0 {name=P5 lab=refn}
C {devices/ipin.sym} -500 -400 0 0 {name=P6 lab=vcm}
C {devices/ipin.sym} -500 -360 0 0 {name=P7 lab=ibias1}
C {devices/ipin.sym} -500 -320 0 0 {name=P8 lab=ibias2}
C {devices/ipin.sym} -500 -280 0 0 {name=P9 lab=rst}
C {devices/ipin.sym} -500 -240 0 0 {name=P10 lab=rstb}
C {devices/opin.sym} -500 -200 0 0 {name=P11 lab=q}
C {devices/opin.sym} -500 -160 0 0 {name=P12 lab=qb}
C {devices/opin.sym} -500 -120 0 0 {name=P13 lab=x1p}
C {devices/opin.sym} -500 -80 0 0 {name=P14 lab=x1n}
C {devices/opin.sym} -500 -40 0 0 {name=P15 lab=x2p}
C {devices/opin.sym} -500 0 0 0 {name=P16 lab=x2n}
C {devices/opin.sym} -500 40 0 0 {name=P17 lab=phi1}
C {devices/opin.sym} -500 80 0 0 {name=P18 lab=phi2}
C {devices/iopin.sym} -500 120 0 0 {name=P19 lab=vdd}
C {devices/iopin.sym} -500 160 0 0 {name=P20 lab=vss}
C {sd_clkgen.sym} 0 0 0 0 {name=XCK}
C {devices/lab_pin.sym} -60 -100 0 0 {name=l1 lab=clk}
C {devices/lab_pin.sym} 60 -100 0 0 {name=l2 lab=phi1}
C {devices/lab_pin.sym} 60 -80 0 0 {name=l3 lab=phi1b}
C {devices/lab_pin.sym} 60 -60 0 0 {name=l4 lab=phi1d}
C {devices/lab_pin.sym} 60 -40 0 0 {name=l5 lab=phi1db}
C {devices/lab_pin.sym} 60 -20 0 0 {name=l6 lab=phi2}
C {devices/lab_pin.sym} 60 0 0 0 {name=l7 lab=phi2b}
C {devices/lab_pin.sym} 60 20 0 0 {name=l8 lab=phi2d}
C {devices/lab_pin.sym} 60 40 0 0 {name=l9 lab=phi2db}
C {devices/lab_pin.sym} 60 60 0 0 {name=l10 lab=vdd}
C {devices/lab_pin.sym} 60 80 0 0 {name=l11 lab=vss}
C {sd_comparator.sym} 280 0 0 0 {name=XCMP}
C {devices/lab_pin.sym} 220 -40 0 0 {name=l12 lab=x2p}
C {devices/lab_pin.sym} 220 -20 0 0 {name=l13 lab=x2n}
C {devices/lab_pin.sym} 220 0 0 0 {name=l14 lab=phi1}
C {devices/lab_pin.sym} 340 -40 0 0 {name=l15 lab=q}
C {devices/lab_pin.sym} 340 -20 0 0 {name=l16 lab=qb}
C {devices/lab_pin.sym} 340 0 0 0 {name=l17 lab=vdd}
C {devices/lab_pin.sym} 340 20 0 0 {name=l18 lab=vss}
C {sd_dac.sym} 560 0 0 0 {name=XDAC}
C {devices/lab_pin.sym} 500 -40 0 0 {name=l19 lab=q}
C {devices/lab_pin.sym} 500 -20 0 0 {name=l20 lab=qb}
C {devices/lab_pin.sym} 500 0 0 0 {name=l21 lab=refp}
C {devices/lab_pin.sym} 500 20 0 0 {name=l22 lab=refn}
C {devices/lab_pin.sym} 620 -40 0 0 {name=l23 lab=dacp}
C {devices/lab_pin.sym} 620 -20 0 0 {name=l24 lab=dacn}
C {devices/lab_pin.sym} 620 0 0 0 {name=l25 lab=vdd}
C {devices/lab_pin.sym} 620 20 0 0 {name=l26 lab=vss}
C {sd_ota.sym} 840 0 0 0 {name=XOTA1}
C {devices/lab_pin.sym} 780 -40 0 0 {name=l27 lab=s1p}
C {devices/lab_pin.sym} 780 -20 0 0 {name=l28 lab=s1n}
C {devices/lab_pin.sym} 780 0 0 0 {name=l29 lab=cm1}
C {devices/lab_pin.sym} 780 20 0 0 {name=l30 lab=ibias1}
C {devices/lab_pin.sym} 900 -40 0 0 {name=l31 lab=x1p}
C {devices/lab_pin.sym} 900 -20 0 0 {name=l32 lab=x1n}
C {devices/lab_pin.sym} 900 0 0 0 {name=l33 lab=vdd}
C {devices/lab_pin.sym} 900 20 0 0 {name=l34 lab=vss}
C {sd_cmfb.sym} 1120 0 0 0 {name=XCMFB1}
C {devices/lab_pin.sym} 1060 -80 0 0 {name=l35 lab=x1p}
C {devices/lab_pin.sym} 1060 -60 0 0 {name=l36 lab=x1n}
C {devices/lab_pin.sym} 1060 -40 0 0 {name=l37 lab=vcm}
C {devices/lab_pin.sym} 1060 -20 0 0 {name=l38 lab=ibias1}
C {devices/lab_pin.sym} 1060 0 0 0 {name=l39 lab=phi1}
C {devices/lab_pin.sym} 1060 20 0 0 {name=l40 lab=phi1b}
C {devices/lab_pin.sym} 1060 40 0 0 {name=l41 lab=phi2}
C {devices/lab_pin.sym} 1060 60 0 0 {name=l42 lab=phi2b}
C {devices/lab_pin.sym} 1180 -80 0 0 {name=l43 lab=cm1}
C {devices/lab_pin.sym} 1180 -60 0 0 {name=l44 lab=vdd}
C {devices/lab_pin.sym} 1180 -40 0 0 {name=l45 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1400 0 0 0 {name=CS1P
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 1400 -30 0 0 {name=l46 lab=aS1P}
C {devices/lab_pin.sym} 1400 30 0 0 {name=l47 lab=bS1P}
C {sd_tg.sym} 1680 0 0 0 {name=X1S1P}
C {devices/lab_pin.sym} 1620 -30 0 0 {name=l48 lab=vinp}
C {devices/lab_pin.sym} 1620 -10 0 0 {name=l49 lab=phi1d}
C {devices/lab_pin.sym} 1620 10 0 0 {name=l50 lab=phi1db}
C {devices/lab_pin.sym} 1740 -30 0 0 {name=l51 lab=aS1P}
C {devices/lab_pin.sym} 1740 -10 0 0 {name=l52 lab=vdd}
C {devices/lab_pin.sym} 1740 10 0 0 {name=l53 lab=vss}
C {sd_tg.sym} 1960 0 0 0 {name=X2S1P}
C {devices/lab_pin.sym} 1900 -30 0 0 {name=l54 lab=bS1P}
C {devices/lab_pin.sym} 1900 -10 0 0 {name=l55 lab=phi1}
C {devices/lab_pin.sym} 1900 10 0 0 {name=l56 lab=phi1b}
C {devices/lab_pin.sym} 2020 -30 0 0 {name=l57 lab=vcm}
C {devices/lab_pin.sym} 2020 -10 0 0 {name=l58 lab=vdd}
C {devices/lab_pin.sym} 2020 10 0 0 {name=l59 lab=vss}
C {sd_tg.sym} 0 280 0 0 {name=X3S1P}
C {devices/lab_pin.sym} -60 250 0 0 {name=l60 lab=aS1P}
C {devices/lab_pin.sym} -60 270 0 0 {name=l61 lab=phi2d}
C {devices/lab_pin.sym} -60 290 0 0 {name=l62 lab=phi2db}
C {devices/lab_pin.sym} 60 250 0 0 {name=l63 lab=vcm}
C {devices/lab_pin.sym} 60 270 0 0 {name=l64 lab=vdd}
C {devices/lab_pin.sym} 60 290 0 0 {name=l65 lab=vss}
C {sd_tg.sym} 280 280 0 0 {name=X4S1P}
C {devices/lab_pin.sym} 220 250 0 0 {name=l66 lab=bS1P}
C {devices/lab_pin.sym} 220 270 0 0 {name=l67 lab=phi2}
C {devices/lab_pin.sym} 220 290 0 0 {name=l68 lab=phi2b}
C {devices/lab_pin.sym} 340 250 0 0 {name=l69 lab=s1n}
C {devices/lab_pin.sym} 340 270 0 0 {name=l70 lab=vdd}
C {devices/lab_pin.sym} 340 290 0 0 {name=l71 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 560 280 0 0 {name=CD1P
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 560 250 0 0 {name=l72 lab=aD1P}
C {devices/lab_pin.sym} 560 310 0 0 {name=l73 lab=bD1P}
C {sd_tg.sym} 840 280 0 0 {name=X1D1P}
C {devices/lab_pin.sym} 780 250 0 0 {name=l74 lab=dacp}
C {devices/lab_pin.sym} 780 270 0 0 {name=l75 lab=phi1d}
C {devices/lab_pin.sym} 780 290 0 0 {name=l76 lab=phi1db}
C {devices/lab_pin.sym} 900 250 0 0 {name=l77 lab=aD1P}
C {devices/lab_pin.sym} 900 270 0 0 {name=l78 lab=vdd}
C {devices/lab_pin.sym} 900 290 0 0 {name=l79 lab=vss}
C {sd_tg.sym} 1120 280 0 0 {name=X2D1P}
C {devices/lab_pin.sym} 1060 250 0 0 {name=l80 lab=bD1P}
C {devices/lab_pin.sym} 1060 270 0 0 {name=l81 lab=phi1}
C {devices/lab_pin.sym} 1060 290 0 0 {name=l82 lab=phi1b}
C {devices/lab_pin.sym} 1180 250 0 0 {name=l83 lab=vcm}
C {devices/lab_pin.sym} 1180 270 0 0 {name=l84 lab=vdd}
C {devices/lab_pin.sym} 1180 290 0 0 {name=l85 lab=vss}
C {sd_tg.sym} 1400 280 0 0 {name=X3D1P}
C {devices/lab_pin.sym} 1340 250 0 0 {name=l86 lab=aD1P}
C {devices/lab_pin.sym} 1340 270 0 0 {name=l87 lab=phi2d}
C {devices/lab_pin.sym} 1340 290 0 0 {name=l88 lab=phi2db}
C {devices/lab_pin.sym} 1460 250 0 0 {name=l89 lab=vcm}
C {devices/lab_pin.sym} 1460 270 0 0 {name=l90 lab=vdd}
C {devices/lab_pin.sym} 1460 290 0 0 {name=l91 lab=vss}
C {sd_tg.sym} 1680 280 0 0 {name=X4D1P}
C {devices/lab_pin.sym} 1620 250 0 0 {name=l92 lab=bD1P}
C {devices/lab_pin.sym} 1620 270 0 0 {name=l93 lab=phi2}
C {devices/lab_pin.sym} 1620 290 0 0 {name=l94 lab=phi2b}
C {devices/lab_pin.sym} 1740 250 0 0 {name=l95 lab=s1n}
C {devices/lab_pin.sym} 1740 270 0 0 {name=l96 lab=vdd}
C {devices/lab_pin.sym} 1740 290 0 0 {name=l97 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1960 280 0 0 {name=CI1P
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=16
}
C {devices/lab_pin.sym} 1960 250 0 0 {name=l98 lab=s1n}
C {devices/lab_pin.sym} 1960 310 0 0 {name=l99 lab=x1p}
C {sd_tg.sym} 0 560 0 0 {name=XR1P}
C {devices/lab_pin.sym} -60 530 0 0 {name=l100 lab=s1n}
C {devices/lab_pin.sym} -60 550 0 0 {name=l101 lab=rst}
C {devices/lab_pin.sym} -60 570 0 0 {name=l102 lab=rstb}
C {devices/lab_pin.sym} 60 530 0 0 {name=l103 lab=x1p}
C {devices/lab_pin.sym} 60 550 0 0 {name=l104 lab=vdd}
C {devices/lab_pin.sym} 60 570 0 0 {name=l105 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 280 560 0 0 {name=CS1N
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 280 530 0 0 {name=l106 lab=aS1N}
C {devices/lab_pin.sym} 280 590 0 0 {name=l107 lab=bS1N}
C {sd_tg.sym} 560 560 0 0 {name=X1S1N}
C {devices/lab_pin.sym} 500 530 0 0 {name=l108 lab=vinn}
C {devices/lab_pin.sym} 500 550 0 0 {name=l109 lab=phi1d}
C {devices/lab_pin.sym} 500 570 0 0 {name=l110 lab=phi1db}
C {devices/lab_pin.sym} 620 530 0 0 {name=l111 lab=aS1N}
C {devices/lab_pin.sym} 620 550 0 0 {name=l112 lab=vdd}
C {devices/lab_pin.sym} 620 570 0 0 {name=l113 lab=vss}
C {sd_tg.sym} 840 560 0 0 {name=X2S1N}
C {devices/lab_pin.sym} 780 530 0 0 {name=l114 lab=bS1N}
C {devices/lab_pin.sym} 780 550 0 0 {name=l115 lab=phi1}
C {devices/lab_pin.sym} 780 570 0 0 {name=l116 lab=phi1b}
C {devices/lab_pin.sym} 900 530 0 0 {name=l117 lab=vcm}
C {devices/lab_pin.sym} 900 550 0 0 {name=l118 lab=vdd}
C {devices/lab_pin.sym} 900 570 0 0 {name=l119 lab=vss}
C {sd_tg.sym} 1120 560 0 0 {name=X3S1N}
C {devices/lab_pin.sym} 1060 530 0 0 {name=l120 lab=aS1N}
C {devices/lab_pin.sym} 1060 550 0 0 {name=l121 lab=phi2d}
C {devices/lab_pin.sym} 1060 570 0 0 {name=l122 lab=phi2db}
C {devices/lab_pin.sym} 1180 530 0 0 {name=l123 lab=vcm}
C {devices/lab_pin.sym} 1180 550 0 0 {name=l124 lab=vdd}
C {devices/lab_pin.sym} 1180 570 0 0 {name=l125 lab=vss}
C {sd_tg.sym} 1400 560 0 0 {name=X4S1N}
C {devices/lab_pin.sym} 1340 530 0 0 {name=l126 lab=bS1N}
C {devices/lab_pin.sym} 1340 550 0 0 {name=l127 lab=phi2}
C {devices/lab_pin.sym} 1340 570 0 0 {name=l128 lab=phi2b}
C {devices/lab_pin.sym} 1460 530 0 0 {name=l129 lab=s1p}
C {devices/lab_pin.sym} 1460 550 0 0 {name=l130 lab=vdd}
C {devices/lab_pin.sym} 1460 570 0 0 {name=l131 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1680 560 0 0 {name=CD1N
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 1680 530 0 0 {name=l132 lab=aD1N}
C {devices/lab_pin.sym} 1680 590 0 0 {name=l133 lab=bD1N}
C {sd_tg.sym} 1960 560 0 0 {name=X1D1N}
C {devices/lab_pin.sym} 1900 530 0 0 {name=l134 lab=dacn}
C {devices/lab_pin.sym} 1900 550 0 0 {name=l135 lab=phi1d}
C {devices/lab_pin.sym} 1900 570 0 0 {name=l136 lab=phi1db}
C {devices/lab_pin.sym} 2020 530 0 0 {name=l137 lab=aD1N}
C {devices/lab_pin.sym} 2020 550 0 0 {name=l138 lab=vdd}
C {devices/lab_pin.sym} 2020 570 0 0 {name=l139 lab=vss}
C {sd_tg.sym} 0 840 0 0 {name=X2D1N}
C {devices/lab_pin.sym} -60 810 0 0 {name=l140 lab=bD1N}
C {devices/lab_pin.sym} -60 830 0 0 {name=l141 lab=phi1}
C {devices/lab_pin.sym} -60 850 0 0 {name=l142 lab=phi1b}
C {devices/lab_pin.sym} 60 810 0 0 {name=l143 lab=vcm}
C {devices/lab_pin.sym} 60 830 0 0 {name=l144 lab=vdd}
C {devices/lab_pin.sym} 60 850 0 0 {name=l145 lab=vss}
C {sd_tg.sym} 280 840 0 0 {name=X3D1N}
C {devices/lab_pin.sym} 220 810 0 0 {name=l146 lab=aD1N}
C {devices/lab_pin.sym} 220 830 0 0 {name=l147 lab=phi2d}
C {devices/lab_pin.sym} 220 850 0 0 {name=l148 lab=phi2db}
C {devices/lab_pin.sym} 340 810 0 0 {name=l149 lab=vcm}
C {devices/lab_pin.sym} 340 830 0 0 {name=l150 lab=vdd}
C {devices/lab_pin.sym} 340 850 0 0 {name=l151 lab=vss}
C {sd_tg.sym} 560 840 0 0 {name=X4D1N}
C {devices/lab_pin.sym} 500 810 0 0 {name=l152 lab=bD1N}
C {devices/lab_pin.sym} 500 830 0 0 {name=l153 lab=phi2}
C {devices/lab_pin.sym} 500 850 0 0 {name=l154 lab=phi2b}
C {devices/lab_pin.sym} 620 810 0 0 {name=l155 lab=s1p}
C {devices/lab_pin.sym} 620 830 0 0 {name=l156 lab=vdd}
C {devices/lab_pin.sym} 620 850 0 0 {name=l157 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 840 840 0 0 {name=CI1N
W=22.18e-6
L=22.18e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=16
}
C {devices/lab_pin.sym} 840 810 0 0 {name=l158 lab=s1p}
C {devices/lab_pin.sym} 840 870 0 0 {name=l159 lab=x1n}
C {sd_tg.sym} 1120 840 0 0 {name=XR1N}
C {devices/lab_pin.sym} 1060 810 0 0 {name=l160 lab=s1p}
C {devices/lab_pin.sym} 1060 830 0 0 {name=l161 lab=rst}
C {devices/lab_pin.sym} 1060 850 0 0 {name=l162 lab=rstb}
C {devices/lab_pin.sym} 1180 810 0 0 {name=l163 lab=x1n}
C {devices/lab_pin.sym} 1180 830 0 0 {name=l164 lab=vdd}
C {devices/lab_pin.sym} 1180 850 0 0 {name=l165 lab=vss}
C {sd_ota.sym} 1400 840 0 0 {name=XOTA2}
C {devices/lab_pin.sym} 1340 800 0 0 {name=l166 lab=s2p}
C {devices/lab_pin.sym} 1340 820 0 0 {name=l167 lab=s2n}
C {devices/lab_pin.sym} 1340 840 0 0 {name=l168 lab=cm2}
C {devices/lab_pin.sym} 1340 860 0 0 {name=l169 lab=ibias2}
C {devices/lab_pin.sym} 1460 800 0 0 {name=l170 lab=x2p}
C {devices/lab_pin.sym} 1460 820 0 0 {name=l171 lab=x2n}
C {devices/lab_pin.sym} 1460 840 0 0 {name=l172 lab=vdd}
C {devices/lab_pin.sym} 1460 860 0 0 {name=l173 lab=vss}
C {sd_cmfb.sym} 1680 840 0 0 {name=XCMFB2}
C {devices/lab_pin.sym} 1620 760 0 0 {name=l174 lab=x2p}
C {devices/lab_pin.sym} 1620 780 0 0 {name=l175 lab=x2n}
C {devices/lab_pin.sym} 1620 800 0 0 {name=l176 lab=vcm}
C {devices/lab_pin.sym} 1620 820 0 0 {name=l177 lab=ibias2}
C {devices/lab_pin.sym} 1620 840 0 0 {name=l178 lab=phi1}
C {devices/lab_pin.sym} 1620 860 0 0 {name=l179 lab=phi1b}
C {devices/lab_pin.sym} 1620 880 0 0 {name=l180 lab=phi2}
C {devices/lab_pin.sym} 1620 900 0 0 {name=l181 lab=phi2b}
C {devices/lab_pin.sym} 1740 760 0 0 {name=l182 lab=cm2}
C {devices/lab_pin.sym} 1740 780 0 0 {name=l183 lab=vdd}
C {devices/lab_pin.sym} 1740 800 0 0 {name=l184 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1960 840 0 0 {name=CS2P
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=6
}
C {devices/lab_pin.sym} 1960 810 0 0 {name=l185 lab=aS2P}
C {devices/lab_pin.sym} 1960 870 0 0 {name=l186 lab=bS2P}
C {sd_tg.sym} 0 1120 0 0 {name=X1S2P}
C {devices/lab_pin.sym} -60 1090 0 0 {name=l187 lab=x1p}
C {devices/lab_pin.sym} -60 1110 0 0 {name=l188 lab=phi1d}
C {devices/lab_pin.sym} -60 1130 0 0 {name=l189 lab=phi1db}
C {devices/lab_pin.sym} 60 1090 0 0 {name=l190 lab=aS2P}
C {devices/lab_pin.sym} 60 1110 0 0 {name=l191 lab=vdd}
C {devices/lab_pin.sym} 60 1130 0 0 {name=l192 lab=vss}
C {sd_tg.sym} 280 1120 0 0 {name=X2S2P}
C {devices/lab_pin.sym} 220 1090 0 0 {name=l193 lab=bS2P}
C {devices/lab_pin.sym} 220 1110 0 0 {name=l194 lab=phi1}
C {devices/lab_pin.sym} 220 1130 0 0 {name=l195 lab=phi1b}
C {devices/lab_pin.sym} 340 1090 0 0 {name=l196 lab=vcm}
C {devices/lab_pin.sym} 340 1110 0 0 {name=l197 lab=vdd}
C {devices/lab_pin.sym} 340 1130 0 0 {name=l198 lab=vss}
C {sd_tg.sym} 560 1120 0 0 {name=X3S2P}
C {devices/lab_pin.sym} 500 1090 0 0 {name=l199 lab=aS2P}
C {devices/lab_pin.sym} 500 1110 0 0 {name=l200 lab=phi2d}
C {devices/lab_pin.sym} 500 1130 0 0 {name=l201 lab=phi2db}
C {devices/lab_pin.sym} 620 1090 0 0 {name=l202 lab=vcm}
C {devices/lab_pin.sym} 620 1110 0 0 {name=l203 lab=vdd}
C {devices/lab_pin.sym} 620 1130 0 0 {name=l204 lab=vss}
C {sd_tg.sym} 840 1120 0 0 {name=X4S2P}
C {devices/lab_pin.sym} 780 1090 0 0 {name=l205 lab=bS2P}
C {devices/lab_pin.sym} 780 1110 0 0 {name=l206 lab=phi2}
C {devices/lab_pin.sym} 780 1130 0 0 {name=l207 lab=phi2b}
C {devices/lab_pin.sym} 900 1090 0 0 {name=l208 lab=s2n}
C {devices/lab_pin.sym} 900 1110 0 0 {name=l209 lab=vdd}
C {devices/lab_pin.sym} 900 1130 0 0 {name=l210 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1120 1120 0 0 {name=CD2P
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 1120 1090 0 0 {name=l211 lab=aD2P}
C {devices/lab_pin.sym} 1120 1150 0 0 {name=l212 lab=bD2P}
C {sd_tg.sym} 1400 1120 0 0 {name=X1D2P}
C {devices/lab_pin.sym} 1340 1090 0 0 {name=l213 lab=dacp}
C {devices/lab_pin.sym} 1340 1110 0 0 {name=l214 lab=phi1d}
C {devices/lab_pin.sym} 1340 1130 0 0 {name=l215 lab=phi1db}
C {devices/lab_pin.sym} 1460 1090 0 0 {name=l216 lab=aD2P}
C {devices/lab_pin.sym} 1460 1110 0 0 {name=l217 lab=vdd}
C {devices/lab_pin.sym} 1460 1130 0 0 {name=l218 lab=vss}
C {sd_tg.sym} 1680 1120 0 0 {name=X2D2P}
C {devices/lab_pin.sym} 1620 1090 0 0 {name=l219 lab=bD2P}
C {devices/lab_pin.sym} 1620 1110 0 0 {name=l220 lab=phi1}
C {devices/lab_pin.sym} 1620 1130 0 0 {name=l221 lab=phi1b}
C {devices/lab_pin.sym} 1740 1090 0 0 {name=l222 lab=vcm}
C {devices/lab_pin.sym} 1740 1110 0 0 {name=l223 lab=vdd}
C {devices/lab_pin.sym} 1740 1130 0 0 {name=l224 lab=vss}
C {sd_tg.sym} 1960 1120 0 0 {name=X3D2P}
C {devices/lab_pin.sym} 1900 1090 0 0 {name=l225 lab=aD2P}
C {devices/lab_pin.sym} 1900 1110 0 0 {name=l226 lab=phi2d}
C {devices/lab_pin.sym} 1900 1130 0 0 {name=l227 lab=phi2db}
C {devices/lab_pin.sym} 2020 1090 0 0 {name=l228 lab=vcm}
C {devices/lab_pin.sym} 2020 1110 0 0 {name=l229 lab=vdd}
C {devices/lab_pin.sym} 2020 1130 0 0 {name=l230 lab=vss}
C {sd_tg.sym} 0 1400 0 0 {name=X4D2P}
C {devices/lab_pin.sym} -60 1370 0 0 {name=l231 lab=bD2P}
C {devices/lab_pin.sym} -60 1390 0 0 {name=l232 lab=phi2}
C {devices/lab_pin.sym} -60 1410 0 0 {name=l233 lab=phi2b}
C {devices/lab_pin.sym} 60 1370 0 0 {name=l234 lab=s2n}
C {devices/lab_pin.sym} 60 1390 0 0 {name=l235 lab=vdd}
C {devices/lab_pin.sym} 60 1410 0 0 {name=l236 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 280 1400 0 0 {name=CI2P
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=64
}
C {devices/lab_pin.sym} 280 1370 0 0 {name=l237 lab=s2n}
C {devices/lab_pin.sym} 280 1430 0 0 {name=l238 lab=x2p}
C {sd_tg.sym} 560 1400 0 0 {name=XR2P}
C {devices/lab_pin.sym} 500 1370 0 0 {name=l239 lab=s2n}
C {devices/lab_pin.sym} 500 1390 0 0 {name=l240 lab=rst}
C {devices/lab_pin.sym} 500 1410 0 0 {name=l241 lab=rstb}
C {devices/lab_pin.sym} 620 1370 0 0 {name=l242 lab=x2p}
C {devices/lab_pin.sym} 620 1390 0 0 {name=l243 lab=vdd}
C {devices/lab_pin.sym} 620 1410 0 0 {name=l244 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 840 1400 0 0 {name=CS2N
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=6
}
C {devices/lab_pin.sym} 840 1370 0 0 {name=l245 lab=aS2N}
C {devices/lab_pin.sym} 840 1430 0 0 {name=l246 lab=bS2N}
C {sd_tg.sym} 1120 1400 0 0 {name=X1S2N}
C {devices/lab_pin.sym} 1060 1370 0 0 {name=l247 lab=x1n}
C {devices/lab_pin.sym} 1060 1390 0 0 {name=l248 lab=phi1d}
C {devices/lab_pin.sym} 1060 1410 0 0 {name=l249 lab=phi1db}
C {devices/lab_pin.sym} 1180 1370 0 0 {name=l250 lab=aS2N}
C {devices/lab_pin.sym} 1180 1390 0 0 {name=l251 lab=vdd}
C {devices/lab_pin.sym} 1180 1410 0 0 {name=l252 lab=vss}
C {sd_tg.sym} 1400 1400 0 0 {name=X2S2N}
C {devices/lab_pin.sym} 1340 1370 0 0 {name=l253 lab=bS2N}
C {devices/lab_pin.sym} 1340 1390 0 0 {name=l254 lab=phi1}
C {devices/lab_pin.sym} 1340 1410 0 0 {name=l255 lab=phi1b}
C {devices/lab_pin.sym} 1460 1370 0 0 {name=l256 lab=vcm}
C {devices/lab_pin.sym} 1460 1390 0 0 {name=l257 lab=vdd}
C {devices/lab_pin.sym} 1460 1410 0 0 {name=l258 lab=vss}
C {sd_tg.sym} 1680 1400 0 0 {name=X3S2N}
C {devices/lab_pin.sym} 1620 1370 0 0 {name=l259 lab=aS2N}
C {devices/lab_pin.sym} 1620 1390 0 0 {name=l260 lab=phi2d}
C {devices/lab_pin.sym} 1620 1410 0 0 {name=l261 lab=phi2db}
C {devices/lab_pin.sym} 1740 1370 0 0 {name=l262 lab=vcm}
C {devices/lab_pin.sym} 1740 1390 0 0 {name=l263 lab=vdd}
C {devices/lab_pin.sym} 1740 1410 0 0 {name=l264 lab=vss}
C {sd_tg.sym} 1960 1400 0 0 {name=X4S2N}
C {devices/lab_pin.sym} 1900 1370 0 0 {name=l265 lab=bS2N}
C {devices/lab_pin.sym} 1900 1390 0 0 {name=l266 lab=phi2}
C {devices/lab_pin.sym} 1900 1410 0 0 {name=l267 lab=phi2b}
C {devices/lab_pin.sym} 2020 1370 0 0 {name=l268 lab=s2p}
C {devices/lab_pin.sym} 2020 1390 0 0 {name=l269 lab=vdd}
C {devices/lab_pin.sym} 2020 1410 0 0 {name=l270 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 0 1680 0 0 {name=CD2N
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=1
}
C {devices/lab_pin.sym} 0 1650 0 0 {name=l271 lab=aD2N}
C {devices/lab_pin.sym} 0 1710 0 0 {name=l272 lab=bD2N}
C {sd_tg.sym} 280 1680 0 0 {name=X1D2N}
C {devices/lab_pin.sym} 220 1650 0 0 {name=l273 lab=dacn}
C {devices/lab_pin.sym} 220 1670 0 0 {name=l274 lab=phi1d}
C {devices/lab_pin.sym} 220 1690 0 0 {name=l275 lab=phi1db}
C {devices/lab_pin.sym} 340 1650 0 0 {name=l276 lab=aD2N}
C {devices/lab_pin.sym} 340 1670 0 0 {name=l277 lab=vdd}
C {devices/lab_pin.sym} 340 1690 0 0 {name=l278 lab=vss}
C {sd_tg.sym} 560 1680 0 0 {name=X2D2N}
C {devices/lab_pin.sym} 500 1650 0 0 {name=l279 lab=bD2N}
C {devices/lab_pin.sym} 500 1670 0 0 {name=l280 lab=phi1}
C {devices/lab_pin.sym} 500 1690 0 0 {name=l281 lab=phi1b}
C {devices/lab_pin.sym} 620 1650 0 0 {name=l282 lab=vcm}
C {devices/lab_pin.sym} 620 1670 0 0 {name=l283 lab=vdd}
C {devices/lab_pin.sym} 620 1690 0 0 {name=l284 lab=vss}
C {sd_tg.sym} 840 1680 0 0 {name=X3D2N}
C {devices/lab_pin.sym} 780 1650 0 0 {name=l285 lab=aD2N}
C {devices/lab_pin.sym} 780 1670 0 0 {name=l286 lab=phi2d}
C {devices/lab_pin.sym} 780 1690 0 0 {name=l287 lab=phi2db}
C {devices/lab_pin.sym} 900 1650 0 0 {name=l288 lab=vcm}
C {devices/lab_pin.sym} 900 1670 0 0 {name=l289 lab=vdd}
C {devices/lab_pin.sym} 900 1690 0 0 {name=l290 lab=vss}
C {sd_tg.sym} 1120 1680 0 0 {name=X4D2N}
C {devices/lab_pin.sym} 1060 1650 0 0 {name=l291 lab=bD2N}
C {devices/lab_pin.sym} 1060 1670 0 0 {name=l292 lab=phi2}
C {devices/lab_pin.sym} 1060 1690 0 0 {name=l293 lab=phi2b}
C {devices/lab_pin.sym} 1180 1650 0 0 {name=l294 lab=s2p}
C {devices/lab_pin.sym} 1180 1670 0 0 {name=l295 lab=vdd}
C {devices/lab_pin.sym} 1180 1690 0 0 {name=l296 lab=vss}
C {symbols/cap_mim_2f0fF.sym} 1400 1680 0 0 {name=CI2N
W=7.69e-6
L=7.69e-6
model=cap_mim_2f0_m4m5_noshield
spiceprefix=X
m=64
}
C {devices/lab_pin.sym} 1400 1650 0 0 {name=l297 lab=s2p}
C {devices/lab_pin.sym} 1400 1710 0 0 {name=l298 lab=x2n}
C {sd_tg.sym} 1680 1680 0 0 {name=XR2N}
C {devices/lab_pin.sym} 1620 1650 0 0 {name=l299 lab=s2p}
C {devices/lab_pin.sym} 1620 1670 0 0 {name=l300 lab=rst}
C {devices/lab_pin.sym} 1620 1690 0 0 {name=l301 lab=rstb}
C {devices/lab_pin.sym} 1740 1650 0 0 {name=l302 lab=x2n}
C {devices/lab_pin.sym} 1740 1670 0 0 {name=l303 lab=vdd}
C {devices/lab_pin.sym} 1740 1690 0 0 {name=l304 lab=vss}
