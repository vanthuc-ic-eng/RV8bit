source /pd/load.tcl

initialize_floorplan \
    -utilization 45 \
    -aspect_ratio 1.0 \
    -core_space 5 \
    -site unithd

make_tracks

write_db /pd/build/floorplan.odb
write_def /pd/build/floorplan.def