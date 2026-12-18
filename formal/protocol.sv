// Interface-only shadow scheduler, with arbitrary instructions, data and readiness.
// Check request timing without peeking at the DUT. BEQ direction depends on
// architectural state, so either direction is allowed for the BEQ cycle.
module protocol(input clk,rst,ir,dr, input [15:0] insn, input [7:0] data, output bad);
    wire [7:0] pc,addr,wd;
    wire iv,dv,we;
    riscv_mini dut(.clk_i(clk), .rst_ni(rst), .imem_valid_o(iv), .imem_ready_i(ir),
        .imem_addr_o(pc), .imem_rdata_i(insn), .dmem_valid_o(dv), .dmem_ready_i(dr),
        .dmem_we_o(we), .dmem_addr_o(addr), .dmem_wdata_o(wd), .dmem_rdata_i(data));
    reg memory, store, branch, jump, wait_i, wait_d, done_i;
    reg [7:0] last_pc, jump_target;
    reg [16:0] payload;
    always @(posedge clk) begin
        wait_i <= rst && iv && !ir;
        wait_d <= rst && dv && !dr;
        done_i <= rst && iv && ir;
        last_pc <= pc;
        payload <= {we,addr,wd};
        branch <= rst && iv && ir && insn[15:12]==10;
        jump <= rst && iv && ir && insn[15:12]==11;
        if (iv && ir) jump_target <= insn[7:0];
        if (!rst) begin
            memory <= 0;
            store <= 0;
        end else if (iv && ir) begin
            memory <= insn[15:13]==4;
            store <= insn[15:12]==9;
        end else if (dr) begin
            memory <= 0;
            store <= 0;
        end
    end
    reg check_jump;
    always @(posedge clk) check_jump <= rst && jump;
    assign bad = (iv && dv) || (we && !dv) ||
        (!rst && (iv || dv || we)) ||
        (rst && ((dv != memory) || (dv && we!=store) ||
                 (jump && iv) || (check_jump && pc!=jump_target) ||
                 (!branch && !jump && !memory && !iv) ||
                 (wait_i && (!iv || pc!=last_pc)) ||
                 (wait_d && (!dv || {we,addr,wd}!=payload)) ||
                 (done_i && pc != last_pc + 8'd2)));
endmodule
