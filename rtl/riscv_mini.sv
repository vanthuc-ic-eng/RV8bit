module riscv_mini (
    input  logic        clk_i,
    input  logic        rst_ni,
    output logic        imem_valid_o,
    input  logic        imem_ready_i,
    output logic [7:0]  imem_addr_o,
    input  logic [15:0] imem_rdata_i,
    output logic        dmem_valid_o,
    input  logic        dmem_ready_i,
    output logic        dmem_we_o,
    output logic [7:0]  dmem_addr_o,
    output logic [7:0]  dmem_wdata_o,
    input  logic [7:0]  dmem_rdata_i
);

    logic       pc_write, ir_write, reg_write, zero;
    logic [1:0] imm_src, alu_src_a, alu_src_b, result_src;
    logic [2:0] alu_ctrl;
    logic [3:0] op;

    // Single phase completion. A held write is a request, not a write pulse.
    logic imem_fire, dmem_fire;
    assign imem_fire = imem_valid_o && imem_ready_i;
    assign dmem_fire = dmem_valid_o && dmem_ready_i;

    controller u_controller (
        .imem_valid_o (imem_valid_o),
        .dmem_valid_o (dmem_valid_o),
        .imem_fire_i  (imem_fire),
        .dmem_fire_i  (dmem_fire),
        .clk_i        (clk_i),
        .rst_ni       (rst_ni),
        .op_i         (op),
        .zero_i       (zero),
        .pc_write_o   (pc_write),
        .mem_write_o  (dmem_we_o),
        .ir_write_o   (ir_write),
        .reg_write_o  (reg_write),
        .imm_src_o    (imm_src),
        .alu_src_a_o  (alu_src_a),
        .alu_src_b_o  (alu_src_b),
        .result_src_o (result_src),
        .alu_ctrl_o   (alu_ctrl)
    );

    datapath u_datapath (
        .load_accept_i (dmem_fire && !dmem_we_o),
        .addr_hold_i   (dmem_valid_o && !dmem_ready_i),
        .clk_i        (clk_i),
        .rst_ni       (rst_ni),
        .pc_write_i   (pc_write),
        .ir_write_i   (ir_write),
        .reg_write_i  (reg_write),
        .imm_src_i    (imm_src),
        .alu_src_a_i  (alu_src_a),
        .alu_src_b_i  (alu_src_b),
        .result_src_i (result_src),
        .alu_ctrl_i   (alu_ctrl),
        .op_o         (op),
        .zero_o       (zero),
        .imem_addr_o  (imem_addr_o),
        .imem_rdata_i (imem_rdata_i),
        .dmem_addr_o  (dmem_addr_o),
        .dmem_wdata_o (dmem_wdata_o),
        .dmem_rdata_i (dmem_rdata_i)
    );

endmodule
