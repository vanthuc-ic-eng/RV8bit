// Verification-only probes. The synthesis list never includes this module.
module tb (
    input logic clk_i, rst_ni, imem_ready_i, dmem_ready_i,
    input logic [15:0] imem_rdata_i,
    input logic [7:0] dmem_rdata_i,
    output logic imem_valid_o, dmem_valid_o, dmem_we_o,
    output logic [7:0] imem_addr_o, dmem_addr_o, dmem_wdata_o,
    output logic retire_o,
    output logic [7:0] pc_o, next_pc_o, write_data_o,
    output logic [2:0] write_addr_o,
    output logic [15:0] instr_o,
    output logic [63:0] rf_o,
    output logic write_o
);
    riscv_mini dut (
        .clk_i, .rst_ni, .imem_addr_o, .imem_rdata_i,
        .dmem_addr_o, .dmem_wdata_o, .dmem_rdata_i, .dmem_we_o,
        .imem_valid_o, .imem_ready_i, .dmem_valid_o, .dmem_ready_i
    );
    // The optimized machine carries decoded fields. These tags are DV only.
    always_ff @(posedge clk_i) begin
        if (dut.i_fire) begin
            pc_o <= imem_addr_o;
            instr_o <= imem_rdata_i;
        end
    end
    assign write_addr_o = dut.u_datapath.u_regfile.waddr_i;
    assign write_data_o = dut.u_datapath.u_regfile.wdata_i;
    // Before retirement, the fetch PC already holds the fall-through address.
    assign retire_o = dut.u_controller.retire;
    assign next_pc_o = dut.redirect ? dut.u_datapath.target : imem_addr_o;
    assign write_o = dut.reg_write;
    for (genvar i=0; i<8; ++i) begin : g_rf
        assign rf_o[i*8 +: 8] = dut.u_datapath.u_regfile.regs[i];
    end
    `include "sva/protocol.svh"
endmodule
