read_db /pd/build/grt.odb

set_thread_count 4

set_routing_layers \
    -signal met1-met5 \
    -clock met1-met5

detailed_route \
    -bottom_routing_layer met1 \
    -top_routing_layer met5 \
    -output_drc /pd/build/drt_drc.rpt \
    -output_maze /pd/build/drt_maze.log \
    -droute_end_iter 64 \
    -verbose 1

puts "DRT violations: [detailed_route_num_drvs]"

write_db /pd/build/drt.odb
write_def /pd/build/drt.def