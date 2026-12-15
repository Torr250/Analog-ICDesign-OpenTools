# wave.py: a fast viewer for ngspice waveforms

`wave.py` opens ngspice `.raw` files (transient, DC sweep and AC) and plots them with matplotlib. It is a single file with no GUI of its own: you call it from the command line and it opens an interactive window (or saves a PNG).

Requirements: Python 3, `spicelib`, `numpy` and `matplotlib`. All of them ship with the IIC-OSIC-TOOLS container.

---

## 1. Quick start

For ngspice to produce the `.raw`, the netlist must save it. Inside the `.control` block:

```spice
.control
run
write my_sim.raw a0 a1 a2 a3 vo clk_a      ; only the vectors you need
.endc
```

Giving a list of vectors avoids huge files and duplicated vectors (for example `i(abr_out)` from a `dac_bridge`).

Basic commands:

```bash
wave.py my_sim.raw --list                  # see which vectors exist
wave.py my_sim.raw 'v(vo)' 'v(clk_a)'      # overlay two signals
wave.py my_sim.raw 'v(a*)' --stack         # one subplot per signal (wildcards)
wave.py my_sim.raw vo clk_a                # "vo" is tried as v(vo), then as i(vo)
wave.py my_sim.raw 'v(vo)' --xlim 40u 60u  # only the 40 us to 60 us window
wave.py my_sim.raw 'v(vo)' --save fig.png  # save an image instead of opening a window
```

Numbers accept SPICE suffixes: `200p`, `1n`, `5u`, `1meg`, `2k`.

If the script cannot find a display (for example over SSH without X), it saves the figure as `wave.png`.

---

## 2. What it plots for each analysis type

The script reads the analysis type from the `.raw` header and sets axes and labels automatically:

| Analysis | X axis | Y axis | Notes |
|---|---|---|---|
| Transient (`.tran`) | Time (s) | Voltage (V) or Current (A) | |
| DC sweep (`.dc`) | The swept variable, e.g. `v(v-sweep) (V)` | Voltage or Current | ngspice names the sweep this way |
| AC (`.ac`) | Frequency (Hz), logarithmic | Magnitude (dB) and phase (degrees) in two panels | Phase is hidden with `--no-phase` |

Axes use engineering notation (`10n`, `500m`, `100M`). The figure title is the analysis name stored in the `.raw`.

---

## 3. Command-line options

| Option | Effect |
|---|---|
| `--list` | Lists the vectors, their type, the number of points and steps, then exits |
| `--stack` | One subplot per vector (transient/DC). Ignored in AC |
| `--xlim MIN MAX` (alias `--window`) | X range to show. Y is rescaled to that data |
| `--ylim MIN MAX` | Y range of the analog plots |
| `--xscale lin\|log` | X scale. Default: log for AC, linear otherwise |
| `--yscale lin\|log` | Y scale of the analog plots |
| `--mag db\|lin` | AC: magnitude in dB (default) or linear |
| `--no-phase` | AC: hide the phase panel |
| `--step N` | Index of the `.step` to plot (default 0) |
| `--save FILE` | Saves the figure (png, pdf, svg) without opening a window |
| `--cursor A [B]` | Places the cursors at these positions from the start |
| `--bus NAME=s1,s2,...` | Groups digital signals into a bus (MSB first). Repeatable |
| `--radix hex\|dec\|bin` | Bus value format (default hex) |
| `--vth V` | Logic threshold for the buses (default: middle of the signals' range) |
| `-e [NAME=]EXPR` | Plots a math expression. Repeatable |
| `--cross LEVEL` | Prints the crossings of that level (alias `--meas`) |
| `--stats` | Prints min, max, peak-to-peak, mean and rms |
| `--delay FROM TO` | Delay between two signals |
| `--edge rise\|fall` | Edge of `FROM` for `--delay` (default: rise) |
| `--rise-fall` | Rise and fall time (10 to 90 %) |

Arguments can be mixed in any order: those ending in `.raw` are files and the rest are vectors.

---

## 4. Interactive window

### Cursors

| Key / action | What it does |
|---|---|
| `a` / `b` | Selects cursor A or B. If it does not exist yet, it is created at the mouse position (or at the centre of the view if the mouse is not over the plot) |
| Click or drag | Moves the selected cursor. A click within 8 pixels of the other cursor selects that one instead |
| `←` / `→` | Moves the cursor by 1 screen pixel |
| `shift` + `←` / `→` | Moves the cursor by 10 pixels |
| `ctrl` + `←` / `→` | Jumps to the previous or next sample of the first curve |
| `c` | Cancels the selected cursor |
| `C` (`shift`+`c`) | Cancels both cursors |
| `y` | Rescales Y to the data visible in the current X range |

While the toolbar is in zoom or pan mode, clicks do not move cursors. Until you press `a` or `b`, clicks do nothing.

The information box (top-left corner of the first plot) shows:

- The position of A and B, with a `*` on the selected cursor.
- `dx` between them and, in transient analysis, `1/dx` as a frequency.
- The value of every curve and every bus at A and at B, and their difference.

A curve's value at a cursor is linearly interpolated between samples. A bus value is not interpolated: the value in force at that position is used. When you release the mouse or move with the keyboard, the same text is also printed to the console.

### Other aids

- The status bar shows the mouse position in engineering notation.
- The toolbar tools (zoom, pan, home) work as usual.

---

## 5. Several `.raw` files

```bash
wave.py baseline.raw modified.raw 'v(out)'
```

- All curves are overlaid. **Colour** identifies the signal and **line style** identifies the file (solid, dashed, dash-dot, dotted). The legend includes the file name in brackets.
- All files must hold the same type of analysis. Otherwise the script exits with an error.
- If a signal does not exist in one of the files, it is skipped for that file. It is an error only if it exists in none of them.

---

## 5.1 Parameter sweeps (e.g. varying R)

`wave.py` plots one `.step` per run, so a sweep is done by saving **one `.raw` per value** from the ngspice `.control` block and then passing all the files to `wave.py`. `rc_sweep.cir` shows the pattern:

```spice
.control
foreach val 500 1000 2000 4000
  alter R1 = $val
  tran 10p 30n
  write rc_tran_R{$val}.raw v(in) v(out)
  ac dec 20 1meg 10g
  write rc_ac_R{$val}.raw v(out)
end
quit
.endc
```

Notes: use `{$val}` inside file names (a plain `$val.raw` is read as a variable called `val.raw`), and write each `.raw` right after its analysis.

```bash
ngspice -b rc_sweep.cir
wave.py $(ls -v rc_tran_R*.raw) 'v(out)' --rise-fall      # transient, rise/fall time for each R
wave.py $(ls -v rc_ac_R*.raw)   'v(out)' --cross -3       # AC, -3 dB bandwidth for each R
```

`ls -v` sorts numerically (R500 before R1000); a plain `*.raw` glob would put `R1000` before `R500`.

With one signal over several files, each **file** gets its own colour and the legend shows the file name, so a sweep stays readable with up to 10 values. With several signals, colour identifies the signal and line style the file (as in section 5).

For this RC the script prints the -3 dB frequency of each run (318, 159, 79 and 40 MHz), which follows 1/(2πRC), and the 10-90 % rise time (1.1 ns for 500 Ω, 2.2 ns for 1 kΩ). For the largest R the 10-90 % rise time is underestimated because the output does not settle within the pulse (see section 7.1).

---

## 6. Digital buses

```bash
wave.py sim.raw 'v(vo)' --bus count=a3,a2,a1,a0 --radix hex
```

- Bits are listed **from most to least significant**. Names without `v()` are accepted.
- Each bit is converted to 0 or 1 using the `--vth` threshold. If you do not give one, the midpoint between the minimum and maximum of all the bus bits is used.
- The bus is drawn on its own row with the value written in each segment. When you zoom out and the segments become too narrow, the text is hidden; it reappears as you zoom in.
- With several files, each file gets its own bus row.

---

## 7. Math expressions (`-e`)

```bash
wave.py sim.raw -e 'diff=v(a)-v(c)' -e 'v(out)/max(v(out))' -e 'p=v(vdd)*i(vdd)'
```

- Write `NAME=expression` or just the expression. The name appears in the legend.
- **Operators:** `+ - * / **` and parentheses.
- **Operands:** `v(x)`, `i(x)` or a bare vector name; numbers with SPICE suffixes (`2m`); `pi`; and `x` (also `time` or `freq`) for the X axis.
- **Functions:** `abs mag real imag phase db sqrt exp ln log log10 sin cos tan atan min max`, plus `deriv(y)` (derivative with respect to X) and `integ(y)` (running integral with respect to X).
- The unit is kept only for sums, differences and the functions `abs`, `mag`, `real`, `imag`, `min`, `max`. Otherwise the axis is labelled "Value".
- In AC, a complex expression (`v(a)-v(c)`) is shown with magnitude and phase like any vector. A real-valued expression (`db(v(out))`, `abs(v(out))`) is plotted as is in the magnitude panel, without converting it to dB again.
- Expressions also take part in `--stats`, `--cross` and the cursors.

**Safety:** the script never calls `eval` on the text. It parses it with the `ast` module and accepts only operators, numbers, vector names and the functions in the list. Anything else (attributes, `__import__`, comparisons, etc.) produces an error before plotting.

---

## 7.1 Measurements from the command line

Measurements are computed on the curves you plot (in AC, on the magnitude in dB) and within the `--xlim` window if you gave one.

```bash
wave.py ac.raw 'v(out)' --cross -3                       # -3 dB bandwidth
wave.py sim.raw 'v(out)' --stats --xlim 10n 50n          # min, max, pk-pk, mean, rms in the window
wave.py sim.raw 'v(in)' 'v(out)' --delay 'v(in)' 'v(out)' --rise-fall
```

| Option | How it is computed |
|---|---|
| `--cross` | Crossings of the level, with linear interpolation between samples. Reports whether each is rising or falling |
| `--stats` | Min, max and peak-to-peak over the samples in the window. Mean and rms are time-weighted (trapezoidal integration) |
| `--delay A B` | Time from the first edge of A (the one chosen with `--edge`) to the first crossing of B, in either direction, after that edge. Both are measured at 50 % of each signal's range |
| `--rise-fall` | First rising edge (10 % to 90 %) and first falling edge (90 % to 10 %) |

For `--delay` and `--rise-fall`, the 10 %, 50 % and 90 % levels are computed on the range (minimum to maximum) the signal reaches inside the window. If the signal does not reach its final value, the result is somewhat off. For a 2 kΩ, 1 pF RC, for instance, I measured a 1.23 ns delay against 1.39 ns theoretical for that reason.

---

## 8. How it works inside

The file is organised as follows:

1. **Utilities.** `num()` converts `10n` into `1e-8`. `eng()` and `tick()` format numbers in engineering notation.
2. **Reading the `.raw`.** The `Raw` class uses `spicelib.RawRead`. Before reading, `dedup_raw()` checks the header: if two vectors have the same name (for example the four `i(abr_out)` currents of a `dac_bridge`), `spicelib` fails. In that case a temporary copy is made with the names `i(abr_out)`, `i(abr_out)#1`, etc., and deleted afterwards. The original file is not modified.
3. **Name resolution.** `Raw.resolve()` accepts the exact name, wildcards (`v(a*)`) or a name without prefix (`vo` is tried as `v(vo)` and then as `i(vo)`). It is case-insensitive.
4. **Measurements.** `crossings()`, `stats()` and `rise_fall()` work on `numpy` arrays.
5. **Expressions.** The `Expr` class replaces `v(...)` references with placeholders, converts SPICE suffixes and validates the syntax tree before evaluating with `numpy`. Errors (syntax, unknown function, missing vector) are reported with a clear message.
6. **Buses.** `bus_value()` converts each bit to 0 or 1 using the threshold and builds the integer. `draw_bus()` draws the hexagon of each segment and is recomputed when the X range changes.
7. **Building the figure** (`main`). It gathers the curves (vectors and expressions from each file), decides the rows of the figure (magnitude and phase in AC; one or several analog plots; one row per bus) and draws them with a shared X axis.
8. **Cursors.** They are vertical lines in every subplot, driven by matplotlib's mouse and keyboard events. The same code is used to place them from `--cursor`.
9. **Output.** With `--save` it writes the image. With no display it writes `wave.png`. Otherwise it opens the window.

---

## 9. Limitations and tips

- **One analysis type per figure.** You cannot mix transient and AC in the same command.
- **`.step` and `.alter`:** only one step is plotted at a time (`--step N`). If you used `alter` or successive analyses, save each result in its own `.raw` (`write file.raw ...` right after each analysis) and compare them by passing several files.
- **`--stack` does not apply to AC**, because magnitude and phase share panels.
- **Buses are detected by threshold**, not by any knowledge of the logic: if a signal is not digital (or sits at an intermediate level), the displayed value may be meaningless.
- **Display:** the interactive window needs a graphical server (in the container, the VNC desktop). Without one, use `--save`.
- **Large files:** reading loads all vectors into memory. For long simulations, save only the vectors you need in the `.raw`.
- **Approximate measurements:** `--delay` and `--rise-fall` use the range observed in the window, not an ideal reference (see section 7.1).

---

## 10. Quick reference

```text
wave.py [files.raw] [vectors] [options]

Interactive:   a/b = choose cursor   click/drag = move   ← → = 1 px   shift = 10 px
               ctrl = previous/next sample   c = cancel   C = cancel both   y = rescale Y
Data:          --xlim 40u 60u   -e 'diff=v(a)-v(c)'   --bus count=a3,a2,a1,a0
Measurements:  --cross LEVEL   --stats   --delay A B   --rise-fall
Output:        --save fig.png
```
