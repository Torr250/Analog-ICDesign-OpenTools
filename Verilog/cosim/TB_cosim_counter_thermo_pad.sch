v {xschem version=3.4.8RC file_version=1.3}
G {}
K {}
V {}
S {}
F {}
E {}
B 2 -780 -430 20 -30 {flags=graph
y1=0
y2=3.3
ypos1=0
ypos2=3.3
divy=5
subdivy=1
unity=1
x1=0
x2=4e-07
divx=5
subdivx=1
xlabmag=1.0
ylabmag=1.0
dataset=-1
unitx=1
logx=0
logy=0
color="4 5 6 4 4 4"
node="Counter; d3,d2,d1,d0
rst_a
Thermo; a14,a13,a12,a11,a10,a9,a8,a7,a6,a5,a4,a3,a2,a1,a0
a11
a10
a9"
digital=1}
B 2 -780 -860 20 -460 {flags=graph
y1=0
y2=3.1
ypos1=0
ypos2=3.3
divy=5
subdivy=1
unity=1
x1=0
x2=4e-07
divx=5
subdivx=1
xlabmag=1.0
ylabmag=1.0
dataset=-1
unitx=1
logx=0
logy=0
color=4
node=vo
digital=0}
N -1620 350 -1620 390 {lab=clk_a}
N -1620 350 -1590 350 {lab=clk_a}
N -1620 200 -1620 240 {lab=rst_a}
N -1620 200 -1590 200 {lab=rst_a}
N -1620 50 -1620 90 {lab=en_a}
N -1620 50 -1590 50 {lab=en_a}
N -1210 260 -1210 290 {lab=vo}
N -970 260 -970 290 {lab=vo}
N -1050 260 -1050 290 {lab=vo}
N -1130 260 -1130 290 {lab=vo}
N -1210 160 -1210 200 {lab=a0}
N -1090 290 -1090 370 {lab=vo}
N -1090 350 -1020 350 {lab=vo}
N -1020 350 -1020 370 {lab=vo}
N -1090 430 -1090 450 {lab=0}
N -1020 430 -1020 450 {lab=0}
N -890 260 -890 290 {lab=vo}
N -650 260 -650 290 {lab=vo}
N -730 260 -730 290 {lab=vo}
N -810 260 -810 290 {lab=vo}
N -570 260 -570 290 {lab=vo}
N -330 260 -330 290 {lab=vo}
N -410 260 -410 290 {lab=vo}
N -490 260 -490 290 {lab=vo}
N -250 260 -250 290 {lab=vo}
N -170 260 -170 290 {lab=vo}
N -90 260 -90 290 {lab=vo}
N -1210 290 -90 290 {lab=vo}
N -1230 160 -1210 160 {lab=a0}
N -1130 160 -1130 200 {lab=a1}
N -1150 160 -1130 160 {lab=a1}
N -1050 160 -1050 200 {lab=a2}
N -1070 160 -1050 160 {lab=a2}
N -970 160 -970 200 {lab=a3}
N -990 160 -970 160 {lab=a3}
N -890 160 -890 200 {lab=a4}
N -910 160 -890 160 {lab=a4}
N -810 160 -810 200 {lab=a5}
N -830 160 -810 160 {lab=a5}
N -730 160 -730 200 {lab=a6}
N -750 160 -730 160 {lab=a6}
N -650 160 -650 200 {lab=a7}
N -670 160 -650 160 {lab=a7}
N -570 160 -570 200 {lab=a8}
N -590 160 -570 160 {lab=a8}
N -490 160 -490 200 {lab=a9}
N -510 160 -490 160 {lab=a9}
N -410 160 -410 200 {lab=a10}
N -430 160 -410 160 {lab=a10}
N -330 160 -330 200 {lab=a11}
N -350 160 -330 160 {lab=a11}
N -250 160 -250 200 {lab=a12}
N -270 160 -250 160 {lab=a12}
N -170 160 -170 200 {lab=a13}
N -190 160 -170 160 {lab=a13}
N -90 160 -90 200 {lab=a14}
N -110 160 -90 160 {lab=a14}
C {code_shown.sym} 200 -220 0 0 {name=Netlist only_toplevel=false value="
* Contador Verilog (d_cosim) controlando un nodo analogico
.tran 0.1n 400n
.control
run
write TB_cosim_counter_thermo_pad.raw vo clk_a rst_a d0 d1 d2 d3 a0 a1 a2 a3 a4 a14
eprvcd clk_d rst_d en_d pad0 pad1 pad2 pad3 count3 count2 count1 count0 thermo14 thermo13 thermo12 thermo11 thermo10 thermo9 thermo8 thermo7 thermo6 thermo5 thermo4 thermo3 thermo2 thermo1 thermo0 > dig.vcd
.endc
"}
C {vsource.sym} -1620 420 0 0 {name=Vclk value="PULSE(0 3.3 1n 100p 100p 10n 20n)" savecurrent=false}
C {vsource.sym} -1620 270 0 0 {name=Vrst1 value="PULSE(0 3.3 45n 100p 100p 100n 2)" savecurrent=false}
C {vsource.sym} -1620 120 0 0 {name=Ven value=3.3 savecurrent=false}
C {gnd.sym} -1620 450 0 0 {name=l1 lab=0}
C {gnd.sym} -1620 300 0 0 {name=l2 lab=0}
C {gnd.sym} -1620 150 0 0 {name=l3 lab=0}
C {lab_wire.sym} -1610 50 0 1 {name=p1 sig_type=std_logic lab=en_a}
C {lab_wire.sym} -1610 200 0 1 {name=p2 sig_type=std_logic lab=rst_a}
C {lab_wire.sym} -1610 350 0 1 {name=p3 sig_type=std_logic lab=clk_a}
C {code_shown.sym} 200 -40 0 0 {name=Cosim_Interface  only_toplevel=false value="
* Definicion de la interfaz analogico digital
* Bridge in Analog -> Digital
Abr_in 
+ [clk_a rst_a en_a] 
+ [clk_d rst_d en_d] 
+  adcb

* Top del dominio Digital
Acnt 
+ [clk_d rst_d en_d] 
+ [pad0 pad1 pad2 pad3 count3 count2 count1 count0 thermo14 thermo13 thermo12 thermo11 thermo10 
+  thermo9 thermo8 thermo7 thermo6 thermo5 thermo4
+  thermo3 thermo2 thermo1 thermo0] 
+  null counter_thermo_pad_4b

* Bridge out Digital-> Analogico
Abr_out 
+ [count3 count2 count1 count0 thermo14 thermo13 thermo12 thermo11 thermo10 
+  thermo9 thermo8 thermo7 thermo6 thermo5 thermo4
+  thermo3 thermo2 thermo1 thermo0] 
+ [d3 d2 d1 d0 
+  a14 a13 a12 a11 a10 
+  a9 a8 a7 a6 a5 a4 a3 
+  a2 a1 a0] 
+  dacb

* Modelos de adc_bridge y dac_bridge
.model adcb adc_bridge(in_low=1.65 in_high=1.65 rise_delay=1n fall_delay=1n)
.model dacb dac_bridge(out_low=0 out_high=3.3 t_rise=1n t_fall=1n)
.model counter_thermo_pad_4b d_cosim simulation=\\"/counter_thermo_pad_4b.so\\" *path to .so
"}
C {devices/launcher.sym} -1305 -55 0 0 {name=h4 
descr="Select arrow and 
Ctrl-Left-Click to load/unload
simulation .raw file" 
tclcommand="
xschem raw_read $netlist_dir/[file tail [file rootname [xschem get current_name]]].raw
"
}
C {devices/launcher.sym} -1310 -120 0 0 {name=h2
descr="Annotate OP" 
tclcommand="set show_hidden_texts 1; xschem annotate_op"
}
C {res.sym} -1210 230 0 0 {name=R1
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -1130 230 0 0 {name=R2
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -1050 230 0 0 {name=R3
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -970 230 0 0 {name=R4
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -1090 400 0 0 {name=R5
value=1k
footprint=1206
device=resistor
m=1}
C {capa.sym} -1020 400 0 0 {name=C1
m=1
value=1p
footprint=1206
device="ceramic capacitor"}
C {gnd.sym} -1090 450 0 0 {name=l4 lab=0}
C {gnd.sym} -1020 450 0 0 {name=l5 lab=0}
C {lab_wire.sym} -1050 350 0 1 {name=p18 sig_type=std_logic lab=vo}
C {res.sym} -890 230 0 0 {name=R6
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -810 230 0 0 {name=R7
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -730 230 0 0 {name=R8
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -650 230 0 0 {name=R9
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -570 230 0 0 {name=R10
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -490 230 0 0 {name=R11
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -410 230 0 0 {name=R12
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -330 230 0 0 {name=R13
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -250 230 0 0 {name=R14
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -170 230 0 0 {name=R15
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -90 230 0 0 {name=R16
value=1k
footprint=1206
device=resistor
m=1}
C {lab_wire.sym} -1220 160 0 0 {name=p7 sig_type=std_logic lab=a0}
C {lab_wire.sym} -1140 160 0 0 {name=p4 sig_type=std_logic lab=a1}
C {lab_wire.sym} -1060 160 0 0 {name=p5 sig_type=std_logic lab=a2}
C {lab_wire.sym} -980 160 0 0 {name=p6 sig_type=std_logic lab=a3}
C {lab_wire.sym} -900 160 0 0 {name=p8 sig_type=std_logic lab=a4}
C {lab_wire.sym} -820 160 0 0 {name=p9 sig_type=std_logic lab=a5}
C {lab_wire.sym} -740 160 0 0 {name=p10 sig_type=std_logic lab=a6}
C {lab_wire.sym} -660 160 0 0 {name=p11 sig_type=std_logic lab=a7}
C {lab_wire.sym} -580 160 0 0 {name=p12 sig_type=std_logic lab=a8}
C {lab_wire.sym} -500 160 0 0 {name=p13 sig_type=std_logic lab=a9}
C {lab_wire.sym} -420 160 0 0 {name=p14 sig_type=std_logic lab=a10}
C {lab_wire.sym} -340 160 0 0 {name=p15 sig_type=std_logic lab=a11}
C {lab_wire.sym} -260 160 0 0 {name=p16 sig_type=std_logic lab=a12}
C {lab_wire.sym} -180 160 0 0 {name=p17 sig_type=std_logic lab=a13}
C {lab_wire.sym} -100 160 0 0 {name=p19 sig_type=std_logic lab=a14}
