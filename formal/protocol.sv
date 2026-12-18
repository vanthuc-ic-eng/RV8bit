module protocol(input clk,rst,ir,dr, input [15:0] insn, input [7:0] data, output bad);
    wire [7:0] pc,addr,wd;
    wire iv,dv,we;
    riscv_mini dut(.clk_i(clk), .rst_ni(rst), .imem_valid_o(iv), .imem_ready_i(ir),
        .imem_addr_o(pc), .imem_rdata_i(insn), .dmem_valid_o(dv), .dmem_ready_i(dr),
        .dmem_we_o(we), .dmem_addr_o(addr), .dmem_wdata_o(wd), .dmem_rdata_i(data));
    reg wait_i,wait_d,done_i,done_d;
    reg [7:0] last_pc;
    reg [16:0] payload;
    always @(posedge clk) begin
        wait_i <= rst && iv && !ir;
        wait_d <= rst && dv && !dr;
        done_i <= rst && iv && ir;
        done_d <= rst && dv && dr;
        last_pc <= pc;
        payload <= {we,addr,wd};
    end
    assign bad = (iv && dv) || (we && !dv) ||
        (!rst && (iv || dv || we)) ||
        (rst && ((wait_i && (!iv || pc!=last_pc)) ||
                 (wait_d && (!dv || {we,addr,wd}!=payload)) ||
                 (done_i && iv) || (done_d && dv)));
endmodule
