#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
obj_dir=build/dv/obj
if [[ "${RV8_COVERAGE:-0}" == 1 ]]; then obj_dir=build/coverage/obj; fi
mkdir -p "$obj_dir"
coverage_args=()
if [[ "${RV8_COVERAGE:-0}" == 1 ]]; then
  coverage_args=(--coverage-line --coverage-toggle --coverage-user)
fi
verilator --cc --exe --build --trace --assert "${coverage_args[@]}" -j "${JOBS:-2}" \
  --Mdir "$obj_dir" --top-module tb -f flist/rtl_synth.f dv/tb.sv "$PWD/dv/driver.cpp"
