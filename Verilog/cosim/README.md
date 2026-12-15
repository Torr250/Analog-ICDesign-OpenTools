# Verilog co-simulation in ngspice (`d_cosim` + Verilator)

A 4-bit counter and a binary-to-thermometer encoder written in Verilog, compiled with Verilator and
co-simulated inside ngspice with the gf180mcuD PDK (IIC-OSIC-TOOLS). Analog stimuli enter through an
`adc_bridge`, the Verilog runs in a `d_cosim` instance, and the outputs go back to analog nodes through a
`dac_bridge`.

Full documentation, with the problems found and their workarounds: [`docs/cosim_guide.md`](docs/cosim_guide.md).

## Quick start (counter + thermometer, with the pad outputs)

Run everything inside this folder. The netlists load the shared libraries from
`/foss/designs/gf180mcuD/analog/cosim/`; change that path in the `.model` line if your folder is elsewhere
(use an absolute path, lowercase).

```bash
# 1. Verilog reference (plain simulation)
iverilog -o counter_thermo_pad_4b_tb counter_thermo_pad_4b_tb.v counter_thermo_pad_4b.v counter_4b.v thermo_4b.v
vvp counter_thermo_pad_4b_tb

# 2. Build the shared library for ngspice (top module first, then the files it uses)
bash build_cosim.sh counter_thermo_pad_4b.v counter_4b.v thermo_4b.v

# 3. Simulate (writes the analog .raw and the digital dig.vcd)
ngspice -b TB_cosim_counter_thermo_pad.spice

# 4. Check every output bit against a Verilator simulation driven by the same inputs
python3 cosim_verify.py verify counter_thermo_pad_4b.v counter_4b.v thermo_4b.v --vcd dig.vcd

# 5. Look at the analog result
python3 wave.py TB_cosim_counter_thermo_pad.raw 'v(d0)' 'v(d1)' 'v(d2)' 'v(d3)' 'v(vo)'
```

Step 4 must end with `ALL OUTPUT BITS MATCH THE VERILOG REFERENCE`.

The smaller example `TB_cosim_counter.spice` (counter only, `counter_4b.v`) is built the same way:
`bash build_cosim.sh counter_4b.v`.

## Why `counter_thermo_pad_4b` and not `counter_thermo_4b`

With ngspice 46 the first transition of one output bit is lost when the top module has many outputs
(here `count0`, the first rise, in the 19-output `counter_thermo_4b`). The pad version adds four unused,
constant outputs first so that the affected position holds a constant. It matched the Verilog reference in
ngspice 46. Which bit is lost depends on the number of outputs and on the design, so run
`cosim_verify.py verify` on every new design. Details and the sweep that shows this:
`docs/cosim_guide.md` section 7.9 and `issues/ngspice46_lost_first_transition/`.
`counter_thermo_4b.v` is kept as the reference design without pads.

## Files

| File | Purpose |
|---|---|
| `counter_4b.v`, `thermo_4b.v` | Sub-modules |
| `counter_thermo_4b.v` | Top module without pads (shows the ngspice 46 problem) |
| `counter_thermo_pad_4b.v` | Top module with four pad outputs (use this one) |
| `*_tb.v` | Plain Verilog testbenches (Icarus), the reference waveforms |
| `TB_cosim_counter.spice/.sch` | Counter-only netlist and Xschem schematic |
| `TB_cosim_counter_thermo_pad.spice/.sch` | Counter + thermometer with pads (the `.sch` was edited by hand, not opened in Xschem) |
| `build_cosim.sh` | Replacement for `ngspice vlnggen` (broken in ngspice 46) |
| `cosim_verify.py` | Output order, lookup in the sweep, and automatic check against Verilator |
| `check_vcd.py` | Prints the first transitions of `count0..count3` from a `.vcd` |
| `wave.py` | `.raw` viewer, guide in `docs/wave_guide.md` (English) and `docs/wave_guia.md` (Spanish) |
| `docs/` | Co-simulation guide, wave.py guides, draft ngspice bug reports |
| `issues/` | Reproducer and sweep data for the ngspice 46 problem |

Generated files (`*_obj_dir/`, `*.so`, `*.raw`, `*.vcd`) are ignored by Git; rebuild the `.so` after every edit of a `.v` file.
