// Example slave: sample address, return data + ready one cycle later.
// Writes commit at the completing edge only. Excluded from core synthesis.
module registered_mem_tb;
    logic clk=0, rst_n=0;
    logic iv,ir,dv,dr,we;
    logic [7:0] ia,da,wd,rd;
    logic [15:0] insn;
    logic [7:0] ram[0:255];
    integer stores=0;
    always #5 clk=~clk;
    riscv_mini dut(
        .clk_i(clk),.rst_ni(rst_n),.imem_valid_o(iv),.imem_ready_i(ir),
        .imem_rdata_i(insn),.imem_addr_o(ia),.dmem_valid_o(dv),.dmem_ready_i(dr),
        .dmem_we_o(we),.dmem_addr_o(da),.dmem_wdata_o(wd),.dmem_rdata_i(rd));
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ir<=0; dr<=0; insn<=0; rd<=0;
        end else begin
            ir<=iv && !ir;
            dr<=dv && !dr;
            if (iv && !ir) case (ia)
                0: insn<=16'h3215; // ADDI r1, r0, 21
                2: insn<=16'h900b; // SB   r1, 3(r0)
                4: insn<=16'h8403; // LB   r2, 3(r0)
                6: insn<=16'h0650; // ADD  r3, r1, r2
                8: insn<=16'h901c; // SB   r3, 4(r0)
                default: insn<=16'hb00a; // J 10
            endcase
            if (dv && !dr && !we) rd<=ram[da];
        end
    end
    always @(posedge clk) if(rst_n && dv && dr && we) begin
        ram[da] <= wd;
        stores <= stores+1;
    end
    initial begin
        repeat (3) @(negedge clk);
        rst_n=1;
        repeat (80) @(negedge clk);
        if (stores!=2 || ram[3]!==8'd21 || ram[4]!==8'd42)
            $fatal(1,"store count=%0d bytes=%d %d",stores,ram[3],ram[4]);
        $display("PASS registered slave: exactly two stores, RAM[3]=21 RAM[4]=42");
        $finish;
    end
endmodule
