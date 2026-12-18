module datapath (
    input  logic        clk_i,
    input  logic        rst_ni,
    input  logic        load_accept_i,
    input  logic        addr_hold_i,
    input  logic        pc_write_i,
    input  logic        ir_write_i,
    input  logic        reg_write_i,
    input  logic [1:0]  imm_src_i,
    input  logic [1:0]  alu_src_a_i,
    input  logic [1:0]  alu_src_b_i,
    input  logic [1:0]  result_src_i,
    input  logic [2:0]  alu_ctrl_i,
    output logic [3:0]  op_o,
    output logic        zero_o,
    output logic [7:0]  imem_addr_o,
    input  logic [15:0] imem_rdata_i,
    output logic [7:0]  dmem_addr_o,
    output logic [7:0]  dmem_wdata_o,
    input  logic [7:0]  dmem_rdata_i
);

    logic [7:0]  pc_q, old_pc_q, data_q;
    logic [15:0] instr_q;
    logic [7:0]  rd1, rd2, reg_a_q, reg_b_q, imm_ext;
    logic [7:0]  src_a, src_b, alu_result, alu_out_q, result;

    flopenr #(.WIDTH(8)) u_pc_reg (
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .en_i   (pc_write_i),
        .d_i    (result),
        .q_o    (pc_q)
    );

    flopenr #(.WIDTH(8)) u_oldpc_reg (
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .en_i   (ir_write_i),
        .d_i    (pc_q),
        .q_o    (old_pc_q)
    );

    flopenr #(.WIDTH(16)) u_ir_reg (
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .en_i   (ir_write_i),
        .d_i    (imem_rdata_i),
        .q_o    (instr_q)
    );

    flopenr #(.WIDTH(8)) u_data_reg (
        .en_i   (load_accept_i),
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .d_i    (dmem_rdata_i),
        .q_o    (data_q)
    );

    assign imem_addr_o = pc_q;
    assign op_o        = instr_q[15:12];

    regfile u_regfile (
        .clk_i    (clk_i),
        .rst_ni   (rst_ni),
        .we_i     (reg_write_i),
        .raddr1_i (instr_q[8:6]),
        .raddr2_i (instr_q[5:3]),
        .waddr_i  (instr_q[11:9]),
        .wdata_i  (result),
        .rdata1_o (rd1),
        .rdata2_o (rd2)
    );

    flopr #(.WIDTH(8)) u_a_reg (
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .d_i    (rd1),
        .q_o    (reg_a_q)
    );

    flopr #(.WIDTH(8)) u_b_reg (
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .d_i    (rd2),
        .q_o    (reg_b_q)
    );

    extend u_extend (
        .instr_i   (instr_q[11:0]),
        .imm_src_i (imm_src_i),
        .imm_ext_o (imm_ext)
    );

    assign dmem_wdata_o = reg_b_q;

    mux3 #(.WIDTH(8)) u_srca_mux (
        .d0_i  (pc_q),
        .d1_i  (old_pc_q),
        .d2_i  (reg_a_q),
        .sel_i (alu_src_a_i),
        .y_o   (src_a)
    );

    mux3 #(.WIDTH(8)) u_srcb_mux (
        .d0_i  (reg_b_q),
        .d1_i  (imm_ext),
        .d2_i  (8'd2),
        .sel_i (alu_src_b_i),
        .y_o   (src_b)
    );

    alu u_alu (
        .a_i        (src_a),
        .b_i        (src_b),
        .alu_ctrl_i (alu_ctrl_i),
        .result_o   (alu_result),
        .zero_o     (zero_o)
    );

    // A repeated MEMREAD/MEMWRITE must not replace the effective address.
    flopenr #(.WIDTH(8)) u_aluout_reg (
        .en_i   (!addr_hold_i),
        .clk_i  (clk_i),
        .rst_ni (rst_ni),
        .d_i    (alu_result),
        .q_o    (alu_out_q)
    );

    mux4 #(.WIDTH(8)) u_result_mux (
        .d0_i  (alu_out_q),
        .d1_i  (data_q),
        .d2_i  (alu_result),
        .d3_i  (imm_ext),
        .sel_i (result_src_i),
        .y_o   (result)
    );

    assign dmem_addr_o = alu_out_q;

endmodule
