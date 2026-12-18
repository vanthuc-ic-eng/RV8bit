proc cell_ids {ranges} {
    set names {}
    foreach {first last} $ranges {
        for {set i $first} {$i <= $last} {incr i} {
            lappend names [format "_%03d_" $i]
        }
    }
    return $names
}

set block [ord::get_db_block]

# Register file
set rf [cell_ids {
    586 586 592 592 598 598
    605 605 611 611 618 618
    624 624 629 685 779 842
}]

foreach inst [$block getInsts] {
    set name [$inst getName]
    if {[string match "u_datapath.u_regfile.*" $name]} {
        lappend rf $name
    }
}

# ALU and writeback cone
set alu [cell_ids {
    368 368 376 376 530 585
    587 591 593 597 599 604
    606 610 612 617 619 623
    625 628
}]

# Controller cone
set ctl [concat [cell_ids {
    361 362 364 367 369 370
    379 412 414 421 760 766
    774 778
}] {
    u_controller.u_ctl
    u_controller.u_iv
    u_controller.u_alu
}]

set groups [dict create RF $rf ALU_WB $alu CTL $ctl]

# Validate instance names
dict for {group names} $groups {
    foreach name $names {
        if {[$block findInst $name] == "NULL"} {
            error "Instance not found: $name"
        }
    }
    puts "$group: [llength $names] cells"
}