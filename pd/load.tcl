set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

read_lef $pdk/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $pdk/lef/sky130_fd_sc_hd.lef

read_liberty $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib

read_verilog /release/netlist/riscv_mini.nl.v
link_design riscv_mini

set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
set ::env(CLOCK_PERIOD) 10.0

read_sdc /release/constraints/riscv_mini.sdc

report_design_area

