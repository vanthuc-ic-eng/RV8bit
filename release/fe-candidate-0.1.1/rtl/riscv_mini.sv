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

    logic i_fire, d_fire, reg_write, redirect;
    logic use_imm, load, equal;
    logic [3:0] op;
    logic [2:0] alu_ctrl;
    logic [1:0] imm_src;

    assign i_fire = imem_valid_o && imem_ready_i;
    assign d_fire = dmem_valid_o && dmem_ready_i;

    controller u_controller (
        .clk_i(clk_i), .rst_ni(rst_ni), .op_i(op), .equal_i(equal),
        .imem_fire_i(i_fire), .dmem_fire_i(d_fire),
        .imem_valid_o(imem_valid_o), .dmem_valid_o(dmem_valid_o),
        .mem_write_o(dmem_we_o),
        .reg_write_o(reg_write), .redirect_o(redirect),
        .use_imm_o(use_imm), .load_o(load),
        .imm_src_o(imm_src), .alu_ctrl_o(alu_ctrl)
    );
    datapath u_datapath (
        .mem_i(dmem_valid_o), .store_i(dmem_we_o),
        .clk_i(clk_i), .rst_ni(rst_ni), .imem_fire_i(i_fire),
        .reg_write_i(reg_write),
        .redirect_i(redirect),
        .use_imm_i(use_imm), .load_i(load), .imm_src_i(imm_src),
        .alu_ctrl_i(alu_ctrl), .fetch_op_o(op), .equal_o(equal),
        .imem_addr_o(imem_addr_o), .imem_rdata_i(imem_rdata_i),
        .dmem_addr_o(dmem_addr_o), .dmem_wdata_o(dmem_wdata_o),
        .dmem_rdata_i(dmem_rdata_i)
    );
endmodule
