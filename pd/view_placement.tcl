read_db /pd/build/placement.odb

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

read_liberty $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib

set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1

read_sdc /release/constraints/riscv_mini.sdc

source /pd/groups.tcl

gui::clear_highlights -1

foreach name $rf {
    gui::highlight_inst $name 0
}

foreach name $alu {
    gui::highlight_inst $name 1
}

foreach name $ctl {
    gui::highlight_inst $name 2
}