read_db /pd/build/drt.odb

set_thread_count 4

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

define_corners TT SS FF

read_liberty -corner TT $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty -corner SS $pdk/lib/sky130_fd_sc_hd__ss_100C_1v60.lib
read_liberty -corner FF $pdk/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib

set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 0

read_sdc /release/constraints/riscv_mini.sdc

# Extract parasitics
set rules /sky-pdk/sky130A/libs.tech/openlane/rules.openrcx.sky130A.nom.calibre

define_process_corner -ext_model_index 0 NOM

extract_parasitics -ext_model_file $rules

write_spef /pd/build/view_post_route.spef

foreach corner {TT SS FF} {
    read_spef -corner $corner /pd/build/view_post_route.spef
}

report_worst_slack -max
report_worst_slack -min
report_tns
gui::fit
