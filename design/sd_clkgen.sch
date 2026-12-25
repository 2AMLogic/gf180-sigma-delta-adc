v {xschem version=3.4.7 file_version=1.2
* non-overlapping two-phase generator with delayed (bottom-plate) phases and complements
}
G {}
K {}
V {}
S {}
E {}
C {devices/ipin.sym} -300 -600 0 0 {name=P1 lab=clk}
C {devices/opin.sym} -300 -560 0 0 {name=P2 lab=phi1}
C {devices/opin.sym} -300 -520 0 0 {name=P3 lab=phi1b}
C {devices/opin.sym} -300 -480 0 0 {name=P4 lab=phi1d}
C {devices/opin.sym} -300 -440 0 0 {name=P5 lab=phi1db}
C {devices/opin.sym} -300 -400 0 0 {name=P6 lab=phi2}
C {devices/opin.sym} -300 -360 0 0 {name=P7 lab=phi2b}
C {devices/opin.sym} -300 -320 0 0 {name=P8 lab=phi2d}
C {devices/opin.sym} -300 -280 0 0 {name=P9 lab=phi2db}
C {devices/iopin.sym} -300 -240 0 0 {name=P10 lab=vdd}
C {devices/iopin.sym} -300 -200 0 0 {name=P11 lab=vss}
C {sd_inv.sym} 0 0 0 0 {name=XCKB}
C {devices/lab_pin.sym} -60 -30 0 0 {name=l1 lab=clk}
C {devices/lab_pin.sym} 60 -30 0 0 {name=l2 lab=ckb}
C {devices/lab_pin.sym} 60 -10 0 0 {name=l3 lab=vdd}
C {devices/lab_pin.sym} 60 10 0 0 {name=l4 lab=vss}
C {sd_inv.sym} 260 0 0 0 {name=XCKI}
C {devices/lab_pin.sym} 200 -30 0 0 {name=l5 lab=ckb}
C {devices/lab_pin.sym} 320 -30 0 0 {name=l6 lab=cki}
C {devices/lab_pin.sym} 320 -10 0 0 {name=l7 lab=vdd}
C {devices/lab_pin.sym} 320 10 0 0 {name=l8 lab=vss}
C {sd_nor2.sym} 520 0 0 0 {name=XN1}
C {devices/lab_pin.sym} 460 -30 0 0 {name=l9 lab=ckb}
C {devices/lab_pin.sym} 460 -10 0 0 {name=l10 lab=p2d_fb}
C {devices/lab_pin.sym} 580 -30 0 0 {name=l11 lab=n1}
C {devices/lab_pin.sym} 580 -10 0 0 {name=l12 lab=vdd}
C {devices/lab_pin.sym} 580 10 0 0 {name=l13 lab=vss}
C {sd_nor2.sym} 780 0 0 0 {name=XN2}
C {devices/lab_pin.sym} 720 -30 0 0 {name=l14 lab=cki}
C {devices/lab_pin.sym} 720 -10 0 0 {name=l15 lab=p1d_fb}
C {devices/lab_pin.sym} 840 -30 0 0 {name=l16 lab=n2}
C {devices/lab_pin.sym} 840 -10 0 0 {name=l17 lab=vdd}
C {devices/lab_pin.sym} 840 10 0 0 {name=l18 lab=vss}
C {sd_delay.sym} 1040 0 0 0 {name=XD1A}
C {devices/lab_pin.sym} 980 -30 0 0 {name=l19 lab=n1}
C {devices/lab_pin.sym} 1100 -30 0 0 {name=l20 lab=q1a}
C {devices/lab_pin.sym} 1100 -10 0 0 {name=l21 lab=vdd}
C {devices/lab_pin.sym} 1100 10 0 0 {name=l22 lab=vss}
C {sd_delay.sym} 1300 0 0 0 {name=XD1B}
C {devices/lab_pin.sym} 1240 -30 0 0 {name=l23 lab=q1a}
C {devices/lab_pin.sym} 1360 -30 0 0 {name=l24 lab=p1}
C {devices/lab_pin.sym} 1360 -10 0 0 {name=l25 lab=vdd}
C {devices/lab_pin.sym} 1360 10 0 0 {name=l26 lab=vss}
C {sd_delay.sym} 0 200 0 0 {name=XD1C}
C {devices/lab_pin.sym} -60 170 0 0 {name=l27 lab=p1}
C {devices/lab_pin.sym} 60 170 0 0 {name=l28 lab=q1c}
C {devices/lab_pin.sym} 60 190 0 0 {name=l29 lab=vdd}
C {devices/lab_pin.sym} 60 210 0 0 {name=l30 lab=vss}
C {sd_delay.sym} 260 200 0 0 {name=XD1D}
C {devices/lab_pin.sym} 200 170 0 0 {name=l31 lab=q1c}
C {devices/lab_pin.sym} 320 170 0 0 {name=l32 lab=p1d}
C {devices/lab_pin.sym} 320 190 0 0 {name=l33 lab=vdd}
C {devices/lab_pin.sym} 320 210 0 0 {name=l34 lab=vss}
C {sd_inv.sym} 520 200 0 0 {name=XB11}
C {devices/lab_pin.sym} 460 170 0 0 {name=l35 lab=p1}
C {devices/lab_pin.sym} 580 170 0 0 {name=l36 lab=phi1_n}
C {devices/lab_pin.sym} 580 190 0 0 {name=l37 lab=vdd}
C {devices/lab_pin.sym} 580 210 0 0 {name=l38 lab=vss}
C {sd_inv_drv.sym} 780 200 0 0 {name=XB12}
C {devices/lab_pin.sym} 720 170 0 0 {name=l39 lab=phi1_n}
C {devices/lab_pin.sym} 840 170 0 0 {name=l40 lab=phi1_p}
C {devices/lab_pin.sym} 840 190 0 0 {name=l41 lab=vdd}
C {devices/lab_pin.sym} 840 210 0 0 {name=l42 lab=vss}
C {sd_inv_out.sym} 1040 200 0 0 {name=XB13}
C {devices/lab_pin.sym} 980 170 0 0 {name=l43 lab=phi1_p}
C {devices/lab_pin.sym} 1100 170 0 0 {name=l44 lab=phi1b}
C {devices/lab_pin.sym} 1100 190 0 0 {name=l45 lab=vdd}
C {devices/lab_pin.sym} 1100 210 0 0 {name=l46 lab=vss}
C {sd_inv_drv.sym} 1300 200 0 0 {name=XB14}
C {devices/lab_pin.sym} 1240 170 0 0 {name=l47 lab=p1}
C {devices/lab_pin.sym} 1360 170 0 0 {name=l48 lab=phi1_m}
C {devices/lab_pin.sym} 1360 190 0 0 {name=l49 lab=vdd}
C {devices/lab_pin.sym} 1360 210 0 0 {name=l50 lab=vss}
C {sd_inv_out.sym} 0 400 0 0 {name=XB15}
C {devices/lab_pin.sym} -60 370 0 0 {name=l51 lab=phi1_m}
C {devices/lab_pin.sym} 60 370 0 0 {name=l52 lab=phi1}
C {devices/lab_pin.sym} 60 390 0 0 {name=l53 lab=vdd}
C {devices/lab_pin.sym} 60 410 0 0 {name=l54 lab=vss}
C {sd_inv.sym} 260 400 0 0 {name=XB1d1}
C {devices/lab_pin.sym} 200 370 0 0 {name=l55 lab=p1d}
C {devices/lab_pin.sym} 320 370 0 0 {name=l56 lab=phi1d_n}
C {devices/lab_pin.sym} 320 390 0 0 {name=l57 lab=vdd}
C {devices/lab_pin.sym} 320 410 0 0 {name=l58 lab=vss}
C {sd_inv_drv.sym} 520 400 0 0 {name=XB1d2}
C {devices/lab_pin.sym} 460 370 0 0 {name=l59 lab=phi1d_n}
C {devices/lab_pin.sym} 580 370 0 0 {name=l60 lab=phi1d_p}
C {devices/lab_pin.sym} 580 390 0 0 {name=l61 lab=vdd}
C {devices/lab_pin.sym} 580 410 0 0 {name=l62 lab=vss}
C {sd_inv_out.sym} 780 400 0 0 {name=XB1d3}
C {devices/lab_pin.sym} 720 370 0 0 {name=l63 lab=phi1d_p}
C {devices/lab_pin.sym} 840 370 0 0 {name=l64 lab=phi1db}
C {devices/lab_pin.sym} 840 390 0 0 {name=l65 lab=vdd}
C {devices/lab_pin.sym} 840 410 0 0 {name=l66 lab=vss}
C {sd_inv_drv.sym} 1040 400 0 0 {name=XB1d4}
C {devices/lab_pin.sym} 980 370 0 0 {name=l67 lab=p1d}
C {devices/lab_pin.sym} 1100 370 0 0 {name=l68 lab=phi1d_m}
C {devices/lab_pin.sym} 1100 390 0 0 {name=l69 lab=vdd}
C {devices/lab_pin.sym} 1100 410 0 0 {name=l70 lab=vss}
C {sd_inv_out.sym} 1300 400 0 0 {name=XB1d5}
C {devices/lab_pin.sym} 1240 370 0 0 {name=l71 lab=phi1d_m}
C {devices/lab_pin.sym} 1360 370 0 0 {name=l72 lab=phi1d}
C {devices/lab_pin.sym} 1360 390 0 0 {name=l73 lab=vdd}
C {devices/lab_pin.sym} 1360 410 0 0 {name=l74 lab=vss}
C {sd_delay.sym} 0 600 0 0 {name=XD2A}
C {devices/lab_pin.sym} -60 570 0 0 {name=l75 lab=n2}
C {devices/lab_pin.sym} 60 570 0 0 {name=l76 lab=q2a}
C {devices/lab_pin.sym} 60 590 0 0 {name=l77 lab=vdd}
C {devices/lab_pin.sym} 60 610 0 0 {name=l78 lab=vss}
C {sd_delay.sym} 260 600 0 0 {name=XD2B}
C {devices/lab_pin.sym} 200 570 0 0 {name=l79 lab=q2a}
C {devices/lab_pin.sym} 320 570 0 0 {name=l80 lab=p2}
C {devices/lab_pin.sym} 320 590 0 0 {name=l81 lab=vdd}
C {devices/lab_pin.sym} 320 610 0 0 {name=l82 lab=vss}
C {sd_delay.sym} 520 600 0 0 {name=XD2C}
C {devices/lab_pin.sym} 460 570 0 0 {name=l83 lab=p2}
C {devices/lab_pin.sym} 580 570 0 0 {name=l84 lab=q2c}
C {devices/lab_pin.sym} 580 590 0 0 {name=l85 lab=vdd}
C {devices/lab_pin.sym} 580 610 0 0 {name=l86 lab=vss}
C {sd_delay.sym} 780 600 0 0 {name=XD2D}
C {devices/lab_pin.sym} 720 570 0 0 {name=l87 lab=q2c}
C {devices/lab_pin.sym} 840 570 0 0 {name=l88 lab=p2d}
C {devices/lab_pin.sym} 840 590 0 0 {name=l89 lab=vdd}
C {devices/lab_pin.sym} 840 610 0 0 {name=l90 lab=vss}
C {sd_inv.sym} 1040 600 0 0 {name=XB21}
C {devices/lab_pin.sym} 980 570 0 0 {name=l91 lab=p2}
C {devices/lab_pin.sym} 1100 570 0 0 {name=l92 lab=phi2_n}
C {devices/lab_pin.sym} 1100 590 0 0 {name=l93 lab=vdd}
C {devices/lab_pin.sym} 1100 610 0 0 {name=l94 lab=vss}
C {sd_inv_drv.sym} 1300 600 0 0 {name=XB22}
C {devices/lab_pin.sym} 1240 570 0 0 {name=l95 lab=phi2_n}
C {devices/lab_pin.sym} 1360 570 0 0 {name=l96 lab=phi2_p}
C {devices/lab_pin.sym} 1360 590 0 0 {name=l97 lab=vdd}
C {devices/lab_pin.sym} 1360 610 0 0 {name=l98 lab=vss}
C {sd_inv_out.sym} 0 800 0 0 {name=XB23}
C {devices/lab_pin.sym} -60 770 0 0 {name=l99 lab=phi2_p}
C {devices/lab_pin.sym} 60 770 0 0 {name=l100 lab=phi2b}
C {devices/lab_pin.sym} 60 790 0 0 {name=l101 lab=vdd}
C {devices/lab_pin.sym} 60 810 0 0 {name=l102 lab=vss}
C {sd_inv_drv.sym} 260 800 0 0 {name=XB24}
C {devices/lab_pin.sym} 200 770 0 0 {name=l103 lab=p2}
C {devices/lab_pin.sym} 320 770 0 0 {name=l104 lab=phi2_m}
C {devices/lab_pin.sym} 320 790 0 0 {name=l105 lab=vdd}
C {devices/lab_pin.sym} 320 810 0 0 {name=l106 lab=vss}
C {sd_inv_out.sym} 520 800 0 0 {name=XB25}
C {devices/lab_pin.sym} 460 770 0 0 {name=l107 lab=phi2_m}
C {devices/lab_pin.sym} 580 770 0 0 {name=l108 lab=phi2}
C {devices/lab_pin.sym} 580 790 0 0 {name=l109 lab=vdd}
C {devices/lab_pin.sym} 580 810 0 0 {name=l110 lab=vss}
C {sd_inv.sym} 780 800 0 0 {name=XB2d1}
C {devices/lab_pin.sym} 720 770 0 0 {name=l111 lab=p2d}
C {devices/lab_pin.sym} 840 770 0 0 {name=l112 lab=phi2d_n}
C {devices/lab_pin.sym} 840 790 0 0 {name=l113 lab=vdd}
C {devices/lab_pin.sym} 840 810 0 0 {name=l114 lab=vss}
C {sd_inv_drv.sym} 1040 800 0 0 {name=XB2d2}
C {devices/lab_pin.sym} 980 770 0 0 {name=l115 lab=phi2d_n}
C {devices/lab_pin.sym} 1100 770 0 0 {name=l116 lab=phi2d_p}
C {devices/lab_pin.sym} 1100 790 0 0 {name=l117 lab=vdd}
C {devices/lab_pin.sym} 1100 810 0 0 {name=l118 lab=vss}
C {sd_inv_out.sym} 1300 800 0 0 {name=XB2d3}
C {devices/lab_pin.sym} 1240 770 0 0 {name=l119 lab=phi2d_p}
C {devices/lab_pin.sym} 1360 770 0 0 {name=l120 lab=phi2db}
C {devices/lab_pin.sym} 1360 790 0 0 {name=l121 lab=vdd}
C {devices/lab_pin.sym} 1360 810 0 0 {name=l122 lab=vss}
C {sd_inv_drv.sym} 0 1000 0 0 {name=XB2d4}
C {devices/lab_pin.sym} -60 970 0 0 {name=l123 lab=p2d}
C {devices/lab_pin.sym} 60 970 0 0 {name=l124 lab=phi2d_m}
C {devices/lab_pin.sym} 60 990 0 0 {name=l125 lab=vdd}
C {devices/lab_pin.sym} 60 1010 0 0 {name=l126 lab=vss}
C {sd_inv_out.sym} 260 1000 0 0 {name=XB2d5}
C {devices/lab_pin.sym} 200 970 0 0 {name=l127 lab=phi2d_m}
C {devices/lab_pin.sym} 320 970 0 0 {name=l128 lab=phi2d}
C {devices/lab_pin.sym} 320 990 0 0 {name=l129 lab=vdd}
C {devices/lab_pin.sym} 320 1010 0 0 {name=l130 lab=vss}
C {sd_inv.sym} 520 1000 0 0 {name=XF1}
C {devices/lab_pin.sym} 460 970 0 0 {name=l131 lab=phi1db}
C {devices/lab_pin.sym} 580 970 0 0 {name=l132 lab=p1d_fb}
C {devices/lab_pin.sym} 580 990 0 0 {name=l133 lab=vdd}
C {devices/lab_pin.sym} 580 1010 0 0 {name=l134 lab=vss}
C {sd_inv.sym} 780 1000 0 0 {name=XF2}
C {devices/lab_pin.sym} 720 970 0 0 {name=l135 lab=phi2db}
C {devices/lab_pin.sym} 840 970 0 0 {name=l136 lab=p2d_fb}
C {devices/lab_pin.sym} 840 990 0 0 {name=l137 lab=vdd}
C {devices/lab_pin.sym} 840 1010 0 0 {name=l138 lab=vss}
