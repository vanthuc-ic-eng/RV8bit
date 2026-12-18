read_db /pd/build/placement.odb

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

define_corners TT SS FF

read_liberty -corner TT $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty -corner SS $pdk/lib/sky130_fd_sc_hd__ss_100C_1v60.lib
read_liberty -corner FF $pdk/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib

set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
set ::env(CLOCK_PERIOD) 10.0

read_sdc /release/constraints/riscv_mini.sdc

set_wire_rc -signal -layer met2
set_wire_rc -clock -layer met3

estimate_parasitics -placement

report_design_area

foreach corner {TT SS FF} {
    report_checks -corner $corner \
        -path_delay max \
         \
        > /pd/build/place_${corner}_setup.rpt

    report_checks -corner $corner \
        -path_delay min \
         \
        > /pd/build/place_${corner}_hold.rpt
}

report_worst_slack -max
report_worst_slack -min
report_tns