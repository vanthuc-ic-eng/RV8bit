read_db /pd/build/floorplan.odb

set imem {}
set dmem {}

set block [ord::get_db_block]

foreach pin [$block getBTerms] {
    set name [$pin getName]

    if {[string match "imem_*" $name]} {
        lappend imem $name
    }

    if {[string match "dmem_*" $name]} {
        lappend dmem $name
    }
}

set_io_pin_constraint \
    -pin_names $imem \
    -region left:* -group

set_io_pin_constraint \
    -pin_names $dmem \
    -region right:* -group

set_io_pin_constraint \
    -pin_names {clk_i rst_ni} \
    -region top:*

place_pins \
    -hor_layers met3 \
    -ver_layers met2 \
    -corner_avoidance 5 \
    -min_distance 2

write_db /pd/build/pins.odb
write_def /pd/build/pins.def
write_pin_placement /pd/build/pin_locations.tcl