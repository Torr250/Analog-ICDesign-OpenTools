#!/usr/bin/env python3
"""Uso: python3 check_vcd.py archivo.vcd  -> imprime las primeras transiciones de cada net digital (ns)."""
import sys, re
ids={}; t=0; ev={}
for ln in open(sys.argv[1]):
    ln=ln.strip()
    if ln.startswith('$var'):
        p=ln.split(); ids[p[3]]=p[4]; ev[p[4]]=[]
    elif ln.startswith('#'): t=int(ln[1:])
    elif ln[:1] in '01' and ln[1:] in ids and t>0: ev[ids[ln[1:]]].append((t/1e6,ln[0]))
for n in ['count0','count1','count2','count3']:
    if n in ev: print(f"{n:8s}", ' '.join(f"{x:.1f}{'^' if v=='1' else 'v'}" for x,v in ev[n][:6]))
