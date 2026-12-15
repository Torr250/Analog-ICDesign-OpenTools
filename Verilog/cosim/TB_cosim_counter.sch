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
ypos1=-0.010991848
ypos2=2.6634558
divy=5
subdivy=1
unity=1
x1=-6e-08
x2=3.4e-07
divx=5
subdivx=1
xlabmag=1.0
ylabmag=1.0
dataset=-1
unitx=1
logx=0
logy=0
color="4 5 6 7 8 9"
node="Counter; a3,a2,a1,a0
rst_a
a3
a2
a1
a0"
digital=1}
B 2 -780 -860 20 -460 {flags=graph
y1=0
y2=2.2
ypos1=0
ypos2=3.3
divy=5
subdivy=1
unity=1
x1=-6e-08
x2=3.4e-07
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
N -1070 330 -1070 360 {lab=vo}
N -1070 360 -830 360 {lab=vo}
N -830 330 -830 360 {lab=vo}
N -910 330 -910 360 {lab=vo}
N -990 330 -990 360 {lab=vo}
N -1130 230 -1070 230 {lab=a0}
N -1070 230 -1070 270 {lab=a0}
N -1130 200 -990 200 {lab=a1}
N -990 200 -990 270 {lab=a1}
N -1130 170 -910 170 {lab=a2}
N -910 170 -910 270 {lab=a2}
N -1130 140 -830 140 {lab=a3}
N -830 140 -830 270 {lab=a3}
N -950 360 -950 440 {lab=vo}
N -950 420 -880 420 {lab=vo}
N -880 420 -880 440 {lab=vo}
N -950 500 -950 520 {lab=0}
N -880 500 -880 520 {lab=0}
N -1620 350 -1620 390 {lab=clk_a}
N -1620 350 -1590 350 {lab=clk_a}
N -1620 200 -1620 240 {lab=rst_a}
N -1620 200 -1590 200 {lab=rst_a}
N -1620 50 -1620 90 {lab=en_a}
N -1620 50 -1590 50 {lab=en_a}
N -1300 160 -1240 160 {lab=en_a}
N -1300 190 -1240 190 {lab=rst_a}
N -1300 220 -1240 220 {lab=clk_a}
C {code_shown.sym} -110 170 0 0 {name=s1 only_toplevel=false value="
* Contador Verilog (d_cosim) controlando un nodo analogico
.tran 0.1n 400n
.control
run
write TB_cosim_counter.raw
.endc
"}
C {res.sym} -1070 300 0 0 {name=R1
value=8k
footprint=1206
device=resistor
m=1}
C {res.sym} -990 300 0 0 {name=R2
value=4k
footprint=1206
device=resistor
m=1}
C {res.sym} -910 300 0 0 {name=R3
value=2k
footprint=1206
device=resistor
m=1}
C {res.sym} -830 300 0 0 {name=R4
value=1k
footprint=1206
device=resistor
m=1}
C {res.sym} -950 470 0 0 {name=R5
value=1k
footprint=1206
device=resistor
m=1}
C {capa.sym} -880 470 0 0 {name=C1
m=1
value=1p
footprint=1206
device="ceramic capacitor"}
C {vsource.sym} -1620 420 0 0 {name=Vclk value="PULSE(0 3.3 1n 100p 100p 10n 20n)" savecurrent=false}
C {vsource.sym} -1620 270 0 0 {name=Vrst1 value="PULSE(3.3 0 45n 100p 100p 1 1)" savecurrent=false}
C {vsource.sym} -1620 120 0 0 {name=Ven value=3.3 savecurrent=false}
C {gnd.sym} -1620 450 0 0 {name=l1 lab=0}
C {gnd.sym} -1620 300 0 0 {name=l2 lab=0}
C {gnd.sym} -1620 150 0 0 {name=l3 lab=0}
C {lab_wire.sym} -1610 50 0 1 {name=p1 sig_type=std_logic lab=en_a}
C {lab_wire.sym} -1610 200 0 1 {name=p2 sig_type=std_logic lab=rst_a}
C {lab_wire.sym} -1610 350 0 1 {name=p3 sig_type=std_logic lab=clk_a}
C {lab_wire.sym} -1270 160 0 0 {name=p4 sig_type=std_logic lab=en_a}
C {lab_wire.sym} -1270 190 0 0 {name=p5 sig_type=std_logic lab=rst_a}
C {lab_wire.sym} -1270 220 0 0 {name=p6 sig_type=std_logic lab=clk_a}
C {lab_wire.sym} -1090 140 0 0 {name=p14 sig_type=std_logic lab=a3}
C {lab_wire.sym} -1090 170 0 0 {name=p15 sig_type=std_logic lab=a2}
C {lab_wire.sym} -1090 200 0 0 {name=p16 sig_type=std_logic lab=a1}
C {lab_wire.sym} -1090 230 0 0 {name=p17 sig_type=std_logic lab=a0}
C {gnd.sym} -950 520 0 0 {name=l4 lab=0}
C {gnd.sym} -880 520 0 0 {name=l5 lab=0}
C {lab_wire.sym} -910 420 0 1 {name=p18 sig_type=std_logic lab=vo}
C {code_shown.sym} -110 350 0 0 {name=s2 only_toplevel=false value="
* Definicion de la interfaz analogico digital
Abr_in [clk_a rst_a en_a] [clk_d rst_d en_d] adcb
Acnt [clk_d rst_d en_d] [count3 count2 count1 count0] null counter_4b
Abr_out [count3 count2 count1 count0] [a3 a2 a1 a0] dacb

* Modelos de adc_bridge y dac_bridge
.model adcb adc_bridge(in_low=1.65 in_high=1.65)
.model dacb dac_bridge(out_low=0 out_high=3.3 t_rise=200p t_fall=200p)
.model counter_4b d_cosim simulation=\\"/counter_4b.so\\" *path to .so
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
