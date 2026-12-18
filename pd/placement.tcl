read_db /pd/build/gpl.odb

source /pd/groups.tcl

# Region coordinates: llx lly urx ury (micron)
set regions [dict create \
    RF     {8 8 70 96} \
    ALU_WB {73 8 130 55} \
    CTL    {73 60 130 90} \
]

dict for {name rect} $regions {
    lassign $rect x1 y1 x2 y2

    set region [odb::dbRegion_create $block $name]
    $region setRegionType EXCLUSIVE

    odb::dbBox_create $region \
        [ord::microns_to_dbu $x1] \
        [ord::microns_to_dbu $y1] \
        [ord::microns_to_dbu $x2] \
        [ord::microns_to_dbu $y2]

    set group [odb::dbGroup_create $region $name]

    foreach inst_name [dict get $groups $name] {
        $group addInst [$block findInst $inst_name]
    }
}

detailed_placement -max_displacement {140 140}

check_placement -verbose

write_db /pd/build/placement.odb
write_def /pd/build/placement.def