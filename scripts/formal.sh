#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/formal
{
    while read -r f; do echo "read_verilog -sv $f"; done < flist/rtl_synth.f
    cat <<'YS'
read_verilog -sv formal/protocol.sv
prep -top protocol -flatten
memory_map
async2sync
opt_clean
sat -seq 12 -set-at 1 rst 0 -set rst 1 -verify -prove bad 0 -show-inputs -show-outputs -dump_vcd build/formal/protocol.vcd
YS
} > build/formal/protocol.ys
yosys -ql build/formal/protocol.log build/formal/protocol.ys
grep -F 'SUCCESS' build/formal/protocol.log
