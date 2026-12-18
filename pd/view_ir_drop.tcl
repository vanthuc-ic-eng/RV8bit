read_db /pd/build/drt.odb

set_thread_count 4

set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd

define_corners TT

read_liberty -corner TT $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib

set ::env(CLOCK_PERIOD) 10.0
set ::env(OPENLANE_SDC_IDEAL_CLOCKS) 0

read_sdc /release/constraints/riscv_mini.sdc

read_spef -corner TT /pd/build/view_post_route.spef

# Power supply
set_pdnsim_net_voltage -net VPWR -voltage 1.8
set_pdnsim_net_voltage -net VGND -voltage 0.0

# Power grid connectivity
check_power_grid -net VPWR
check_power_grid -net VGND

# VDD analysis
analyze_power_grid \
    -net VPWR \
    -corner TT \
    -source_type FULL \
    -voltage_file /pd/build/view_vdd_voltage.csv \
    -enable_em \
    -em_outfile /pd/build/view_vdd_em.csv

# Ground analysis
analyze_power_grid \
    -net VGND \
    -corner TT \
    -source_type FULL \
    -voltage_file /pd/build/view_gnd_voltage.csv
gui::fit
