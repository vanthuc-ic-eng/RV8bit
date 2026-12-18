# SKY130 HD baseline from the 100 MHz OpenLane run.
# Confirm the I/O and reset values with the integration team before signoff.
# See spec/protocol.md.

set clock_period_ns 10.0
if {[info exists ::env(CLOCK_PERIOD)]} {
    set clock_period_ns $::env(CLOCK_PERIOD)
}

set clock_port [get_ports clk_i]
create_clock -name clk_i -period $clock_period_ns $clock_port
set core_clock [get_clocks clk_i]
set_clock_uncertainty 0.25 $core_clock
set_clock_transition 0.15 $core_clock

set data_inputs [get_ports {imem_rdata_i[*] dmem_rdata_i[*] imem_ready_i dmem_ready_i}]
set data_outputs [get_ports {imem_addr_o[*] dmem_addr_o[*] dmem_wdata_o[*] dmem_we_o imem_valid_o dmem_valid_o}]
set reset_port [get_ports rst_ni]

# Baseline I/O assumptions, in ns.
set_input_delay -clock $core_clock -min 2.0 $data_inputs
set_input_delay -clock $core_clock -max 2.0 $data_inputs
set_output_delay -clock $core_clock -min 2.0 $data_outputs
set_output_delay -clock $core_clock -max 2.0 $data_outputs

# Provisional model for reset deassertion synchronized at the SoC level.
set_input_delay -clock $core_clock -min 2.0 $reset_port
set_input_delay -clock $core_clock -max 2.0 $reset_port

# Loads are in pF, the SKY130 HD library unit.
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin Y [all_inputs]
set_load 0.033442 $data_outputs
set_max_transition 0.75 [current_design]
set_max_capacitance 0.20 [current_design]
set_max_fanout 10 [current_design]

# OpenLane uses an ideal clock for STA before CTS.
if {[info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS)} {
    unset_propagated_clock $core_clock
} else {
    set_propagated_clock $core_clock
}
