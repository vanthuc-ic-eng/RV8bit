// In-order IF/X. Only the X slot owns architectural side effects.
// A data transfer owns the interface until accepted.
module controller (
    input  logic clk_i, rst_ni,
    input  logic imem_fire_i, dmem_fire_i, equal_i,
    input  logic [3:0] op_i,
    output logic imem_valid_o, dmem_valid_o, mem_write_o,
    output logic reg_write_o, redirect_o,
    output logic use_imm_o, load_o,
    output logic [1:0] imm_src_o,
    output logic [2:0] alu_ctrl_o
);
    logic valid_q, branch_q, jump_q, store, memory, alu_op, retire;
    logic [2:0] alu_d;
    logic accept_ctl, accept_alu;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_ctl (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(imem_fire_i), .X(accept_ctl));
`else
    assign accept_ctl = imem_fire_i;
`endif
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_2 u_alu (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(imem_fire_i), .X(accept_alu));
`else
    assign accept_alu = imem_fire_i;
`endif

    // Decode the incoming opcode in IF. Retain LB/SB until the data handshake.
    always_ff @(posedge clk_i) begin
        load_o <= (accept_ctl && op_i == 8) || (dmem_valid_o && !dmem_fire_i && load_o);
        store <= (accept_ctl && op_i == 9) || (dmem_valid_o && !dmem_fire_i && store);
        // Control transfers and ALU operations always retire in one X cycle.
        // Only memory state can be held. Clear transient controls on a bubble.
        branch_q <= accept_ctl && op_i == 10;
        jump_q <= accept_ctl && op_i == 11;
        alu_op <= accept_ctl && op_i <= 5;
        use_imm_o <= accept_alu && op_i == 3;
        alu_ctrl_o <= accept_alu ? alu_d : 3'd0;
    end
    assign memory = store || load_o;
    // Valid is independent of ready. A stalled fetch never blocks an older ALU.
    logic allow_if;
    assign allow_if = rst_ni && !(valid_q && memory) && !redirect_o;
`ifdef SCL_sky130_fd_sc_hd
    sky130_fd_sc_hd__buf_4 u_iv (
`ifdef USE_POWER_PINS
        .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
        .A(allow_if), .X(imem_valid_o));
`else
    assign imem_valid_o = allow_if;
`endif

    assign dmem_valid_o = rst_ni && valid_q && memory;
    assign mem_write_o  = dmem_valid_o && store;
    assign retire       = valid_q && (!memory || dmem_fire_i);
    assign reg_write_o  = retire && (alu_op || load_o);
    assign redirect_o   = valid_q && (jump_q || (branch_q && equal_i));

    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            valid_q       <= 1'b0;
        end else begin
            valid_q       <= imem_fire_i || (valid_q && !retire);
        end
    end

    assign imm_src_o = (op_i == 11) ? 2'b10 : {1'b0, op_i == 9};
    always_comb begin
        case (op_i)
            4'h1: alu_d = 3'b001;
            4'h2: alu_d = 3'b101;
            4'h4: alu_d = 3'b010;
            4'h5: alu_d = 3'b011;
            default: alu_d = 3'b000;
        endcase
    end
endmodule
