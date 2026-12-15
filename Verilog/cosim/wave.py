#!/usr/bin/env python3
"""wave.py - fast, interactive viewer for ngspice .raw files (tran / dc / ac).

Needs: spicelib, numpy, matplotlib.

Examples
  wave.py sim.raw --list                          list vectors (type, points, ...)
  wave.py sim.raw 'v(out)' 'v(in)'                overlay, interactive window
  wave.py sim.raw 'v(a*)' --stack                 wildcards; one subplot per vector
  wave.py sim.raw out in                          'out' is tried as v(out), then i(out)
  wave.py a.raw b.raw 'v(out)'                    compare several runs (one line style per file)
  wave.py ac.raw 'v(out)'                         AC: magnitude (dB) + phase; --no-phase to hide it
  wave.py ac.raw 'v(out)' --cross -3              -3 dB crossings (bandwidth), also works in tran/dc
  wave.py sim.raw 'v(out)' --stats --window 10n 50n
  wave.py sim.raw 'v(in)' 'v(out)' --delay 'v(in)' 'v(out)' --rise-fall
  wave.py sim.raw --bus count=a3,a2,a1,a0         digital bus (MSB first), shown as hex values
  wave.py sim.raw 'v(vo)' --bus count=a3,a2,a1,a0 --radix dec --vth 1.65
  wave.py sim.raw 'v(out)' --cursor 100n 200n --save fig.png    preset cursors, save PNG
  wave.py sim.raw 'v(out)' --xlim 40u 60u         show only 40 us .. 60 us (y rescales to that window)
  wave.py sim.raw -e 'diff=v(a)-v(c)' -e 'v(out)*2m'   math on vectors (see below)

Interactive window (non-zoom/pan mode of the toolbar)
  a / b        select cursor A / B (it is created at the mouse position, or the view centre)
  mouse        click or drag in the plot moves the SELECTED cursor; clicking close to the other
               cursor selects it. Nothing happens until you press a or b.
  left / right move the selected cursor by 1 screen pixel   (shift: 10 px, ctrl: previous/next sample)
  c            cancel the selected cursor        C   cancel both
  y            rescale y to the data inside the current x range (after zooming)
  The info box shows A, B, delta-x (and 1/delta-x for time) and every curve's value at A and B.
  The toolbar zoom/pan work as usual; the status bar shows the cursor position in engineering units.

Math (-e / --expr, repeatable, optional NAME=)
  operators + - * / **  and parentheses; v(x), i(x) or a bare vector name; numbers with SPICE suffixes
  functions: abs mag real imag phase db sqrt exp ln log log10 sin cos tan atan min max
             deriv(y) = dy/dx      integ(y) = running integral over x      x = the x axis (time/freq)
  e.g. -e 'diff=v(a)-v(c)'   -e 'v(out)/max(v(out))'   -e 'power=v(vdd)*i(vdd)'   -e 'integ(i(vdd))'

Numbers accept SPICE suffixes: 200p, 1n, 5u, 1meg, 2k ...
"""
import sys, os, re, argparse, fnmatch, tempfile
import numpy as np

# ----------------------------------------------------------------------------- helpers
PREFIXES = [(1e12, 'T'), (1e9, 'G'), (1e6, 'M'), (1e3, 'k'), (1, ''), (1e-3, 'm'),
            (1e-6, 'u'), (1e-9, 'n'), (1e-12, 'p'), (1e-15, 'f')]
SUFFIX = dict(t=1e12, g=1e9, meg=1e6, k=1e3, m=1e-3, u=1e-6, n=1e-9, p=1e-12, f=1e-15, a=1e-18)
UNIT = {'time': ('Time', 's'), 'frequency': ('Frequency', 'Hz'),
        'voltage': ('Voltage', 'V'), 'current': ('Current', 'A')}
LINESTYLES = ['-', '--', '-.', ':']


def num(s):
    m = re.fullmatch(r'([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)\s*(t|g|meg|k|m|u|n|p|f|a)?', s.strip().lower())
    return float(m.group(1)) * SUFFIX.get(m.group(2), 1) if m else float(s)


def _prefix(v):
    av = abs(v)
    for s, p in PREFIXES:
        if av >= s * 0.99999:
            return s, p
    return PREFIXES[-1]


def eng(v, unit='', digits=4):
    """12.3e-9, 's' -> '12.3 ns'"""
    if v is None or not np.isfinite(v):
        return str(v)
    if v == 0:
        return f'0 {unit}'.strip()
    s, p = _prefix(v)
    return f'{v / s:.{digits}g} {p}{unit}'.rstrip()


def tick(v, _pos=None):
    """compact tick label: 1.5e-8 -> '15n'"""
    if v == 0 or not np.isfinite(v):
        return '0'
    s, p = _prefix(v)
    return f'{v / s:.3g}{p}'


def kind_of(whattype):
    return whattype.split()[0] if whattype else ''


def dedup_raw(path):
    """ngspice may write several vectors with the same name (e.g. i(abr_out) of an N-bit
    dac_bridge) and spicelib rejects that. Rename them name, name#1, name#2 ... in a temp copy."""
    data = open(path, 'rb').read()
    m = re.search(rb'\nVariables:\n', data)
    e = re.search(rb'\n(Binary|Values):', data)
    if not m or not e:
        return path, False
    seen, out, changed = {}, [], False
    for ln in data[m.end():e.start()].decode('latin1').split('\n'):
        p = ln.split('\t')
        if len(p) >= 3 and p[1].strip():
            seen[p[2]] = seen.get(p[2], 0) + 1
            if seen[p[2]] > 1:
                p[2] = f'{p[2]}#{seen[p[2]] - 1}'
                changed = True
            ln = '\t'.join(p)
        out.append(ln)
    if not changed:
        return path, False
    tmp = tempfile.NamedTemporaryFile(suffix='.raw', delete=False)
    tmp.write(data[:m.end()] + '\n'.join(out).encode('latin1') + data[e.start():])
    tmp.close()
    return tmp.name, True


class Raw:
    def __init__(self, path, step):
        from spicelib import RawRead
        rp, tmp = dedup_raw(path)
        try:
            self.raw = RawRead(rp, traces_to_read='*', dialect='ngspice')
        finally:
            if tmp:
                os.unlink(rp)
        if tmp:
            print(f'note: {path}: repeated vector names were renamed name#1, name#2 ...', file=sys.stderr)
        self.path, self.step = path, step
        self.label = os.path.splitext(os.path.basename(path))[0]
        self.names = self.raw.get_trace_names()
        self.axis = self.raw.get_trace(self.names[0])
        self.kind = kind_of(self.axis.whattype)
        x = self.raw.get_axis(step)
        self.x = np.abs(x) if np.iscomplexobj(x) else np.asarray(x, float)
        try:
            self.plotname = self.raw.get_raw_property('Plotname')
        except Exception:
            self.plotname = ''

    def wave(self, name):
        return self.raw.get_trace(name).get_wave(self.step)

    def whattype(self, name):
        return kind_of(self.raw.get_trace(name).whattype)

    def resolve(self, pat, strict=True):
        low = {n.lower(): n for n in self.names[1:]}
        p = pat.lower()
        if p in low:
            return [low[p]]
        if any(c in p for c in '*?['):
            hit = [n for l, n in low.items() if fnmatch.fnmatchcase(l, p)]
            if hit:
                return hit
        for cand in (f'v({p})', f'i({p})'):
            if cand in low:
                return [low[cand]]
        if strict:
            sys.exit(f"error: '{pat}' not found in {self.path} (try --list)")
        return []


# ----------------------------------------------------------------------------- measurements
def crossings(x, y, lvl):
    s = (y >= lvl).astype(int)
    out = []
    for k in np.flatnonzero(np.diff(s) != 0):
        t = x[k] + (lvl - y[k]) * (x[k + 1] - x[k]) / (y[k + 1] - y[k])
        out.append((t, s[k + 1] > s[k]))
    return out


def in_window(x, y, win):
    if win is None:
        return x, y
    m = (x >= win[0]) & (x <= win[1])
    return x[m], y[m]


def stats(x, y):
    d = {'min': y.min(), 'max': y.max(), 'pk-pk': y.max() - y.min()}
    if len(x) > 1 and x[-1] > x[0]:
        T = x[-1] - x[0]
        d['mean'] = np.trapezoid(y, x) / T if hasattr(np, 'trapezoid') else np.trapz(y, x) / T
        d['rms'] = np.sqrt((np.trapezoid(y * y, x) if hasattr(np, 'trapezoid') else np.trapz(y * y, x)) / T)
    else:
        d['mean'] = d['rms'] = float(y[0])
    return d


def rise_fall(x, y):
    lo_v, hi_v = y.min(), y.max()
    sw = hi_v - lo_v
    if sw <= 0:
        return None, None
    l10, l90 = lo_v + 0.1 * sw, lo_v + 0.9 * sw
    c10, c90 = crossings(x, y, l10), crossings(x, y, l90)
    tr = tf = None
    for t, up in c10:
        if up:
            nxt = [t2 for t2, u2 in c90 if u2 and t2 > t]
            if nxt:
                tr = nxt[0] - t
                break
    for t, up in c90:
        if not up:
            nxt = [t2 for t2, u2 in c10 if (not u2) and t2 > t]
            if nxt:
                tf = nxt[0] - t
                break
    return tr, tf


# ----------------------------------------------------------------------------- listing
def list_raw(r):
    print(f'{r.path}: {r.plotname or "?"}, {len(r.x)} points, {len(r.raw.get_steps())} step(s)')
    print(f'  x axis: {r.names[0]} ({r.kind})')
    for n in r.names[1:]:
        print(f'  {n:<28s}{r.whattype(n)}')


# ----------------------------------------------------------------------------- bus drawing
def bus_value(bits, vth):
    v = np.zeros(len(bits[0]), dtype=np.int64)
    for k, b in enumerate(bits):
        v |= (b > vth).astype(np.int64) << (len(bits) - 1 - k)
    return v


def fmt_bus(v, nbits, radix):
    v = int(v)
    if radix == 'hex':
        return f'{v:X}'
    if radix == 'bin':
        return format(v, f'0{nbits}b')
    return str(v)


def draw_bus(ax, x, val, nbits, radix, color):
    ax.set_yticks([])
    ax.set_ylim(-0.2, 1.2)
    chg = np.flatnonzero(np.diff(val) != 0) + 1
    starts = np.r_[0, chg]
    t0 = x[starts]
    t1 = np.r_[x[starts][1:], x[-1]]
    span = x[-1] - x[0]
    texts = []
    for a, b, s in zip(t0, t1, starts):
        d = min(span * 0.004, (b - a) / 2.5)
        ax.plot([a, a + d, b - d, b, b - d, a + d, a], [.5, 1, 1, .5, 0, 0, .5], color=color, lw=1)
        t = ax.text((a + b) / 2, .5, fmt_bus(val[s], nbits, radix), ha='center', va='center',
                    fontsize=8, clip_on=True)
        texts.append((t, b - a))

    def update(_ax=None):
        lo, hi = ax.get_xlim()
        w = abs(hi - lo)
        for t, width in texts:
            t.set_visible(width / w > 0.012 * max(1, len(t.get_text())))
    ax.callbacks.connect('xlim_changed', update)
    update()


# ----------------------------------------------------------------------------- math expressions
import ast


def _cumtrapz(y, x):
    return np.concatenate([[0], np.cumsum((y[1:] + y[:-1]) / 2 * np.diff(x))])


FUNCS = {
    'abs': np.abs, 'mag': np.abs, 'real': np.real, 'imag': np.imag, 'sqrt': np.sqrt, 'exp': np.exp,
    'ln': np.log, 'log': np.log, 'log10': np.log10, 'sin': np.sin, 'cos': np.cos, 'tan': np.tan,
    'atan': np.arctan, 'min': np.min, 'max': np.max,
    'db': lambda y: 20 * np.log10(np.maximum(np.abs(y), 1e-300)),
    'phase': lambda y: np.degrees(np.unwrap(np.angle(y))),
}
XFUNCS = {'deriv': lambda y, x: np.gradient(y, x), 'integ': _cumtrapz}
KEEP_UNIT = {'abs', 'mag', 'real', 'imag', 'min', 'max'}          # functions that keep V / A
BINOPS = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}


class Expr:
    """Small, safe expression evaluator over the vectors of a raw file (no eval of arbitrary code)."""

    def __init__(self, text):
        m = re.match(r'^\s*([A-Za-z_]\w*)\s*=(?!=)\s*(.+)$', text)
        self.label, src = (m.group(1), m.group(2)) if m else (text.strip(), text)
        self.refs = []

        def sub(mm):
            self.refs.append(mm.group(0))
            return f'__v{len(self.refs) - 1}__'
        src = re.sub(r'(?<![\w.])[vVIi]\([^()]+\)', sub, src)                        # v(...) / i(...)
        src = re.sub(r'(?<![\w.])(\d+\.?\d*(?:e[-+]?\d+)?|\.\d+)(meg|[tgkmunpf])(?![\w(])',
                     lambda mm: repr(float(mm.group(1)) * SUFFIX[mm.group(2).lower()]), src, flags=re.I)
        try:
            self.tree = ast.parse(src.strip(), mode='eval').body
        except SyntaxError as e:
            raise ValueError(f'syntax error ({e.msg})')
        self.keep_unit = True
        self._check(self.tree)

    def _check(self, n):
        if isinstance(n, ast.BinOp):
            if type(n.op) not in BINOPS:
                raise ValueError('operator not allowed (use + - * / **)')
            if type(n.op) not in (ast.Add, ast.Sub):
                self.keep_unit = False
            self._check(n.left)
            self._check(n.right)
        elif isinstance(n, ast.UnaryOp):
            if type(n.op) not in (ast.USub, ast.UAdd):
                raise ValueError('operator not allowed')
            self._check(n.operand)
        elif isinstance(n, ast.Constant):
            if not isinstance(n.value, (int, float)) or isinstance(n.value, bool):
                raise ValueError('only numeric constants are allowed')
        elif isinstance(n, ast.Name):
            pass
        elif isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name) or n.keywords or n.func.id not in {**FUNCS, **XFUNCS}:
                raise ValueError('unknown function (allowed: ' + ' '.join(sorted({**FUNCS, **XFUNCS})) + ')')
            if n.func.id not in KEEP_UNIT:
                self.keep_unit = False
            for arg in n.args:
                self._check(arg)
        else:
            raise ValueError('unsupported syntax')

    def evaluate(self, r):
        kinds = set()

        def vec(name):
            hit = r.resolve(name, strict=False)
            if not hit:
                raise LookupError(f"'{name}' not found in {r.path}")
            kinds.add(r.whattype(hit[0]))
            return r.wave(hit[0])

        def ev(n):
            if isinstance(n, ast.Constant):
                return float(n.value)
            if isinstance(n, ast.Name):
                m = re.fullmatch(r'__v(\d+)__', n.id)
                if m:
                    return vec(self.refs[int(m.group(1))])
                if n.id == 'pi':
                    return np.pi
                if n.id in ('x', 'time', 'freq'):
                    return r.x
                return vec(n.id)
            if isinstance(n, ast.UnaryOp):
                v = ev(n.operand)
                return -v if isinstance(n.op, ast.USub) else v
            if isinstance(n, ast.BinOp):
                return BINOPS[type(n.op)](ev(n.left), ev(n.right))
            name = n.func.id
            args = [ev(x) for x in n.args]
            if name in XFUNCS:
                return XFUNCS[name](np.real(args[0]) if len(args) == 1 else args[0], r.x)
            return FUNCS[name](*args)
        y = np.broadcast_to(np.asarray(ev(self.tree)), r.x.shape).copy()
        kind = kinds.pop() if (self.keep_unit and len(kinds) == 1) else ''
        return y, kind


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description='Fast interactive viewer for ngspice .raw files.',
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument('items', nargs='*', metavar='FILE.raw | VECTOR',
                    help='one or more .raw files followed by vector names (wildcards allowed)')
    ap.add_argument('--list', action='store_true', help='list the vectors and exit')
    ap.add_argument('--stack', action='store_true', help='one subplot per vector (tran/dc)')
    ap.add_argument('--xlim', '--window', nargs=2, metavar=('MIN', 'MAX'), dest='xlim',
                    help='x range to show (e.g. 40u 60u); also the window for --stats/--cross/--rise-fall/--delay')
    ap.add_argument('--ylim', nargs=2, metavar=('MIN', 'MAX'))
    ap.add_argument('--xscale', choices=['lin', 'log'], help='default: log for AC, lin otherwise')
    ap.add_argument('--yscale', choices=['lin', 'log'], default='lin',
                    help='y scale of the analog plots (AC magnitude in dB stays linear)')
    ap.add_argument('--mag', choices=['db', 'lin'], default='db', help='AC magnitude units (default dB)')
    ap.add_argument('--no-phase', action='store_true', help='AC: hide the phase plot')
    ap.add_argument('--step', type=int, default=0, help='.step index to plot (default 0)')
    ap.add_argument('--save', metavar='FILE', help='save the figure (png/pdf/svg) instead of opening a window')
    ap.add_argument('-e', '--expr', action='append', default=[], metavar='[NAME=]EXPR',
                    help='plot a math expression of vectors, e.g. -e "diff=v(a)-v(c)"; repeatable')
    ap.add_argument('--cursor', nargs='+', metavar='X', help='preset cursor A [and B] positions')
    ap.add_argument('--bus', action='append', default=[], metavar='NAME=SIG,SIG,...',
                    help='group digital signals into a bus (MSB first); repeatable')
    ap.add_argument('--radix', choices=['hex', 'dec', 'bin'], default='hex', help='bus value format')
    ap.add_argument('--vth', type=float, help='logic threshold (default: middle of the signal swing)')
    ap.add_argument('--cross', '--meas', type=num, metavar='LEVEL', help='print crossings of LEVEL')
    ap.add_argument('--stats', action='store_true', help='print min/max/pk-pk/mean/rms')
    ap.add_argument('--delay', nargs=2, metavar=('FROM', 'TO'),
                    help='delay from first FROM edge to the first TO crossing (both at 50%% of own swing)')
    ap.add_argument('--edge', choices=['rise', 'fall'], default='rise', help='edge of FROM for --delay')
    ap.add_argument('--rise-fall', action='store_true', help='10-90%% rise/fall time of the first edges')
    a = ap.parse_intermixed_args()

    files = [i for i in a.items if i.lower().endswith('.raw')]
    vecs = [i for i in a.items if not i.lower().endswith('.raw')]
    if not files:
        ap.error('give at least one .raw file')
    raws = [Raw(f, a.step) for f in files]
    if a.list or (not vecs and not a.bus and not a.expr):
        for r in raws:
            list_raw(r)
        return
    kinds = {r.kind for r in raws}
    if len(kinds) > 1:
        sys.exit(f'error: the files hold different analyses ({", ".join(sorted(kinds))}); plot them separately')
    kind = raws[0].kind
    is_ac = kind == 'frequency'
    multi = len(raws) > 1
    win = (num(a.xlim[0]), num(a.xlim[1])) if a.xlim else None

    import matplotlib
    if a.save:
        matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    # free the keys we use (matplotlib binds left/right/c to the view history)
    plt.rcParams['keymap.back'] = [k for k in plt.rcParams['keymap.back'] if k not in ('left', 'c')]
    plt.rcParams['keymap.forward'] = [k for k in plt.rcParams['keymap.forward'] if k != 'right']

    # ---- gather curves
    order = []                                   # vector names in order of appearance (colour index)
    curves = []
    for fi, r in enumerate(raws):
        for pat in vecs:
            for n in r.resolve(pat, strict=not multi):
                if n not in order:
                    order.append(n)
                curves.append(dict(fi=fi, name=n, x=r.x, y=r.wave(n), kind=r.whattype(n)))
    for text in a.expr:
        try:
            ex = Expr(text)
        except Exception as e:
            sys.exit(f"error: bad expression '{text}': {e}")
        for fi, r in enumerate(raws):
            try:
                y, k = ex.evaluate(r)
            except LookupError as e:
                if multi:
                    print(f'note: {r.path}: {e}; skipped', file=sys.stderr)
                    continue
                sys.exit(f'error: {e}')
            if ex.label not in order:
                order.append(ex.label)
            curves.append(dict(fi=fi, name=ex.label, x=r.x, y=y, kind=k, real=bool(is_ac and np.isrealobj(y))))
    if (vecs or a.expr) and not curves:
        sys.exit('error: no vectors matched')

    # ---- buses
    buses = []
    for spec in a.bus:
        if '=' not in spec:
            ap.error('--bus needs NAME=sig1,sig2,... (MSB first)')
        bname, sigs = spec.split('=', 1)
        sigs = [s.strip() for s in sigs.split(',') if s.strip()]
        for fi, r in enumerate(raws):
            bits = []
            for s in sigs:
                hit = r.resolve(s, strict=not multi)
                bits.append(np.real(r.wave(hit[0])) if hit else None)
            if any(b is None for b in bits):
                continue
            allv = np.concatenate(bits)
            vth = a.vth if a.vth is not None else 0.5 * (allv.min() + allv.max())
            buses.append(dict(fi=fi, name=bname, nbits=len(bits), x=r.x, y=bus_value(bits, vth)))

    # ---- layout
    rows = []
    if curves:
        if is_ac:
            rows.append(('mag', None, 3.2))
            if not a.no_phase:
                rows.append(('phase', None, 2.0))
            if a.stack:
                print('note: --stack is ignored for AC (magnitude/phase panels are shared)', file=sys.stderr)
        elif a.stack:
            rows += [('sig', n, 2.4) for n in order]
        else:
            rows.append(('sig', None, 3.6))
    rows += [('bus', b, 0.9) for b in buses]
    fig, axs = plt.subplots(len(rows), 1, sharex=True, squeeze=False,
                            figsize=(11, sum(h for *_, h in rows) + 1.3),
                            gridspec_kw=dict(height_ratios=[h for *_, h in rows]))
    axs = axs[:, 0]
    xname, xunit = UNIT.get(kind, (raws[0].names[0], ''))
    if kind in ('voltage', 'current'):
        xlabel = f'{raws[0].names[0]} ({xunit})'          # DC sweep: name of the swept source
    else:
        xlabel = f'{xname} ({xunit})' if xunit else xname

    items = []                                   # what the cursors report: label, x, y, fmt
    analog_axes = []
    bus_axes = []

    def style(ln_i, fi):
        if multi and len(order) == 1:             # one signal over many files (e.g. a sweep): colour = file
            return dict(color=f'C{fi % 10}', ls='-', lw=1.4)
        return dict(color=f'C{ln_i % 10}', ls=LINESTYLES[fi % 4] if multi else '-', lw=1.4)

    def lab(c):
        return f'{c["name"]} [{raws[c["fi"]].label}]' if multi else c['name']

    for ax, (typ, arg, _) in zip(axs, rows):
        if typ == 'mag':
            analog_axes.append(ax)
            for c in curves:
                if c.get('real'):                 # real-valued expression (e.g. db(v(out))): plotted as is
                    y, fm = np.real(c['y']), (lambda v: eng(v))
                else:
                    y = np.abs(c['y'])
                    if a.mag == 'db':
                        y = 20 * np.log10(np.maximum(y, 1e-300))
                    fm = (lambda v: f'{v:.2f} dB') if a.mag == 'db' else (lambda v: eng(v))
                ax.plot(c['x'], y, label=lab(c), **style(order.index(c['name']), c['fi']))
                items.append(dict(label=lab(c), x=c['x'], y=y, fmt=fm, main=True, fi=c['fi']))
            ax.set_ylabel('Magnitude (dB)' if a.mag == 'db' else 'Magnitude')
            if a.mag == 'lin':
                ax.set_yscale('log' if a.yscale == 'log' else 'linear')
                ax.yaxis.set_major_formatter(FuncFormatter(tick))
            ax.legend(loc='upper right', fontsize=8)
        elif typ == 'phase':
            for c in curves:
                if c.get('real'):
                    continue
                ph = np.degrees(np.unwrap(np.angle(c['y'])))
                ax.plot(c['x'], ph, **style(order.index(c['name']), c['fi']))
                items.append(dict(label=lab(c) + ' (phase)', x=c['x'], y=ph, fmt=lambda v: f'{v:.1f} deg', main=False, fi=c['fi']))
            ax.set_ylabel('Phase (deg)')
        elif typ == 'sig':
            analog_axes.append(ax)
            sel = [c for c in curves if arg is None or c['name'] == arg]
            for c in sel:
                u = UNIT.get(c['kind'], ('', ''))[1]
                ax.plot(c['x'], np.real(c['y']), label=lab(c), **style(order.index(c['name']), c['fi']))
                items.append(dict(label=lab(c), x=c['x'], y=np.real(c['y']), fmt=(lambda v, u=u: eng(v, u)), main=True, fi=c['fi']))
            ks = {c['kind'] for c in sel}
            k = ks.pop() if len(ks) == 1 else None
            ax.set_ylabel(f'{UNIT[k][0]} ({UNIT[k][1]})' if k in UNIT else 'Value')
            ax.set_yscale('log' if a.yscale == 'log' else 'linear')
            ax.yaxis.set_major_formatter(FuncFormatter(tick))
            ax.legend(loc='upper right', fontsize=8)
        elif typ == 'bus':
            b = arg
            bus_axes.append(ax)
            draw_bus(ax, b['x'], b['y'], b['nbits'], a.radix, f'C{buses.index(b) % 10}')
            lbl = f'{b["name"]} [{raws[b["fi"]].label}]' if multi else b['name']
            ax.set_ylabel(lbl, rotation=0, ha='right', va='center', fontsize=8)
            items.append(dict(label=lbl, x=b['x'], y=b['y'], fmt=lambda v, n=b['nbits']: fmt_bus(v, n, a.radix), main=False, fi=b['fi'], bus=True))
        if typ != 'bus':
            ax.grid(alpha=.3, which='both' if (is_ac or ax.get_yscale() == 'log') else 'major')
        else:
            ax.grid(alpha=.3, axis='x')

    # ---- x axis
    if a.ylim:
        for ax in analog_axes:
            ax.set_ylim(num(a.ylim[0]), num(a.ylim[1]))
    xs_ = a.xscale or ('log' if is_ac else 'lin')
    axs[0].set_xscale('log' if xs_ == 'log' else 'linear')
    axs[-1].xaxis.set_major_formatter(FuncFormatter(tick))
    axs[-1].set_xlabel(xlabel)
    if a.xlim:
        axs[0].set_xlim(num(a.xlim[0]), num(a.xlim[1]))
    title = raws[0].plotname + ('' if multi else f' - {raws[0].label}')
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.97])

    def coord(x, y):
        return f'x = {eng(x, xunit)}    y = {eng(y)}'
    for ax in axs:
        ax.format_coord = coord

    # ---- cursors: a / b select, mouse or arrow keys move, c cancels
    curs = [None, None]
    st = dict(active=None, drag=False, mouse_x=None)
    lines = [[ax.axvline(0, color=col, lw=1, ls='--', visible=False, gid='cursor') for ax in axs]
             for col in ('k', 'tab:red')]
    box = axs[0].text(0.01, 0.98, '', transform=axs[0].transAxes, va='top', ha='left', fontsize=7,
                      family='monospace', bbox=dict(boxstyle='round', fc='white', ec='0.6', alpha=.88),
                      zorder=10)

    def value_at(it, xc):
        if it.get('bus'):
            return it['y'][max(np.searchsorted(it['x'], xc, 'right') - 1, 0)]
        return np.interp(xc, it['x'], it['y'])

    def refresh(verbose=False):
        for i in (0, 1):
            for ln in lines[i]:
                ln.set_visible(curs[i] is not None)
                ln.set_linestyle('-' if st['active'] == i else '--')
                ln.set_linewidth(1.8 if st['active'] == i else 1.0)
                if curs[i] is not None:
                    ln.set_xdata([curs[i], curs[i]])
        txt = []
        for i, nm in enumerate('AB'):
            if curs[i] is not None:
                txt.append(f'{"*" if st["active"] == i else " "}{nm} = {eng(curs[i], xunit)}')
        if None not in curs:
            dx = curs[1] - curs[0]
            extra = f'  (1/dx = {eng(1 / dx, "Hz")})' if kind == 'time' and dx != 0 else ''
            txt.append(f' dx = {eng(dx, xunit)}{extra}')
        for it in items:
            if all(c is None for c in curs):
                break
            parts = []
            va = [None if c is None else value_at(it, c) for c in curs]
            for nm, v in zip('AB', va):
                if v is not None:
                    parts.append(f'{nm}={it["fmt"](v)}')
            if None not in va and not it.get('bus'):
                parts.append(f'd={it["fmt"](va[1] - va[0])}')
            txt.append(f'{it["label"]}: ' + '  '.join(parts))
        box.set_text('\n'.join(txt))
        box.set_visible(bool(txt))
        if verbose and txt:
            print('\n'.join(txt) + '\n')
        fig.canvas.draw_idle()

    def ymid():
        lo, hi = axs[0].get_ylim()
        return np.sqrt(lo * hi) if axs[0].get_yscale() == 'log' and lo > 0 and hi > 0 else (lo + hi) / 2

    def to_px(x):
        return axs[0].transData.transform((x, ymid()))[0]

    def from_px(p):
        return axs[0].transData.inverted().transform((p, axs[0].transData.transform((1, ymid()))[1]))[0]

    def view_mid():
        return from_px(0.5 * (to_px(axs[0].get_xlim()[0]) + to_px(axs[0].get_xlim()[1])))

    def nearest_cursor(px):
        best = None
        for i in (0, 1):
            if curs[i] is not None:
                d = abs(to_px(curs[i]) - px)
                if d <= 8 and (best is None or d < best[0]):
                    best = (d, i)
        return None if best is None else best[1]

    def toolbar_busy():
        tb = getattr(fig.canvas, 'toolbar', None)
        mode = getattr(getattr(tb, 'mode', ''), 'value', getattr(tb, 'mode', ''))
        return tb is not None and mode != ''           # zoom / pan active

    def on_press(ev):
        if ev.button != 1 or ev.inaxes is None or ev.xdata is None or toolbar_busy():
            return
        near = nearest_cursor(ev.x)
        if near is not None:
            st['active'] = near
        if st['active'] is None:
            return                                     # nothing selected: press a or b first
        curs[st['active']] = ev.xdata
        st['drag'] = True
        refresh()

    def on_motion(ev):
        if ev.inaxes is not None and ev.xdata is not None:
            st['mouse_x'] = ev.xdata
        if st['drag'] and st['active'] is not None and ev.xdata is not None and not toolbar_busy():
            curs[st['active']] = ev.xdata
            refresh()

    def on_release(ev):
        if st['drag']:
            st['drag'] = False
            refresh(True)

    def sample_step(xc, d):
        xs = items[0]['x'] if items else raws[0].x
        if d > 0:
            return xs[min(np.searchsorted(xs, xc, 'right'), len(xs) - 1)]
        return xs[max(np.searchsorted(xs, xc, 'left') - 1, 0)]

    def autoscale_y():
        lo, hi = axs[0].get_xlim()
        for ax in axs:
            if ax in bus_axes:
                continue
            ys = []
            for ln in ax.get_lines():
                if ln.get_gid() == 'cursor':
                    continue
                x, y = np.asarray(ln.get_xdata()), np.asarray(ln.get_ydata())
                m = (x >= lo) & (x <= hi)
                if m.any():
                    ys.append(y[m])
            if not ys:
                continue
            y = np.concatenate(ys)
            if ax.get_yscale() == 'log':
                y = y[y > 0]
                if y.size:
                    ax.set_ylim(y.min() / 1.15, y.max() * 1.15)
            else:
                pad = 0.05 * (y.max() - y.min()) or 0.5 * abs(y.max()) or 1.0
                ax.set_ylim(y.min() - pad, y.max() + pad)
        fig.canvas.draw_idle()

    def on_key(ev):
        k = ev.key
        if k in ('a', 'b'):
            i = 0 if k == 'a' else 1
            if curs[i] is None:
                curs[i] = st['mouse_x'] if st['mouse_x'] is not None else view_mid()
            st['active'] = i
        elif k == 'c' and st['active'] is not None:
            curs[st['active']] = None
            st['active'] = None
        elif k == 'C':
            curs[0] = curs[1] = None
            st['active'] = None
        elif k == 'y':
            autoscale_y()
            return
        elif k in ('left', 'right', 'shift+left', 'shift+right', 'ctrl+left', 'ctrl+right'):
            i = st['active']
            if i is None or curs[i] is None:
                return
            d = 1 if k.endswith('right') else -1
            if k.startswith('ctrl'):
                curs[i] = sample_step(curs[i], d)
            else:
                curs[i] = from_px(to_px(curs[i]) + d * (10 if k.startswith('shift') else 1))
        else:
            return
        refresh(True)
    fig.canvas.mpl_connect('button_press_event', on_press)
    fig.canvas.mpl_connect('motion_notify_event', on_motion)
    fig.canvas.mpl_connect('button_release_event', on_release)
    fig.canvas.mpl_connect('key_press_event', on_key)
    if a.cursor:
        curs[0] = num(a.cursor[0])
        curs[1] = num(a.cursor[1]) if len(a.cursor) > 1 else None
        st['active'] = 0
        refresh(False)
    if a.xlim and not a.ylim:
        autoscale_y()

    # ---- measurements (printed)
    if a.cross is not None or a.stats or a.delay or a.rise_fall:
        for fi, r in enumerate(raws):
            print(f'== {r.path}')
            for it in [i for i in items if i['main'] and i['fi'] == fi]:
                x, y = in_window(it['x'], it['y'], win)
                if len(x) < 2:
                    continue
                if a.cross is not None:
                    cr = crossings(x, y, a.cross)
                    s = ', '.join(f'{eng(t, xunit)} ({"rise" if up else "fall"})' for t, up in cr[:8])
                    print(f'{it["label"]}: {len(cr)} crossing(s) of {a.cross:g}' + (f': {s}' + (' ...' if len(cr) > 8 else '') if cr else ''))
                if a.stats:
                    st = stats(x, y)
                    print(f'{it["label"]}: ' + '  '.join(f'{k}={it["fmt"](v)}' for k, v in st.items()))
                if a.rise_fall:
                    tr, tf = rise_fall(x, y)
                    print(f'{it["label"]}: rise(10-90%)={eng(tr, xunit) if tr is not None else "n/a"}  '
                          f'fall(90-10%)={eng(tf, xunit) if tf is not None else "n/a"}')
            if a.delay:
                src = {n: r.resolve(n)[0] for n in a.delay}
                xa, ya = in_window(r.x, np.real(r.wave(src[a.delay[0]])), win)
                xb, yb = in_window(r.x, np.real(r.wave(src[a.delay[1]])), win)
                ta = [t for t, up in crossings(xa, ya, 0.5 * (ya.min() + ya.max())) if up == (a.edge == 'rise')]
                if not ta:
                    print(f'delay: no {a.edge} edge on {a.delay[0]}')
                else:
                    tb_ = [t for t, _ in crossings(xb, yb, 0.5 * (yb.min() + yb.max())) if t > ta[0]]
                    print(f'delay {a.delay[0]} -> {a.delay[1]}: ' +
                          (eng(tb_[0] - ta[0], xunit) if tb_ else 'no crossing of the second signal after the edge'))

    # ---- output
    if a.save:
        fig.savefig(a.save, dpi=130)
        print(f'saved {a.save}')
    elif matplotlib.get_backend().lower() == 'agg':
        fig.savefig('wave.png', dpi=130)
        print('no interactive display available: saved wave.png (use --save to choose the name)')
    else:
        plt.show()


if __name__ == '__main__':
    main()
