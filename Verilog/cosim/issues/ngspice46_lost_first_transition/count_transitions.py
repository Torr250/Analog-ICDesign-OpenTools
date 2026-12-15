#!/usr/bin/env python3
"""Prints the transitions of every net in a VCD written by eprvcd (times in ns).
Usage: python3 count_transitions.py dig.vcd"""
import sys
names, ids, ev, t = {}, {}, {}, 0
toks = open(sys.argv[1]).read().split()
i = 0
while i < len(toks):
    k = toks[i]
    if k == "$var":
        ids[toks[i + 3]] = toks[i + 4]; ev[toks[i + 4]] = []; i += 5
    elif k.startswith("#"):
        t = int(k[1:]); i += 1
    elif k[0] in "01" and len(k) > 1 and k[1:] in ids and t > 0:
        ev[ids[k[1:]]].append((t / 1e6, k[0])); i += 1
    else:
        i += 1
for n in sorted(ev, key=lambda s: (s[0] != "q", -int(s[1:]) if s[1:].isdigit() else 0)):
    if n.startswith("q"):
        print(f"{n:4s} {len(ev[n])} transitions: " + " ".join(f"{x:.1f}{'^' if v == '1' else 'v'}" for x, v in ev[n]))
