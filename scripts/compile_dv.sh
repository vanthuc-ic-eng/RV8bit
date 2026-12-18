#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/dv/obj
verilator --cc --exe --build --trace --assert -j "${JOBS:-2}" \
  --Mdir build/dv/obj --top-module tb -f flist/rtl_synth.f dv/tb.sv "$PWD/dv/driver.cpp"
