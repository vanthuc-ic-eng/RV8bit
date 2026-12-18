read_db /pd/build/cts.odb

set_thread_count 4

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

define_corners TT SS FF

read_liberty -corner TT $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty -corner SS $pdk/lib/sky130_fd_sc_hd__ss_100C_1v60.lib
read_liberty -corner FF $pdk/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib

set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 0

read_sdc /release/constraints/riscv_mini.sdc

set_wire_rc -signal -layer met2
set_wire_rc -clock -layer met3

set_routing_layers \
    -signal met1-met5 \
    -clock met1-met5

set_global_routing_layer_adjustment met1-met5 0.3

global_route \
    -guide_file /pd/build/grt.guide \
    -congestion_report_file /pd/build/congestion.rpt \
    -congestion_iterations 50 \
    -verbose

estimate_parasitics -global_routing

report_worst_slack -max
report_worst_slack -min
report_tns

report_check_types \
    -max_slew \
    -max_capacitance \
    -max_fanout \
    -violators

report_clock_skew

write_db /pd/build/grt.odb
write_def /pd/build/grt.def