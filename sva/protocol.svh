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
a_consume: assert property (@(posedge clk_i) disable iff (!rst_ni)
    retire_o && !dut.i_fire |=> !dut.u_controller.valid_q);
a_refill: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.i_fire |=> dut.u_controller.valid_q &&
    instr_o == $past(imem_rdata_i) && pc_o == $past(imem_addr_o));
a_no_speculation: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.redirect |-> !imem_valid_o);
a_fallthrough: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.u_controller.valid_q && dut.u_controller.branch_q && !dut.equal |-> imem_valid_o);
a_read_a: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.u_controller.valid_q |-> dut.u_datapath.sel_a_q == ((instr_o[15:12] == 11) ? 8'd0 : (8'b1 << instr_o[8:6])));
a_read_b: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.u_controller.valid_q && !(instr_o[15:12] inside {4'h3,4'h8,4'hb})
    |-> dut.u_datapath.sel_b_q == (8'b1 << instr_o[5:3]));
a_dm_decode: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dut.u_controller.valid_q |-> dmem_valid_o == (instr_o[15:13] == 3'b100));
a_dest: assert property (@(posedge clk_i) disable iff (!rst_ni)
    write_o |-> write_addr_o == instr_o[11:9]);
a_empty: assert property (@(posedge clk_i) disable iff (!rst_ni)
    !dut.u_controller.valid_q |-> !(retire_o || dmem_valid_o || write_o || dut.redirect));
a_memory: assert property (@(posedge clk_i) disable iff (!rst_ni)
    dmem_valid_o |-> (retire_o == dmem_ready_i) && (write_o == (dmem_ready_i && !dmem_we_o)));
