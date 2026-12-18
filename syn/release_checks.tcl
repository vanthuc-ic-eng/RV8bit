# Additional read-only STA queries; this file does not alter FE12 constraints.
set pvt [lindex $argv 0]
set out "/work/openlane/runs/fe/checks/$pvt"
file mkdir $out
set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 1
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
read_liberty /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__${pvt}.lib
read_verilog /work/openlane/runs/fe/06-yosys-synthesis/riscv_mini.nl.v
link_design riscv_mini
read_sdc /work/constraints/riscv_mini.sdc
puts "CLOCK_COUNT [llength [get_clocks *]]"
puts "PORT_COUNT [llength [get_ports *]]"
puts "DATA_INPUT_COUNT [llength [get_ports {imem_rdata_i[*] dmem_rdata_i[*] imem_ready_i dmem_ready_i}]]"
puts "DATA_OUTPUT_COUNT [llength [get_ports {imem_addr_o[*] dmem_addr_o[*] dmem_wdata_o[*] dmem_we_o imem_valid_o dmem_valid_o}]]"
check_setup -verbose > $out/check_setup.rpt
report_check_types -max_slew -max_cap -max_fanout -violators > $out/electrical.rpt
foreach delay {max min} {
    report_checks -path_delay $delay -sort_by_slack -group_count 10 -fields {slew cap input nets fanout} -format full_clock_expanded > $out/global.$delay.rpt
    report_checks -path_delay $delay -from [get_ports rst_ni] -group_count 10 > $out/reset.$delay.rpt
    foreach pin {imem_ready_i dmem_ready_i imem_valid_o dmem_valid_o dmem_addr_o dmem_we_o dmem_wdata_o} {
        if {[string match *_i $pin]} {set select -from} else {set select -to}
        report_checks $select [get_ports $pin] -path_delay $delay -sort_by_slack -group_count 10 > $out/$pin.$delay.rpt
    }
}
exit
