# ngspice bug report: drafts and how to file

## How to file (checked against the ngspice pages, December 2026)

1. **Bug tracker (preferred):** https://sourceforge.net/p/ngspice/bugs/ , button "Create Ticket". Creating a ticket usually needs a free SourceForge account, so log in first. Everything you post there is public.
2. **Before filing**
   - Search the tracker for "d_cosim" and "verilator". Related tickets found: **#686** (vector inputs in the Verilator shim, closed-fixed in ngspice 44) and **#843** (`ngspice vlnggen` broken in 46, fixed in the repository, expected in 47). I found no ticket for the problem below.
   - ngspice asks for the current code from Git if possible; reports about the release are also welcome. Wikipedia lists ngspice 47 as released on 11 August 2026 (confirm on the ngspice site). If your container can run 47 or a Git build, repeat the reproducer there first and say what happened.
3. **What the ngspice page asks you to include:** ngspice version, operating system, a small input file that shows the bug, and the expected output versus the actual output.
4. **Mailing list (optional):** `ngspice-devel` is for discussing whether something is a bug. A tracker report is still needed. You do not need to subscribe just to report.
5. One problem per ticket: Ticket A below is the real one, Ticket B is a separate, smaller problem.

Fill in the items in [brackets] before posting. Attach `repro.zip` (the reproducer folder).

---

## Ticket A

**Title:** d_cosim + Verilator: first transition of one output bit is lost in ngspice 46 (which bit depends on the number of outputs)

**Body:**

### Environment
- ngspice: [paste the first lines of `ngspice -v`], release 46
- Container/OS: [IIC-OSIC-TOOLS release, OS]
- Verilator: 5.046
- Shared library built with the manual steps that `vlnggen` performs (ticket #843 prevents `ngspice vlnggen` from working in 46); the script is in the attachment.
- Not reproduced with ngspice 42 and Verilator 5.020 (separate machine, same Verilog and netlist).
- [Tested with ngspice 47 / Git: yes or no, and result]

### Problem
With a Verilog top module compiled by Verilator and loaded through `d_cosim`, exactly one output bit never delivers its **first** transition to ngspice. Later transitions of the same bit arrive correctly. The affected bit depends on the total number of output bits (N) and, in some cases, on how the outputs are grouped in ports. The loss is already visible on the digital node (`eprvcd`), so it happens before any bridge. Bridge delays make no difference (tested with 1 ns).

### Reproducer
Attached `repro.zip`: a 13-bit walking-one shift register (`walk_s13.v`), 13 scalar outputs. Each output bit rises in its own clock cycle.

```
ngspice vlnggen walk_s13.v       (or: bash build_cosim.sh walk_s13.v)
ngspice -b walk_s13.cir          (run in the same folder)
python3 count_transitions.py dig.vcd
```

Expected: every `q*` bit rises once and falls 20 ns later (`q9` rises at 183.1 ns).
Actual (ngspice 46): the first transition of `q9`, output index 3 in the list ngspice sees (index 0 = first listed output bit), is missing.

The same happens in a real design: a 4-bit counter plus a 15-bit thermometer code (19 outputs). The first rise of `count0` (expected at 3.1 ns) is lost; `count0` first appears at 43.1 ns. A plain Verilog simulation of the same module shows the correct sequence.

### Sweep over N
Same walking-one design with N scalar outputs, N = 8 .. 64, each run compared with a Verilator simulation of the same Verilog driven by the same input waveforms (`cosim_verify.py`, in the attachment). "Index" is the position of the bit in the output list (0 = first).

| N | index whose first transition is lost |
|---|---|
| 8, 10, 11, 15, 16, 31, 32, 36 .. 45 | none |
| 9, 12 .. 14, 17 .. 30 | 3 |
| 33 .. 35 | 25 |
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

Full output: `sweep_ngspice46.txt`.

### Other observations
- Only one bit is affected in each run. The affected index was always odd.
- For several consecutive pairs of N (48/49, 50/51, 52/53, 56/57, 60/61) the index is the same.
- Same result when the 1 walks the other way (first event on the first output bit), and when the clock starts later, so it does not depend on which bit changes first or on the time of the first event.
- Grouping matters: for N = 64, 64 scalar outputs lose index 5, two 32-bit vectors lose index 35.
- A design with a different structure can behave differently at the same N (for example N = 12 lost index 3 in the sweep but not in a counter with eight constant outputs).
- Declaring four unused scalar outputs first in the counter + thermometer design (N = 23) makes every bit match the Verilog simulation. This hides the problem; it does not explain it.
- I have not read the `d_cosim` code, so I do not know the cause. I can test patches.

### Expected behaviour
Every transition of every output bit reaches the ngspice digital node, as in ngspice 42.

---

## Ticket B (separate, smaller)

**Title:** Verilator shim: output vectors wider than 32 bits are read with a 32-bit shift

**Body:**

### Environment
Same as Ticket A.

### Problem
In `verilator_shim.cpp` (checked in the ngspice 42 source; [confirm in the 46 file with `grep -n "1 << i" /foss/tools/ngspice/share/ngspice/scripts/src/verilator_shim.cpp`]), `step()` tests each output bit with `topp->name & (1 << i)`. `1` is an `int`, so for a single output vector of more than 32 bits, bit 31 is sign-extended and bits above 31 wrap around modulo 32. A top module with one output vector `q[N-1:0]` and N > 32 therefore reports wrong values for `q31` and above. Output vectors of 32 bits or less, scalar outputs, and several vectors of at most 32 bits are not affected.

### Reproducer
Attached: the same walking-one design generated with one vector output (`python3 gen_walk.py 33 v`, `python3 gen_walk.py 40 v`, `python3 gen_walk.py 64 v`) and checked with `cosim_verify.py`. In ngspice 46 the bits `q31` and above differ from the Verilog simulation (N = 33: `q32`, `q31`; N = 40: `q39` .. `q31`; N = 64: `q63` .. `q31`).

### Suggested fix
Use a mask of the port's own width, for example `((unsigned long long)1 << i)` for ports up to 64 bits (ports wider than 64 bits are arrays in Verilator and need a different access).
