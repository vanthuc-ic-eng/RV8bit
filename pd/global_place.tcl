read_db /pd/build/pdn.odb

global_placement \
    -density 0.55 \
    -disable_timing_driven \
    -disable_routability_driven

write_db /pd/build/gpl.odb
write_def /pd/build/gpl.def