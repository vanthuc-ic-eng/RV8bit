module datapath (
    input  logic clk_i, rst_ni, imem_fire_i,
    input  logic mem_i, store_i, reg_write_i, redirect_i,
    input  logic use_imm_i, load_i,
    input  logic [1:0] imm_src_i,
    input  logic [2:0] alu_ctrl_i,
    output logic [3:0] fetch_op_o,
    output logic equal_o,
    output logic [7:0] imem_addr_o, dmem_addr_o, dmem_wdata_o,
    input  logic [15:0] imem_rdata_i,
    input  logic [7:0] dmem_rdata_i
);
    logic [7:0] pc_q, rd1, rd2, imm, result, writeback, target;
    logic [3:0] capture;
    logic [7:0] imm_q;
    logic [2:0] rd_q, rd_d;
    // Buffer the short destination-register feedback path in the HD mapping.
    for (genvar a=0; a<3; a=a+1) begin : g_dest
`ifdef SCL_sky130_fd_sc_hd
        sky130_fd_sc_hd__buf_2 u_data (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(capture[0] ? imem_rdata_i[9+a] : rd_q[a]), .X(rd_d[a]));
`else
        assign rd_d[a] = capture[0] ? imem_rdata_i[9+a] : rd_q[a];
`endif
    end
    logic unused_zero;
    logic [7:0] sel_a_q, sel_b_q;
    logic reset_pc_n, reset_rf_n;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_pc_rst (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(rst_ni), .X(reset_pc_n));
`else
    assign reset_pc_n = rst_ni;
`endif
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_rf_rst (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(rst_ni), .X(reset_rf_n));
`else
    assign reset_rf_n = rst_ni;
`endif
    for (genvar g=0; g<4; g=g+1) begin : g_capture
`ifdef SCL_sky130_fd_sc_hd
        sky130_fd_sc_hd__buf_2 u_capture (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(imem_fire_i), .X(capture[g]));
`else
        assign capture[g] = imem_fire_i;
`endif
    end

    // IF computes the branch target. The X slot only resolves direction.
    // Two local select drivers keep the redirect load bounded.
    logic steer, steer2;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_steer2 (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(redirect_i), .X(steer2));
`else
    assign steer2 = redirect_i;
`endif

`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_4 u_steer (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(redirect_i), .X(steer));
`else
    assign steer = redirect_i;
`endif
    wire [7:0] pc_next = pc_q + 8'd2;
    assign imem_addr_o = pc_q;
    assign target = imm_q;
    always_ff @(posedge clk_i or negedge reset_pc_n) begin
        if (!reset_pc_n)         pc_q <= 8'd0;
        else if (redirect_i || imem_fire_i) begin
            pc_q[3:0] <= steer ? target[3:0] : pc_next[3:0];
            pc_q[7:4] <= steer2 ? target[7:4] : pc_next[7:4];
        end
    end

    // Only valid instructions can commit. Payload is held through a stalled transfer.
    always_ff @(posedge clk_i) begin
        rd_q <= rd_d;
        if (capture[1]) sel_a_q <= (fetch_op_o == 11) ? 8'd0 : (8'b1 << imem_rdata_i[8:6]);
        if (capture[2]) sel_b_q <= (fetch_op_o == 3 || fetch_op_o == 8 || fetch_op_o == 11) ?
                8'd0 : (8'b1 << imem_rdata_i[5:3]);
    end

    logic bsel;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_bsel (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(fetch_op_o == 10), .X(bsel));
`else
    assign bsel = fetch_op_o == 10;
`endif
    // Offset is relative to the PC of the instruction being accepted.
    wire [7:0] branch_offset = {{2{imem_rdata_i[11]}},imem_rdata_i[11:9],imem_rdata_i[2:0]};
    always_ff @(posedge clk_i) begin
        if (capture[3] && (fetch_op_o[3] || fetch_op_o == 3)) imm_q <= bsel ? pc_q + branch_offset : imm;
    end
    // Isolate the externally loaded address/data buses when not selected.
    wire [7:0] ea = rd1 + imm_q;
    logic data_req;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_mem_en (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(mem_i), .X(data_req));
`else
    assign data_req = mem_i;
`endif
    for (genvar h=0; h<8; h=h+1) begin : g_addr
`ifdef SCL_sky130_fd_sc_hd
        sky130_fd_sc_hd__and2_4 u_addr (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(ea[h]), .B(data_req), .X(dmem_addr_o[h]));
`else
        assign dmem_addr_o[h] = ea[h] && data_req;
`endif
    end
    assign fetch_op_o = imem_rdata_i[15:12];
    assign equal_o = (rd1 == rd2);
    logic wr_gate;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_store_en (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(store_i), .X(wr_gate));
`else
    assign wr_gate = store_i;
`endif
    assign dmem_wdata_o = wr_gate ? rd2 : 8'd0;
    logic select_load;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_wb (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(load_i), .X(select_load));
`else
    assign select_load = load_i;
`endif
    assign writeback = select_load ? dmem_rdata_i : result;

    regfile u_regfile (
        .clk_i(clk_i), .rst_ni(reset_rf_n), .we_i(reg_write_i),
        .raddr1_i(sel_a_q), .raddr2_i(sel_b_q),
        .waddr_i(rd_q), .wdata_i(writeback),
        .rdata1_o(rd1), .rdata2_o(rd2)
    );
    extend u_extend (
        .instr_i(imem_rdata_i[11:0]), .imm_src_i(imm_src_i), .imm_ext_o(imm)
    );
    alu u_alu (
        .a_i(rd1), .b_i(use_imm_i ? imm_q : rd2),
        .alu_ctrl_i(alu_ctrl_i), .result_o(result), .zero_o(unused_zero)
    );
endmodule
