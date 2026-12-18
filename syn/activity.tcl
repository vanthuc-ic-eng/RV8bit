set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
read_liberty /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_verilog /work/openlane/runs/fe/06-yosys-synthesis/riscv_mini.nl.v
link_design riscv_mini
read_sdc /work/constraints/riscv_mini.sdc
read_vcd -scope gate_replay/dut [lindex $argv 0]
report_power -digits 8
exit
