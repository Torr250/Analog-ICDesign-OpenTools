#!/usr/bin/env python3
"""cosim_verify.py - checks for ngspice d_cosim (Verilator) simulations.

  python3 cosim_verify.py ports TOP
      Reads TOP_obj_dir/outputs.h (after build_cosim.sh) and prints the output-bit order that
      ngspice sees, the total number of output bits N, and warns when the bit at output index 3
      sits in a design with N >= 13 (the ngspice 46 "lost first event" problem, see cosim_guide.md).

  python3 cosim_verify.py verify TOP.v [other.v ...] --vcd dig.vcd [--in clk=clk_d ...] [--tol 100]
      Re-simulates the Verilog with Verilator, driven by the SAME input waveforms that ngspice
      saw (taken from dig.vcd), and compares every output bit with what ngspice reported.
      dig.vcd must be written by eprvcd and contain the digital input nets and ALL output nets:
          eprvcd clk_d rst_d en_d count3 count2 ... > dig.vcd
      Output nets are expected to be named like the bits in outputs.h (count3..count0, thermo14.., pad).
      Input nets default to <port>_d, then <port>; override with --in port=net.
      Exit code 0 = all bits match, 1 = mismatch, 2 = error.
"""
import argparse, os, re, subprocess, sys, tempfile

# ---------------------------------------------------------------- helpers
def read_ports(top, which):
    """Bits in the order ngspice uses (VL_DATA lines of inputs.h / outputs.h, MSB first)."""
    path = f"{top}_obj_dir/{which}.h"
    if not os.path.isfile(path):
        sys.exit(f"{path} not found: build with build_cosim.sh first")
    ports = []   # (name, msb, lsb)
    for ln in open(path):
        g = re.match(r"\s*VL_DATA\((\d*),(\w+),(\d+),(\d+)\)", ln)
        if g:
            ports.append((g.group(2), int(g.group(3)), int(g.group(4))))
    return ports

def bit_names(ports):
    out = []
    for n, msb, lsb in ports:
        if msb == 0 and lsb == 0:
            out.append(n)
        else:
            out += [f"{n}{i}" for i in range(msb, lsb - 1, -1)]
    return out

def parse_vcd(path):
    """-> (changes, initial). changes[name] = [(t_fs, value)], initial[name] = value at t=0.
    Vectors are expanded to name<i> bits. If a name exists in several scopes the shallowest one is used."""
    toks = open(path).read().split()
    scope, vars_ = [], []                       # vars_: (depth, name, width, id)
    i = 0
    while i < len(toks) and toks[i] != "$enddefinitions":
        k = toks[i]
        if k == "$scope": scope.append(toks[i + 2])
        elif k == "$upscope": scope.pop()
        elif k == "$var": vars_.append((len(scope), toks[i + 4], int(toks[i + 2]), toks[i + 3]))
        i += 1
    best = {}
    for d, name, w, vid in vars_:
        if name not in best or d < best[name][0]:
            best[name] = (d, w, vid)
    byid = {}
    for name, (d, w, vid) in best.items():
        byid.setdefault(vid, []).append((name, w))
    chg, init = {}, {}
    for name, (d, w, vid) in best.items():
        for b in ([name] if w == 1 else [f"{name}{j}" for j in range(w - 1, -1, -1)]):
            chg[b] = []; init[b] = None
    t = 0
    while i < len(toks):
        k = toks[i]
        if k.startswith("#"):
            t = int(k[1:]); i += 1
        elif k[0] in "bB" and len(k) > 1:
            val, vid = k[1:], toks[i + 1]; i += 2
            for name, w in byid.get(vid, []):
                val = val.rjust(w, val[0] if val[0] in "xXzZ" else "0")
                for j in range(w):
                    (chg[f"{name}{w - 1 - j}"].append((t, val[j])) if t > 0 else init.__setitem__(f"{name}{w - 1 - j}", val[j]))
        elif k[0] in "01xXzZ" and len(k) > 1:
            val, vid = k[0], k[1:]; i += 1
            for name, w in byid.get(vid, []):
                if w == 1:
                    (chg[name].append((t, val)) if t > 0 else init.__setitem__(name, val))
        else:
            i += 1
    return chg, init

def dedupe(ev, start):
    out, last = [], start
    for t, v in ev:
        if v != last:
            out.append((t, v)); last = v
    return out

# ---------------------------------------------------------------- ports
# Sweep with a walking-one register and N scalar outputs (ngspice 46, IIC-OSIC-TOOLS container of the user).
# N -> output index whose first transition was lost. N not listed here but in CLEAN_N: nothing lost.
LOST_IDX = {9: 3, 12: 3, 13: 3, 14: 3, 33: 25, 34: 25, 35: 25, 46: 27, 47: 15, 48: 13, 49: 13, 50: 19, 51: 19,
            52: 17, 53: 17, 54: 19, 55: 15, 56: 5, 57: 5, 58: 3, 59: 11, 60: 13, 61: 13, 62: 11, 63: 7, 64: 5}
LOST_IDX.update({n: 3 for n in range(17, 31)})
CLEAN_N = {8, 10, 11, 15, 16, 31, 32} | set(range(36, 46))

def cmd_ports(a):
    outs = bit_names(read_ports(a.top, "outputs"))
    ins = bit_names(read_ports(a.top, "inputs"))
    N = len(outs)
    print(f"inputs  ({len(ins)}): {' '.join(ins)}")
    print(f"\noutputs, N = {N}  (index = position of the bit in the list ngspice sees)\n")
    k = LOST_IDX.get(N)
    print(f"  {'index':>5s}  {'bit':12s} note")
    for i, b in enumerate(outs):
        note = ""
        if i == k:
            note = "<-- lost its first transition in the N=%d sweep (scalar test)" % N
        print(f"  {i:5d}  {b:12s} {note}")
    print()
    if k is not None:
        print(f"Sweep result for N = {N} (ngspice 46): the first transition of output index {k} was lost.")
    elif N in CLEAN_N:
        print(f"Sweep result for N = {N} (ngspice 46): no lost first transition in the scalar test.")
    else:
        print(f"N = {N} was not covered by the sweep (N = 8..64 was).")
    print("The sweep used one design (walking-one register) and scalar ports. Other designs, port groupings and")
    print("values of N can behave differently (for example N = 12 failed in the sweep but passed in an earlier")
    print("counter design). The index and N are NOT enough to predict the problem: run 'verify' on your design.")
    print("\nIf verify reports a mismatch at output index k: declare unused scalar outputs (pads) so that a constant")
    print("pad ends up at index k of the FINAL layout, rebuild, re-check outputs.h and run 'verify' again.")
    print("Adding outputs changes N and can move the problem, so repeat until verify reports no mismatch.")
    print("      output pad0, pad1, pad2, pad3,     // declared first: they take indices 0..3")
    print("      assign {pad0, pad1, pad2, pad3} = 4'b0;")
    print("  In the netlist put the pads first in the Acnt output list and leave them out of Abr_out.")
    return 0

# ---------------------------------------------------------------- verify
def cmd_verify(a):
    top_v = a.files[0]
    top = os.path.splitext(os.path.basename(top_v))[0]
    inports = read_ports(top, "inputs")
    outports = read_ports(top, "outputs")
    outbits = bit_names(outports)
    if any(m != 0 or l != 0 for _, m, l in inports):
        print("note: vector inputs found; ngspice 42 shim has a bug with input buses (use scalars)")
    chg, init = parse_vcd(a.vcd)

    inmap = dict(x.split("=") for x in a.inp)
    stim_nets = {}
    for n, msb, lsb in inports:
        net = inmap.get(n) or (n + "_d" if n + "_d" in chg else n)
        if net not in chg:
            print(f"input net for port '{n}' not found in {a.vcd} (tried {net}); use --in {n}=<net>")
            return 2
        stim_nets[n] = net
    missing = [b for b in outbits if b not in chg]
    if missing:
        print(f"output nets missing in {a.vcd}: {' '.join(missing)}\n"
              "add them to the eprvcd line (all outputs of the top module)")
        return 2

    # --- testbench driven by ngspice's input waveform
    events = {}
    for n, net in stim_nets.items():
        for t, v in chg[net]:
            events.setdefault(t, []).append((n, v))
    tend = max([t for ev in chg.values() for t, _ in ev] + [0]) + 1_000_000
    L = ["`timescale 1fs/1fs", "module tb;"]
    L += [f"  reg {n};" for n in stim_nets]
    for n, msb, lsb in outports:
        L.append(f"  wire {'' if msb == lsb == 0 else f'[{msb}:{lsb}] '}{n};")
    conn = [f".{n}({n})" for n in stim_nets] + [f".{n}({n})" for n, _, _ in outports]
    L.append(f"  {top} dut({', '.join(conn)});")
    L.append("  initial begin")
    L.append('    $dumpfile("ref.vcd"); $dumpvars(0, tb);')
    for n, net in stim_nets.items():
        L.append(f"    {n} = 1'b{init.get(net) if init.get(net) in ('0', '1') else '0'};")
    prev = 0
    for t in sorted(events):
        L.append(f"    #{t - prev};")
        prev = t
        for n, v in events[t]:
            L.append(f"    {n} = 1'b{v if v in '01' else '0'};")
    L.append(f"    #{tend - prev}; $finish;")
    L += ["  end", "endmodule"]

    work = tempfile.mkdtemp(prefix="cosim_verify_")
    open(os.path.join(work, "tb.v"), "w").write("\n".join(L) + "\n")
    files = [os.path.abspath(f) for f in a.files]
    cmd = ["verilator", "--binary", "--timing", "--trace", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "tb", "-Mdir", os.path.join(work, "obj"), os.path.join(work, "tb.v")] + files
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:]); return 2
    r = subprocess.run([os.path.join(work, "obj", "Vtb")], cwd=work, capture_output=True, text=True)
    refp = os.path.join(work, "ref.vcd")
    if not os.path.isfile(refp):
        print(r.stdout[-800:], r.stderr[-800:], "\nno ref.vcd produced"); return 2
    rchg, rinit = parse_vcd(refp)

    # --- compare per output bit
    tol = int(a.tol * 1e3)       # ps -> fs
    G = {b: dedupe(chg[b], init.get(b) or "0") for b in outbits}
    V = {b: dedupe(rchg.get(b, []), rinit.get(b) or "0") for b in outbits}
    # global delay of ngspice relative to the reference (most common time difference between equal events)
    from collections import Counter
    cnt = Counter()
    for b in outbits:
        for tg, vg in G[b]:
            for tv, vv in V[b]:
                if vg == vv and abs(tg - tv) < 5_000_000:
                    cnt[round((tg - tv) / 1000)] += 1      # in ps
    off = (cnt.most_common(1)[0][0] * 1000) if cnt else 0
    bad = 0
    badbits = []
    if not a.brief:
        print(f"ngspice outputs lag the Verilog reference by {off/1e3:.0f} ps (taken as the common delay)\n")
        print(f"{'bit':10s} {'ngspice':>8s} {'verilog':>8s}  result")
    for b in outbits:
        g, v = G[b], V[b]
        usedg = set(); lost = []
        for tv, vv in v:
            hit = next((k for k, (tg, vg) in enumerate(g) if k not in usedg and vg == vv and abs(tg - tv - off) <= tol), None)
            if hit is None: lost.append((tv, vv))
            else: usedg.add(hit)
        extra = [g[k] for k in range(len(g)) if k not in usedg]
        if lost or extra:
            bad += 1
            badbits.append(f"{b}(idx {outbits.index(b)})")
            msg = "MISMATCH:"
            if lost:
                msg += f" {len(lost)} Verilog event(s) missing in ngspice, first: {lost[0][1]} at {lost[0][0]/1e6:.3f} ns (ngspice {(lost[0][0]+off)/1e6:.3f} ns)"
            if extra:
                msg += f"; {len(extra)} ngspice event(s) not in the reference, first: {extra[0][1]} at {extra[0][0]/1e6:.3f} ns"
            res = msg
        else:
            res = "OK"
        if not a.brief:
            print(f"{b:10s} {len(g):8d} {len(v):8d}  {res}")
    if a.brief:
        print(f"N={len(outbits)}: " + ("all bits match" if not bad else f"{bad} bit(s) differ: " + " ".join(badbits)))
        return 1 if bad else 0
    print("\nALL OUTPUT BITS MATCH THE VERILOG REFERENCE" if not bad else f"\n{bad} bit(s) differ from the Verilog reference")
    return 1 if bad else 0

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("ports"); s.add_argument("top"); s.set_defaults(f=cmd_ports)
    s = sp.add_parser("verify")
    s.add_argument("files", nargs="+", help="top .v first, then the other .v files")
    s.add_argument("--vcd", required=True)
    s.add_argument("--in", dest="inp", action="append", default=[], metavar="PORT=NET")
    s.add_argument("--tol", type=float, default=100.0, help="timing tolerance, ps (default 100)")
    s.add_argument("--brief", action="store_true", help="one-line summary")
    s.set_defaults(f=cmd_verify)
    a = p.parse_args()
    sys.exit(a.f(a))

if __name__ == "__main__":
    main()
