# Read-only query on the FE12 netlist, separate from the 12 OpenLane steps.
set pvt [lindex $argv 0]
set out "/work/openlane/runs/fe/ports/$pvt"
file mkdir $out
set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
read_liberty /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__${pvt}.lib
read_verilog /work/openlane/runs/fe/06-yosys-synthesis/riscv_mini.nl.v
link_design riscv_mini
read_sdc /work/constraints/riscv_mini.sdc
foreach kind {max min} {
    report_checks -sort_by_slack -path_delay $kind -digits 6 -group_count 1 > $out/global.$kind.rpt
    foreach pin {imem_ready_i dmem_ready_i imem_valid_o dmem_valid_o} {
        set dir [expr {[string match *_i $pin] ? "-from" : "-to"}]
        report_checks $dir [get_ports $pin] -sort_by_slack -path_delay $kind \
            -fields {slew cap input nets fanout} -format full_clock_expanded -digits 6 \
            -group_count 5 > $out/$pin.$kind.rpt
    }
}
exit
