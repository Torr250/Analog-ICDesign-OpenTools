Reproducer: d_cosim loses the first transition of one output bit (ngspice 46)

walk_s13.v            13-bit walking-one shift register, 13 scalar outputs (the digital block)
walk_s13.cir          netlist: clock, A->D bridge, d_cosim instance, eprvcd dump of all digital nets
count_transitions.py  prints the transitions of every q* net from dig.vcd
build_cosim.sh        manual replacement for "ngspice vlnggen" (needed with the 46 release, see ticket #843)
sweep_ngspice46.txt   results for N = 8..64 scalar outputs (walk_s<N>), ngspice 46
gen_walk.py           generates the walk_* designs and netlists used in the sweep (python3 gen_walk.py N s)
cosim_verify.py       re-simulates the Verilog with Verilator and compares every output bit (used for the sweep)

Steps
  1. Build:   ngspice vlnggen walk_s13.v        (or: bash build_cosim.sh walk_s13.v)
  2. Run:     ngspice -b walk_s13.cir           (the .so is loaded from ./walk_s13.so, run from this folder)
  3. Check:   python3 count_transitions.py dig.vcd

Expected: every q* bit rises once (q0 at ~3.07 ns, q1 at ~23.07 ns, ... q12 at ~243.07 ns) and falls 20 ns later.
Observed in ngspice 46: the first transition of output bit q9 (index 3 in the output list) is missing.
Not observed with ngspice 42 (Verilator 5.020).
