// Sample the transfer at the completing edge. No idle cycle is required on IF.
a_fetch_stable: assert property (@(posedge clk_i) disable iff (!rst_ni)
    imem_valid_o && !imem_ready_i |=> imem_valid_o && $stable(imem_addr_o));
a_data_stable: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dmem_valid_o && !dmem_ready_i |=> dmem_valid_o &&
    $stable({dmem_addr_o,dmem_we_o,dmem_wdata_o}));
a_exclusive: assert property (@(posedge clk_i) !(imem_valid_o && dmem_valid_o));
a_direction: assert property (@(posedge clk_i) dmem_we_o |-> dmem_valid_o);
a_reset: assert property (@(posedge clk_i)
    !rst_ni |-> !(imem_valid_o || dmem_valid_o || dmem_we_o || write_o || retire_o));
a_fetch_advance: assert property (@(posedge clk_i) disable iff (!rst_ni)
    imem_valid_o && imem_ready_i |=> imem_addr_o == ($past(imem_addr_o) + 8'd2));
a_data_once: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dmem_valid_o && dmem_ready_i |=> !dmem_valid_o);
a_data_stall: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dmem_valid_o && !dmem_ready_i |-> !retire_o && !write_o);
a_write: assert property (@(posedge clk_i) disable iff (!rst_ni) write_o |-> retire_o);
a_no_side_effect: assert property (@(posedge clk_i) disable iff (!rst_ni)
    ((imem_valid_o && !imem_ready_i) || (dmem_valid_o && !dmem_ready_i))
    |-> !(dut.pc_write || dut.reg_write || dut.ir_write));
a_fetch_once: assert property (@(posedge clk_i) disable iff (!rst_ni)
    imem_valid_o && imem_ready_i |=> !imem_valid_o);
