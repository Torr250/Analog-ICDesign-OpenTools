#!/usr/bin/env python3
"""gen_walk.py N STYLE  -> walk_<v|s><N>.v and TB_walk_<v|s><N>.spice
Walking-one shift register: output bit i first rises in clock cycle i+1, so EVERY output bit has its own
first event at a different time. STYLE: r = like s but the 1 walks the other way (first event on q<N-1>, index 0); v = one vector q[N-1:0], s = N scalar outputs q<N-1>..q0, w = two vectors a[N/2-1:0], b[N/2-1:0]."""
import sys
N, st = int(sys.argv[1]), sys.argv[2]
m = f"walk_{st}{N}"
names = [f"q{i}" for i in range(N - 1, -1, -1)]
if st == "v":
    ports, decl = f"output [{N-1}:0] q", f"  reg [{N-1}:0] sr;\n  assign q = sr;\n"
elif st == "w":
    h = N // 2
    ports = f"output [{h-1}:0] a, output [{N-h-1}:0] b"
    decl = f"  reg [{N-1}:0] sr;\n  assign a = sr[{N-1}:{N-h}];\n  assign b = sr[{N-h-1}:0];\n"
    names = [f"a{i}" for i in range(h - 1, -1, -1)] + [f"b{i}" for i in range(N - h - 1, -1, -1)]
else:      # s or r: scalar outputs
    ports = "output " + ", ".join(f"q{i}" for i in range(N - 1, -1, -1))
    decl = f"  reg [{N-1}:0] sr;\n  assign {{{','.join(f'q{i}' for i in range(N-1,-1,-1))}}} = sr;\n"
upd = (f"(sr == {N}'d0) ? {N}'d1 : (sr << 1)" if st != "r" else f"(sr == {N}'d0) ? ({N}'d1 << {N-1}) : (sr >> 1)")
open(m + ".v", "w").write(f"""module {m}(input clk, rst, en, {ports});
{decl}  always @(posedge clk)
    if (rst) sr <= {N}'d0;
    else if (en) sr <= {upd};
endmodule
""")
bits = " ".join(names)
tstop = (N + 3) * 20
open(f"TB_{m}.spice", "w").write(f"""* walking-one test, N={N}, style {st}
Vclk clk_a 0 PULSE(0 3.3 1n 100p 100p 10n 20n)
Vrst rst_a 0 0
Ven en_a 0 3.3
.tran 0.1n {tstop}n
.control
run
eprvcd clk_d rst_d en_d {bits} > dig_{m}.vcd
.endc
Abr_in [clk_a rst_a en_a] [clk_d rst_d en_d] adcb
Acnt [clk_d rst_d en_d]
+ [{bits}]
+ null {m}
.model adcb adc_bridge(in_low=1.65 in_high=1.65 rise_delay=1n fall_delay=1n)
.model {m} d_cosim simulation="/foss/designs/gf180mcuD/analog/cosim/{m}.so"
.end
""")
