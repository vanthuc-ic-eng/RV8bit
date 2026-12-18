`timescale 1ns/1ps
// Functional-cell replay. External returns are held between reads.
// Stimulus vectors record valid transfers from the ISA-checked RTL run.
module gate_replay;
    reg clk=0, rst=1, ir=0, dr=0;
    reg [15:0] ins=0;
    reg [7:0] data=0;
    wire iv,dv,we;
    wire [7:0] pc,addr,wd;
    integer fd,rc,n=0;
    reg exp_iv, exp_dv, exp_we;
    reg [7:0] exp_pc, exp_addr, exp_wd;
    riscv_mini dut(.clk_i(clk),.rst_ni(rst),.imem_valid_o(iv),.imem_ready_i(ir),
        .imem_addr_o(pc),.imem_rdata_i(ins),.dmem_valid_o(dv),.dmem_ready_i(dr),
        .dmem_addr_o(addr),.dmem_we_o(we),.dmem_wdata_o(wd),.dmem_rdata_i(data));
    string vectors, waveform;
    initial begin
        if (!$value$plusargs("vectors=%s",vectors)) $fatal(1,"missing +vectors");
        if (!$value$plusargs("vcd=%s",waveform)) $fatal(1,"missing +vcd");
        fd=$fopen(vectors,"r");
        if (!fd) $fatal(1,"no vectors");
        #1 rst=0; #4 clk=1; #5 clk=0; rst=1;
        $dumpfile(waveform);
        $dumpvars(2,gate_replay.dut);
        while (!$feof(fd)) begin
            rc=$fscanf(fd,"%d %d %d %d %d %d %d %d %d %d\n",
                       ir,dr,ins,data,exp_iv,exp_pc,exp_dv,exp_addr,exp_we,exp_wd);
            if (rc!=10) $fatal(1,"invalid vector");
            #4;
            if ({iv,dv,we} !== {exp_iv,exp_dv,exp_we} ||
                (iv && pc!==exp_pc) || (dv && addr!==exp_addr) ||
                (we && wd!==exp_wd)) $fatal(1,"bus mismatch, cycle %0d",n);
            #1 clk=1; #5 clk=0; n=n+1;
        end
        $display("PASS replay cycles=%0d",n);
        $finish;
    end
endmodule
