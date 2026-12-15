# Verilog co-simulation in ngspice (`d_cosim` + Verilator) with Xschem

How to prepare, configure and run mixed-signal simulations in which a Verilog block runs inside ngspice, using the gf180mcuD PDK in IIC-OSIC-TOOLS. It also records the problems found along the way, with workarounds, and one open bug in ngspice 46.

Tested with: ngspice 46 and Verilator 5.046 (IIC-OSIC-TOOLS container), Xschem, Icarus Verilog for plain Verilog testbenches. Some of the diagnostics were reproduced on ngspice 42; where a behaviour was observed only in one version, the text says so.

---

## 1. Overview

```
analog nodes ──> adc_bridge ──> d_cosim (Verilator .so) ──> dac_bridge ──> analog nodes
 (clk_a, rst_a)   (A→D)         counter_thermo_4b.so         (D→A)        (d0..d3, a0..a14)
```

- The Verilog module is compiled by Verilator into a shared library (`.so`). ngspice loads it through the `d_cosim` XSPICE code model.
- `adc_bridge` and `dac_bridge` only translate levels. They do not hold any logic.
- Each `d_cosim` instance is one Verilog **top** module. Everything digital goes into that one top module (see 7.3).

## 2. Folder layout

```
cosim/
├── README.md               # quick start
├── counter_4b.v            # sub-module
├── thermo_4b.v             # sub-module
├── counter_thermo_4b.v     # top module without pads (shows the ngspice 46 problem, 7.9)
├── counter_thermo_pad_4b.v # top module with four pad outputs (the one to use) -> counter_thermo_pad_4b.so
├── counter_4b_tb.v, counter_thermo_4b_tb.v, counter_thermo_pad_4b_tb.v   # plain Verilog testbenches (Icarus), the reference
├── build_cosim.sh          # replaces "ngspice vlnggen" (see 7.1)
├── TB_cosim_counter.sch / .spice                # counter only
├── TB_cosim_counter_thermo_pad.sch / .spice     # counter + thermometer with pads
├── check_vcd.py            # prints the first transitions of count0..count3 from a .vcd
├── cosim_verify.py         # output order, N sweep lookup and automatic check against a Verilator reference
├── wave.py                 # .raw viewer (see docs/wave_guide.md)
├── docs/                   # this guide, wave guides, ngspice bug report drafts
└── issues/ngspice46_lost_first_transition/      # reproducer, sweep data, gen_walk.py
```

Do not commit generated files: `*_obj_dir/`, `*.so`, `*.raw`, `*.vcd`. Rebuild the `.so` every time a `.v` file changes.

## 3. Step by step

### 3.1 Write and check the Verilog

Rules for the **top** module:

- Inputs must be **scalar** (`input clk, rst, en`). Do not use input buses (see 7.4).
- Outputs may be vectors or scalars, but keep each vector at 32 bits or less (7.10) and read 4.2 and 7.8 before choosing port order.
- Use lowercase module and file names (see 7.2).

Always check the logic with a plain Verilog testbench first, and keep that waveform as the reference:

```bash
iverilog -o counter_thermo_4b_tb counter_thermo_4b_tb.v counter_thermo_4b.v counter_4b.v thermo_4b.v
vvp counter_thermo_4b_tb
gtkwave counter_thermo_4b_tb.vcd
verilator --lint-only -Wall counter_thermo_4b.v counter_4b.v thermo_4b.v
```

### 3.2 Build the `.so`

```bash
bash build_cosim.sh counter_thermo_4b.v counter_4b.v thermo_4b.v
```

- The first argument is the top module file. The rest are the other `.v` files it needs.
- The script also generates `<top>_obj_dir/inputs.h` and `outputs.h`. **These two files define the port order that ngspice sees.** Read `outputs.h` after every build (see 4.2).
- The script finds `verilator_shim.cpp` with `find /foss /usr/share /usr/local -name verilator_shim.cpp`.
- If the script has no execute permission, call it with `bash`.

### 3.3 Write the netlist

Minimal structure (this is what Xschem should end up producing):

```spice
* Analog stimuli
Vclk  clk_a 0 PULSE(0 3.3 1n 100p 100p 10n 20n)
Vrst1 rst_a 0 PULSE(0 3.3 45n 100p 100p 100n 2)
Ven   en_a  0 3.3

* Analog -> digital
Abr_in [clk_a rst_a en_a] [clk_d rst_d en_d] adcb

* Digital top module (one d_cosim, inputs first, then outputs, then "null", then the model)
Acnt [clk_d rst_d en_d]
+ [count3 count2 count1 count0 thermo14 thermo13 ... thermo1 thermo0]
+ null counter_thermo_4b

* Digital -> analog
Abr_out [count3 count2 count1 count0 thermo14 ... thermo0]
+ [d3 d2 d1 d0 a14 ... a0] dacb

.model adcb adc_bridge(in_low=1.65 in_high=1.65)
.model dacb dac_bridge(out_low=0 out_high=3.3 t_rise=200p t_fall=200p)
.model counter_thermo_4b d_cosim simulation="/absolute/path/to/counter_thermo_4b.so"
```

- Use an **absolute** path in `simulation=`. Lowercase it (7.2).
- The order of nodes in `Acnt` must match the order in `outputs.h`, not the order written in the `.v` file (4.2).

### 3.4 Run

```bash
ngspice -b TB_cosim_counter_thermo.spice
```

In a `.control` block:

```spice
.tran 0.1n 400n
.control
run
write TB_cosim_counter_thermo.raw vo clk_a rst_a d0 d1 d2 d3 a0 a1 a2 a3 a4
eprvcd count3 count2 count1 count0 thermo0 thermo1 > dig.vcd
.endc
```

- Give `write` an explicit list of vectors. Without a list, ngspice writes every vector (including duplicates) and the file gets very large.
- Digital nets that only live inside the cosimulator (`count*`, `thermo*`) are **not** in the `.raw`. Only the analog side of the DAC (`d*`, `a*`, `vo`, ...) is saved. Use `eprvcd` to dump digital nets to a `.vcd`:

```bash
gtkwave dig.vcd
python3 check_vcd.py dig.vcd      # first transitions of count0..count3
```

- Inside `.control`, use `{$val}` in file names: `write rc_R{$val}.raw`. A plain `$val.raw` is read as the variable `val.raw`.

### 3.5 View the analog result

```bash
python3 wave.py TB_cosim_counter_thermo.raw 'v(d0)' 'v(d1)' 'v(d2)' 'v(d3)' 'v(vo)'
```

See `docs/wave_guide.md` for buses (`--bus d=d3,d2,d1,d0`), cursors, measures and sweeps.

### 3.6 Check the result automatically (`cosim_verify.py`)

```bash
bash build_cosim.sh top.v sub1.v sub2.v
python3 cosim_verify.py ports top            # output-bit order, N, and what the N sweep found (7.9)
```

For `verify`, dump the digital **inputs and all outputs** of the top module to a `.vcd` in the netlist:

```spice
eprvcd clk_d rst_d en_d count3 count2 count1 count0 thermo14 ... thermo0 > dig.vcd
```

```bash
ngspice -b TB_top.spice
python3 cosim_verify.py verify top.v sub1.v sub2.v --vcd dig.vcd
```

`verify` re-simulates the Verilog with Verilator, driven by the same input waveforms ngspice saw (taken from `dig.vcd`), and compares every output bit. It reports lost or extra events per bit and returns exit code 1 on a mismatch. Output net names must equal the bit names in `outputs.h`. Input nets are looked up as `<port>_d` and then `<port>`; override with `--in port=net`. The common delay between ngspice and the reference is estimated and reported (about 1 ns here, from the bridge delay), and events are matched within `--tol` ps (default 100).

Note: the reference uses Verilator, so uninitialised registers start at 0, as in the `.so`. Icarus would start them at `x`.

## 4. How ngspice sees the ports

### 4.1 Bits

The shim flattens every vector into single bits. **Output bits are listed MSB first**, so `output [3:0] count` is seen as `count3 count2 count1 count0`. Input bits are also taken MSB first.

### 4.2 Port order

Verilator writes the ports into its header grouped by size, not in declaration order. With `output [3:0] count` and `output [14:0] thermo` this happens to give `count` then `thermo`, but it is not guaranteed in general. Ports that are scalars or vectors of up to 8 bits come first (`VL_OUT8`), then 16 bits, 32 bits and so on. Within the same class the declaration order is kept (observed).

After each build, treat `<top>_obj_dir/outputs.h` as the reference. Example:

```
VL_DATA(8,pad,0,0)  VL_DATA(8,count,3,0)  VL_DATA(16,thermo,14,0)
```

means the output list is `pad count3 count2 count1 count0 thermo14 ... thermo0`. The helper `gen_netlist.py` used in the investigation builds this list automatically.

## 5. Xschem

- A `device_model` attribute in a symbol loses the last `@variable` and the text after it, so the `.model` line gets truncated in the netlist. Put the `.model` lines in a code block (`code_shown`) and leave only the model name (`adcb`, `dacb`) in the symbols.
- A literal `.end` inside a code block truncates the netlist. Do not write `.end` there.
- Check the generated netlist (it is written next to the schematic) before blaming the simulator. Wrong net order and truncated `.model` lines were both found there.

## 6. Quick checklist

1. The Verilog testbench passes and its waveform looks right.
2. `verilator --lint-only -Wall` is clean.
3. Module and file names are lowercase, the `.so` path is absolute.
4. A single top module is used (one `d_cosim`).
5. Top-level inputs are scalar.
6. `.so` rebuilt after the last edit.
7. Netlist node order matches `outputs.h`.
8. `write` has an explicit vector list; every output vector is 32 bits or less.
9. `python3 cosim_verify.py verify …` reports that all output bits match (3.6, 7.9). This is the check that matters: the lost-first-transition problem cannot be predicted from N alone.

## 7. Problems found

### 7.1 `ngspice vlnggen` fails in ngspice 46

`vlnggen` lowercases the options it passes to Verilator, and Verilator 5.046 rejects them. `ngspice vlnggen module.v` therefore fails. This is ngspice ticket #843 (Verilator rejects `--mdir`, the lowercased `-Mdir`); it is fixed in the repository and expected in ngspice 47. Until then use the manual script `build_cosim.sh`, which performs the same steps: Verilator to C++, generation of `inputs.h`/`outputs.h`/`inouts.h`, compilation with `verilator_shim.cpp` and `verilator_main.cpp`, and linking into a shared library.

For the Icarus flow (`ivlng`): in this container the ngspice ≥ 42 `ivlng` is a non-functional stub. Use Verilator.

### 7.2 ngspice lowercases the netlist, including the `.so` path

Observed in ngspice 42: a model called `var_H` with `simulation="…/var_H.so"` fails with `cannot open shared object file` for `var_h.so`. Use lowercase file and module names everywhere. If a simulation silently produces no digital activity, read the `.log` first.

### 7.3 Two `d_cosim` instances segfault

Two `d_cosim` instances in one netlist crash ngspice (seen in 42, and reported by the user in 46). It happens even with two instances of the same `.so` and independent signal chains. ngspice prints `Duplicate value 1 in cm_irreversible() for instance …` before the crash. A symbol clash between the two `.so` files was ruled out. The crash is inside the ngspice binary.

Workaround: put all digital logic into one top Verilog module with one `.so` and one `d_cosim` instance. Build it with all sub-module files as arguments of `build_cosim.sh`.

### 7.4 Input buses in the shim

In the ngspice 42 shim source, clearing an input bit uses `&= (1<<n)` instead of `&= ~(1<<n)`, so input buses misbehave. Keep top-level inputs scalar. Output buses are fine. This is ngspice ticket #686, closed-fixed in ngspice 44, so the 46 shim should not have it. Scalar inputs remain the safe choice.

### 7.5 Duplicate vectors in the `.raw`

ngspice can write the same vector several times (for example `i(abr_out)` four times) and `spicelib` rejects the file. `wave.py` renames them `name#1`, `name#2`… on a temporary copy. Using a `write` with an explicit list avoids it.

### 7.6 Digital nets are not in the `.raw`

See 3.4. Use `eprvcd` for digital nets.

### 7.7 Bridge thresholds

The A→D bridge uses `in_low=1.65 in_high=1.65` for a 3.3 V supply. Bridge delays (`rise_delay`, `fall_delay`, `t_rise`, `t_fall`) do not affect the problem in 7.9; this was tested with 1 ns.

### 7.8 Multiple files in one top module

`build_cosim.sh top.v sub1.v sub2.v` — pass every `.v` the top depends on, otherwise Verilator reports multiple top modules or missing modules. Do not add files the top does not use (Verilator then reports `MULTITOP`).

### 7.9 OPEN: ngspice 46 loses the first transition of one output bit

**Symptom.** In ngspice 46 the first transition of one output bit never reaches ngspice. Later transitions of the same bit arrive correctly, so the simulation continues with correct values afterwards. In the counter + thermometer top module the lost event is the first rise of `count0` (expected at ≈3.1 ns); `count0` first appears at 43.1 ns. The thermometer output derived from the same value does change, so the Verilog logic is right. The loss is visible in the `eprvcd` dump, so it happens **before** the DAC bridge. Bridge delays are irrelevant (tested with 1 ns). A plain Verilog testbench shows the correct sequence.

**Where it was and wasn't observed.** Observed in the user's ngspice 46 (IIC-OSIC-TOOLS). Not reproduced in ngspice 42 with the same `.so` files and netlists. A reset pulse in the middle of the run (the first workaround) hides the symptom; it does not fix it.

**Sweep.** A walking-one shift register (each output bit has its own first transition, at a different time) with N scalar outputs, N = 8 … 64, checked with `cosim_verify.py verify`. *Output index* is the position of the bit in the list from `outputs.h` (MSB first, starting at 0).

| N | Output index that lost its first transition |
|---|---|
| 8, 10, 11, 15, 16, 31, 32, 36 … 45 | none |
| 9, 12 … 14, 17 … 30 | 3 |
| 33 … 35 | 25 |
| 46 | 27 |
| 47 | 15 |
| 48, 49 | 13 |
| 50, 51 | 19 |
| 52, 53 | 17 |
| 54 | 19 |
| 55 | 15 |
| 56, 57 | 5 |
| 58 | 3 |
| 59 | 11 |
| 60, 61 | 13 |
| 62 | 11 |
| 63 | 7 |
| 64 | 5 |

**Observations.**

- Exactly one bit is affected for a given design. The affected index was always odd (3, 5, 7, 11, 13, 15, 17, 19, 25, 27 and 35 in one case).
- It depends on N, but not as a simple rule: N = 17 … 30 all give index 3, while N = 15, 16, 31 and 32 give nothing, and from N = 46 the index changes with N. Several consecutive pairs (48/49, 50/51, 52/53, 56/57, 60/61) share the same index.
- It also depends on how the outputs are grouped: N = 64 gave index 5 with 64 scalar outputs, index 35 with two 32-bit vectors, and no additional lost bit with one 64-bit vector (that one has the separate problem in 7.10).
- It does not depend on the direction in which the 1 walks, nor on the time of the first event, nor on whether the ports are scalar or vectors up to 32 bits (N = 20, 24 and 28 behave the same with one vector and with scalars). Earlier tests with a counter and constant outputs gave the same index 3 for N = 13 … 19, and a bit at index 3 lost its first rise even after other bits had changed.
- The sweep does not predict other designs. For N = 12 the walking-one design lost index 3, but an earlier counter with 8 constant outputs did not.
- With four constant pad outputs declared first (N = 23, `count0` at index 7) all 23 bits matched the Verilog reference in ngspice 46.

The cause inside `d_cosim` or the shim is not known; the ngspice 46 source was not read. A report for the ngspice tracker is in `docs/ngspice_bug_report.md`; no existing ticket for this problem was found (searched December 2026). The irregular dependence on N is the kind of behaviour expected when an array is read before it is initialised, but that is only a guess.

**What to do.**

1. Run `cosim_verify.py verify` on every design (3.6). It is the only reliable check, because the problem depends on the design.
2. If a bit differs at output index k, declare unused scalar outputs (pads) so that a constant pad sits at index k of the final layout, then rebuild. Adding outputs changes N and can move the problem, so run `verify` again until it reports no mismatch. For the counter + thermometer design, four pads first work:

```verilog
module counter_thermo_pad_4b(
  input clk, rst, en,
  output pad0, pad1, pad2, pad3,   // unused, they only occupy indices 0..3
  output [3:0] count,
  output [14:0] thermo);
  assign {pad0, pad1, pad2, pad3} = 4'b0;
  counter_4b u_cnt(.clk(clk), .rst(rst), .en(en), .count(count));
  thermo_4b  u_thm(.bin(count), .thermo(thermo));
endmodule
```

   `outputs.h` then gives `pad0 pad1 pad2 pad3 count3 … count0 thermo14 … thermo0` (N = 23). In the netlist put `pad0 … pad3` first in the `Acnt` output list and leave them out of `Abr_out`.
3. Applying the reset a second time also hides it, but only if every affected bit returns to the same value and nothing is measured before. Prefer 1 and 2.

**Minimal reproducer** (13 outputs; fails in ngspice 46, `count0` at index 3). Verilog:

```verilog
module var_c3(input clk, rst, en,
  output x8, x7, x6, count0, x5, x4, x3, x2, x1, x0, count3, count2, count1);
  wire [3:0] c;
  counter_4b u_cnt(.clk(clk), .rst(rst), .en(en), .count(c));
  assign {count3,count2,count1,count0} = c;
  assign {x8,x7,x6,x5,x4,x3,x2,x1,x0} = 9'd0;
endmodule
```

with the counter from `counter_4b.v` (synchronous reset, enable, `count` output), clock 20 ns period, `en` tied high, `.tran 0.1n 400n`, and `eprvcd count3 count2 count1 count0 > out.vcd`. Expected: `count0` rises at ≈3.1 ns. In the affected ngspice 46 it first rises at 43.1 ns. The walking-one designs of the sweep are generated by `issues/ngspice46_lost_first_transition/gen_walk.py N s`. The reproducer for the tracker is in the same folder.

### 7.10 Vector outputs wider than 32 bits

In the shim, the output scan tests each bit with `topp->name & (1 << i)`, a 32-bit integer shift. With a single output vector of more than 32 bits, bits 31 and above are read wrongly (seen in ngspice 42 and 46: N = 33, 40 and 64 as one vector gave wrong values for `q31` and above). Keep every output vector at 32 bits or less, or use scalar ports or several vectors.

### 7.11 `eprvcd` argument limit

`eprvcd` accepts at most 93 arguments (ngspice 42). With three inputs, `verify` can dump up to about 90 output bits. Not checked in 46.

## 8. Reference commands

```bash
# build
bash build_cosim.sh top.v sub1.v sub2.v
# inspect port order
cat top_obj_dir/outputs.h
# simulate
ngspice -b TB_top.spice
# digital view
gtkwave dig.vcd
python3 check_vcd.py dig.vcd
# analog view
python3 wave.py TB_top.raw 'v(d0)' 'v(d1)' 'v(vo)'
```

## 9. Sources

- ngspice Verilog co-simulation notes: https://ngspice.sourceforge.io/docs/others/Verilog-CoSim.pdf
- `cosim.h` (co-simulator interface, `Cosim_method`): mirror at https://git.bibbit.duckdns.org/epilectrik/pyNgSpice/src/commit/f4c7202130e32677e57d42cbcf9210514928143d/src/include/ngspice/cosim.h
- Shim and examples: `src/xspice/verilog/` and `examples/xspice/verilator` in the ngspice source tree.
