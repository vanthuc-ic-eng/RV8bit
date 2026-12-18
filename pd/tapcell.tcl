read_db /pd/build/pins.odb

tapcell \
    -distance 13 \
    -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1 \
    -endcap_master sky130_fd_sc_hd__decap_3

write_db /pd/build/tapcell.odb
write_def /pd/build/tapcell.def