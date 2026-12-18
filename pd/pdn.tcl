read_db /pd/build/tapcell.odb

# Connect the power pins
add_global_connection -net VPWR -pin_pattern {^VPWR$} -power
add_global_connection -net VPWR -pin_pattern {^VPB$} -power
add_global_connection -net VGND -pin_pattern {^VGND$} -ground
add_global_connection -net VGND -pin_pattern {^VNB$} -ground

global_connect

# Voltage domain
set_voltage_domain -name CORE -power VPWR -ground VGND

define_pdn_grid -name core_grid \
    -voltage_domains CORE \
    -pins {met5}

# Standard-cell power rails
add_pdn_stripe -grid core_grid \
    -layer met1 -width 0.48 -followpins

# Vertical straps
add_pdn_stripe -grid core_grid \
    -layer met4 \
    -width 1.6 \
    -pitch 30 \
    -spacing 1.7 \
    -offset 16.32

# Horizontal straps
add_pdn_stripe -grid core_grid \
    -layer met5 \
    -width 1.6 \
    -pitch 30 \
    -spacing 1.7 \
    -offset 16.65

# Connect the metal layers
add_pdn_connect -grid core_grid -layers {met1 met4}
add_pdn_connect -grid core_grid -layers {met4 met5}

pdngen

write_db /pd/build/pdn.odb
write_def /pd/build/pdn.def