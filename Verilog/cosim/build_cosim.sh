#!/bin/bash
# Reemplazo manual de "ngspice vlnggen modulo.v" (ngspice 46 pasa a minusculas las
# opciones que le manda a Verilator). Uso: ./build_cosim.sh counter.v [opciones Verilator]
# Resultado: counter.so   (para --timing usa: ./build_cosim.sh modulo.v --timing)
set -e
V="$1"; [ -f "$V" ] || { echo "Uso: $0 modulo.v"; exit 1; }
shift
BASE="${V%.v}"; OBJ="${BASE}_obj_dir"
SHIM=$(find /foss /usr/share /usr/local -name verilator_shim.cpp 2>/dev/null | head -1)
[ -n "$SHIM" ] || { echo "No encuentro verilator_shim.cpp (src de los scripts de ngspice)"; exit 1; }
SRC=$(dirname "$SHIM")
rm -rf "$OBJ"
# 1) Verilog -> C++
verilator -Mdir "$OBJ" --prefix Vlng --CFLAGS -fpic --cc "$V" "$@"
# 2) cabeceras con los puertos del modulo (lo que hace vlnggen internamente)
( cd "$OBJ"
  echo "/* Generated code: do not edit. */" | tee inputs.h outputs.h inouts.h >/dev/null
  sed -n -e 's/VL_INOUT\([0-9]*\)(&\(.*\);/VL_DATA(\1,\2/p' Vlng.h >> inouts.h
  sed -n -e 's/VL_IN\([0-9]*\)(&\(.*\);/VL_DATA(\1,\2/p'    Vlng.h >> inputs.h
  sed -n -e 's/VL_OUT\([0-9]*\)(&\(.*\);/VL_DATA(\1,\2/p'   Vlng.h >> outputs.h )
# 3) compilar con el codigo de ngspice
verilator -Mdir "$OBJ" --prefix Vlng --CFLAGS -I"$SRC" --CFLAGS -fpic \
  --cc --build --exe "$SRC/verilator_main.cpp" "$SRC/verilator_shim.cpp" "$V" "$@"
# 4) libreria compartida
g++ --shared "$OBJ/verilator_shim.o" "$OBJ/verilated.o" "$OBJ/verilated_threads.o" \
  "$OBJ/Vlng__ALL.a" -pthread -lpthread -o "$BASE.so"
echo "Listo: $BASE.so"
