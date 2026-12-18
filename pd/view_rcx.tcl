read_db /pd/build/rcx.odb
read_liberty /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
read_sdc /release/constraints/riscv_mini.sdc
set_propagated_clock [all_clocks]
gui::fit
