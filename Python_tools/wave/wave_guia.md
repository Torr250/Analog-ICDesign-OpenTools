# wave.py: visor rápido de formas de onda de ngspice

`wave.py` abre archivos `.raw` de ngspice (transitorio, barrido DC y AC) y los grafica con matplotlib. Es un solo archivo, sin interfaz gráfica propia: se invoca desde la consola y abre una ventana interactiva (o guarda un PNG).

Requisitos: Python 3, `spicelib`, `numpy` y `matplotlib`. Todos vienen en el contenedor IIC-OSIC-TOOLS.

---

## 1. Inicio rápido

Para que ngspice genere el `.raw`, el netlist debe guardarlo. Dentro del bloque `.control`:

```spice
.control
run
write mi_sim.raw a0 a1 a2 a3 vo clk_a      ; solo los vectores que necesitas
.endc
```

Escribir una lista de vectores evita archivos enormes y vectores duplicados (por ejemplo `i(abr_out)` de un `dac_bridge`).

Comandos básicos:

```bash
wave.py mi_sim.raw --list                  # ver qué vectores hay
wave.py mi_sim.raw 'v(vo)' 'v(clk_a)'      # superponer dos señales
wave.py mi_sim.raw 'v(a*)' --stack         # un subplot por señal (comodines)
wave.py mi_sim.raw vo clk_a                # "vo" se interpreta como v(vo), si no existe como i(vo)
wave.py mi_sim.raw 'v(vo)' --xlim 40u 60u  # solo la ventana de 40 µs a 60 µs
wave.py mi_sim.raw 'v(vo)' --save fig.png  # guardar imagen en vez de abrir ventana
```

Los números aceptan sufijos SPICE: `200p`, `1n`, `5u`, `1meg`, `2k`.

Si el script no encuentra una pantalla (por ejemplo en SSH sin X), guarda la figura como `wave.png`.

---

## 2. Qué grafica según el tipo de análisis

El script lee del encabezado del `.raw` qué análisis es y ajusta ejes y etiquetas solo:

| Análisis | Eje X | Eje Y | Notas |
|---|---|---|---|
| Transitorio (`.tran`) | Tiempo (s) | Tensión (V) o Corriente (A) | |
| Barrido DC (`.dc`) | La variable barrida, p. ej. `v(v-sweep) (V)` | Tensión o Corriente | ngspice nombra así el barrido |
| AC (`.ac`) | Frecuencia (Hz), logarítmica | Magnitud (dB) y fase (grados) en dos paneles | La fase se oculta con `--no-phase` |

Los ejes usan notación de ingeniería (`10n`, `500m`, `100M`). El título de la figura es el nombre del análisis que guarda el `.raw`.

---

## 3. Opciones de línea de comandos

| Opción | Efecto |
|---|---|
| `--list` | Lista los vectores, su tipo, el número de puntos y de pasos, y sale |
| `--stack` | Un subplot por vector (transitorio/DC). En AC se ignora |
| `--xlim MIN MAX` (alias `--window`) | Rango de X a mostrar. Reescala Y a esos datos |
| `--ylim MIN MAX` | Rango de Y de las gráficas analógicas |
| `--xscale lin\|log` | Escala de X. Por defecto, log en AC y lineal en el resto |
| `--yscale lin\|log` | Escala de Y de las gráficas analógicas |
| `--mag db\|lin` | AC: magnitud en dB (por defecto) o lineal |
| `--no-phase` | AC: no muestra el panel de fase |
| `--step N` | Índice del `.step` a graficar (por defecto 0) |
| `--save ARCHIVO` | Guarda la figura (png, pdf, svg) sin abrir ventana |
| `--cursor A [B]` | Pone los cursores en esas posiciones desde el inicio |
| `--bus NOMBRE=s1,s2,...` | Agrupa señales digitales en un bus (MSB primero). Repetible |
| `--radix hex\|dec\|bin` | Formato del valor del bus (por defecto hex) |
| `--vth V` | Umbral lógico para los buses (por defecto, la mitad del rango de las señales) |
| `-e [NOMBRE=]EXPR` | Grafica una expresión matemática. Repetible |
| `--cross NIVEL` | Imprime los cruces por ese nivel (alias `--meas`) |
| `--stats` | Imprime mín, máx, pico a pico, media y rms |
| `--delay DESDE HACIA` | Retardo entre dos señales |
| `--edge rise\|fall` | Flanco de `DESDE` para `--delay` (por defecto, rise) |
| `--rise-fall` | Tiempo de subida y bajada (10 a 90 %) |

Los argumentos se pueden mezclar en cualquier orden: los que terminan en `.raw` son archivos y el resto son vectores.

---

## 4. Ventana interactiva

### Cursores

| Tecla / acción | Qué hace |
|---|---|
| `a` / `b` | Selecciona el cursor A o B. Si no existe, lo crea en la posición del ratón (o en el centro de la vista si el ratón no está sobre la gráfica) |
| Clic o arrastre | Mueve el cursor seleccionado. Un clic a menos de 8 píxeles del otro cursor lo selecciona |
| `←` / `→` | Mueve el cursor 1 píxel de pantalla |
| `shift` + `←` / `→` | Mueve el cursor 10 píxeles |
| `ctrl` + `←` / `→` | Salta a la muestra anterior o siguiente de la primera curva |
| `c` | Cancela el cursor seleccionado |
| `C` (`shift`+`c`) | Cancela ambos cursores |
| `y` | Reescala Y a los datos visibles en el rango actual de X |

Mientras la barra de herramientas esté en modo zoom o desplazamiento, los clics no mueven cursores. Sin seleccionar `a` o `b`, los clics no hacen nada.

El cuadro de información (esquina superior izquierda de la primera gráfica) muestra:

- La posición de A y B, con un `*` en el cursor seleccionado.
- `dx` entre ambos y, en transitorio, `1/dx` como frecuencia.
- El valor de cada curva y de cada bus en A y en B, y su diferencia.

El valor de una curva en el cursor se interpola linealmente entre muestras. Los valores de un bus no se interpolan: se toma el valor vigente en esa posición. Al soltar el ratón o mover con teclado, el mismo texto se imprime en la consola.

### Otras ayudas

- La barra de estado muestra la posición del ratón en notación de ingeniería.
- Las herramientas de la barra (zoom, desplazar, inicio) funcionan como siempre.

---

## 5. Varios archivos `.raw`

```bash
wave.py base.raw modificado.raw 'v(out)'
```

- Todas las curvas se superponen. El **color** identifica la señal y el **estilo de línea** identifica el archivo (continua, discontinua, punto-raya, punteada). La leyenda lleva el nombre del archivo entre corchetes.
- Todos los archivos deben ser del mismo tipo de análisis. Si no, el script termina con un error.
- Si una señal no existe en alguno de los archivos, se omite en ese archivo. Solo es un error si no existe en ninguno.

---

## 5.1 Barridos de parámetros (por ejemplo, variar R)

`wave.py` grafica un solo `.step` por ejecución, así que un barrido se hace guardando **un `.raw` por cada valor** desde el bloque `.control` de ngspice y pasando todos los archivos a `wave.py`. `rc_sweep.cir` muestra el patrón:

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

Notas: usa `{$val}` dentro del nombre del archivo (un simple `$val.raw` se interpreta como una variable llamada `val.raw`) y escribe cada `.raw` justo después de su análisis.

```bash
ngspice -b rc_sweep.cir
wave.py $(ls -v rc_tran_R*.raw) 'v(out)' --rise-fall      # transitorio, tiempo de subida/bajada por cada R
wave.py $(ls -v rc_ac_R*.raw)   'v(out)' --cross -3       # AC, ancho de banda a -3 dB por cada R
```

`ls -v` ordena numéricamente (R500 antes que R1000); un `*.raw` normal pondría `R1000` antes que `R500`.

Con una sola señal en varios archivos, cada **archivo** recibe su propio color y la leyenda muestra el nombre del archivo, así que un barrido sigue siendo legible hasta con 10 valores. Con varias señales, el color identifica la señal y el estilo de línea el archivo (como en la sección 5).

En este RC el script imprime la frecuencia a -3 dB de cada corrida (318, 159, 79 y 40 MHz), que sigue 1/(2πRC), y el tiempo de subida 10-90 % (1.1 ns con 500 Ω, 2.2 ns con 1 kΩ). Con la R más grande el tiempo de subida sale subestimado porque la salida no se estabiliza dentro del pulso (véase la sección 7.1).

---

## 6. Buses digitales

```bash
wave.py sim.raw 'v(vo)' --bus cuenta=a3,a2,a1,a0 --radix hex
```

- Los bits se listan **del más al menos significativo**. Los nombres sin `v()` se aceptan.
- Cada bit se convierte a 0 o 1 con el umbral `--vth`. Si no lo das, se usa el punto medio entre el mínimo y el máximo de todos los bits del bus.
- El bus se dibuja en su propia fila con el valor escrito en cada tramo. Cuando haces zoom hacia afuera y los tramos son muy angostos, el texto se oculta; vuelve a aparecer al acercarte.
- Con varios archivos, cada archivo tiene su propia fila del bus.

---

## 7. Expresiones matemáticas (`-e`)

```bash
wave.py sim.raw -e 'dif=v(a)-v(c)' -e 'v(out)/max(v(out))' -e 'p=v(vdd)*i(vdd)'
```

- Se escribe `NOMBRE=expresión` o solo la expresión. El nombre aparece en la leyenda.
- **Operadores:** `+ - * / **` y paréntesis.
- **Operandos:** `v(x)`, `i(x)` o un nombre de vector sin paréntesis; números con sufijos SPICE (`2m`); `pi`; y `x` (también `time` o `freq`) para el eje X.
- **Funciones:** `abs mag real imag phase db sqrt exp ln log log10 sin cos tan atan min max`, más `deriv(y)` (derivada respecto a X) e `integ(y)` (integral acumulada respecto a X).
- La unidad se conserva solo en sumas, restas y funciones `abs`, `mag`, `real`, `imag`, `min`, `max`. En el resto, el eje queda como "Value".
- En AC, una expresión compleja (`v(a)-v(c)`) se muestra con magnitud y fase como cualquier vector. Una expresión de resultado real (`db(v(out))`, `abs(v(out))`) se grafica tal cual en el panel de magnitud, sin convertirla de nuevo.
- Las expresiones también entran en `--stats`, `--cross` y en los cursores.

**Seguridad:** el script no usa `eval` sobre el texto. Lo analiza con el módulo `ast` y solo acepta operadores, números, nombres de vectores y las funciones de la lista. Cualquier otra cosa (atributos, `__import__`, comparaciones, etc.) produce un error antes de graficar.

---

## 7.1 Medidas desde consola

Las medidas se calculan sobre las curvas que graficas (en AC, sobre la magnitud en dB) y sobre la ventana `--xlim` si la diste.

```bash
wave.py ac.raw 'v(out)' --cross -3                       # ancho de banda a -3 dB
wave.py sim.raw 'v(out)' --stats --xlim 10n 50n          # mín, máx, pk-pk, media, rms en la ventana
wave.py sim.raw 'v(in)' 'v(out)' --delay 'v(in)' 'v(out)' --rise-fall
```

| Opción | Cómo lo calcula |
|---|---|
| `--cross` | Cruces por el nivel, con interpolación lineal entre muestras. Informa si el cruce es de subida o de bajada |
| `--stats` | Mín, máx y pico a pico sobre las muestras de la ventana. Media y rms ponderadas en el tiempo (integración trapezoidal) |
| `--delay A B` | Tiempo desde el primer flanco de A (el que indica `--edge`) hasta el primer cruce de B, en cualquier sentido, posterior a ese flanco. Ambos se miden al 50 % del rango de cada señal |
| `--rise-fall` | Primer flanco de subida (de 10 % a 90 %) y primer flanco de bajada (de 90 % a 10 %) |

Para `--delay` y `--rise-fall`, el 10 %, 50 % y 90 % se calculan sobre el rango (mínimo a máximo) que la señal alcanza dentro de la ventana. Si la señal no llega a su valor final, el resultado se desvía algo. En un RC de 2 kΩ y 1 pF, por ejemplo, medí 1.23 ns de retardo contra 1.39 ns teóricos por esa razón.

---

## 8. Cómo funciona por dentro

El archivo se organiza así:

1. **Utilidades.** `num()` convierte `10n` en `1e-8`. `eng()` y `tick()` dan formato de ingeniería.
2. **Lectura del `.raw`.** La clase `Raw` usa `spicelib.RawRead`. Antes de leer, `dedup_raw()` revisa el encabezado: si dos vectores se llaman igual (por ejemplo, las cuatro corrientes `i(abr_out)` de un `dac_bridge`), `spicelib` falla. En ese caso se crea una copia temporal con los nombres `i(abr_out)`, `i(abr_out)#1`, etc., y se borra al terminar. El archivo original no se modifica.
3. **Resolución de nombres.** `Raw.resolve()` acepta el nombre exacto, comodines (`v(a*)`) o un nombre sin prefijo (`vo` se prueba como `v(vo)` y luego como `i(vo)`). No distingue mayúsculas.
4. **Medidas.** `crossings()`, `stats()` y `rise_fall()` trabajan sobre arreglos de `numpy`.
5. **Expresiones.** La clase `Expr` reemplaza las referencias `v(...)` por marcadores, convierte los sufijos SPICE y valida el árbol sintáctico antes de evaluar con `numpy`. Los errores (sintaxis, función desconocida, vector inexistente) se informan con un mensaje claro.
6. **Buses.** `bus_value()` convierte cada bit a 0 o 1 con el umbral y compone el número entero. `draw_bus()` dibuja los hexágonos de cada tramo y se vuelve a calcular cuando cambia el rango de X.
7. **Construcción de la figura** (`main`). Reúne las curvas (vectores y expresiones de cada archivo), decide las filas de la figura (magnitud y fase en AC; una o varias gráficas analógicas; una fila por bus) y las dibuja con ejes compartidos en X.
8. **Cursores.** Son líneas verticales en todos los subplots, controladas por los eventos de ratón y teclado de matplotlib. El mismo código sirve para colocarlas desde `--cursor`.
9. **Salida.** Si hay `--save`, guarda la imagen. Si no hay pantalla, guarda `wave.png`. En otro caso, abre la ventana.

---

## 9. Limitaciones y consejos

- **Un tipo de análisis por figura.** No se pueden mezclar transitorio y AC en el mismo comando.
- **`.step` y `.alter`:** se grafica un solo paso a la vez (`--step N`). Si usaste `alter` o análisis sucesivos, guarda cada resultado en su propio `.raw` (`write archivo.raw ...` justo después de cada análisis) y compáralos pasando varios archivos.
- **`--stack` no aplica a AC**, porque la magnitud y la fase comparten paneles.
- **Los buses se detectan por umbral**, no por conocimiento de la lógica: si una señal no es digital (o está en un nivel intermedio), el valor mostrado puede no tener sentido.
- **Pantalla:** la ventana interactiva necesita un servidor gráfico (en el contenedor, el escritorio VNC). Sin él, usa `--save`.
- **Archivos grandes:** la lectura carga todos los vectores en memoria. Para simulaciones largas, guarda solo los vectores necesarios en el `.raw`.
- **Medidas aproximadas:** `--delay` y `--rise-fall` usan el rango observado en la ventana, no una referencia ideal (véase la sección 7.1).

---

## 10. Referencia rápida

```text
wave.py [archivos.raw] [vectores] [opciones]

Interactivo:   a/b = elegir cursor   clic/arrastre = mover   ← → = 1 px   shift = 10 px
               ctrl = muestra anterior/siguiente   c = cancelar   C = cancelar ambos   y = reescalar Y
Datos:         --xlim 40u 60u   -e 'dif=v(a)-v(c)'   --bus cuenta=a3,a2,a1,a0
Medidas:       --cross NIVEL   --stats   --delay A B   --rise-fall
Salida:        --save fig.png
```
