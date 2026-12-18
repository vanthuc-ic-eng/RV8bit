read_db /pd/build/placement.odb

set_thread_count 4

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

define_corners TT SS FF

read_liberty -corner TT $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty -corner SS $pdk/lib/sky130_fd_sc_hd__ss_100C_1v60.lib
read_liberty -corner FF $pdk/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib

set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1

read_sdc /release/constraints/riscv_mini.sdc

set_wire_rc -signal -layer met2
set_wire_rc -clock -layer met3

estimate_parasitics -placement

# Clock tree synthesis
clock_tree_synthesis \
    -root_buf sky130_fd_sc_hd__clkbuf_16 \
    -buf_list {
        sky130_fd_sc_hd__clkbuf_8
        sky130_fd_sc_hd__clkbuf_4
        sky130_fd_sc_hd__clkbuf_2
    } \
    -sink_clustering_enable \
    -sink_clustering_size 25 \
    -sink_clustering_max_diameter 50 \
    -obstruction_aware -dont_use_dummy_load

# Legalize newly inserted clock buffers
detailed_placement

global_connect
check_placement -verbose

# Switch from ideal to propagated clock
set_propagated_clock [all_clocks]

estimate_parasitics -placement

report_cts
report_clock_skew
report_design_area

report_worst_slack -max
report_worst_slack -min
report_tns

write_db /pd/build/cts.odb
write_def /pd/build/cts.def