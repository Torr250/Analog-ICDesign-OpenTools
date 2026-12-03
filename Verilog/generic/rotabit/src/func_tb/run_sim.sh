#!/bin/bash

mkdir sim_tb
iverilog -D SIM -o sim_rtl ../rotabit.v rotabit_tb.v && vvp sim_rtl && mv rotabit_rtl.vcd ./sim_tb && mv sim_rtl ./sim_tb 
