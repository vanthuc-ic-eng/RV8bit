module regfile (
    input  logic       clk_i,
    input  logic       rst_ni,
    input  logic       we_i,
    input  logic [2:0] raddr1_i,
    input  logic [2:0] raddr2_i,
    input  logic [2:0] waddr_i,
    input  logic [7:0] wdata_i,
    output logic [7:0] rdata1_o,
    output logic [7:0] rdata2_o
);

    logic [7:0] regs[0:7];

    // Write operation
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            for (int i = 0; i < 8; i++) begin
                regs[i] <= '0;
            end
        end else if (we_i) begin
            regs[waddr_i] <= wdata_i;
        end
    end

    // Read operations
    assign rdata1_o = regs[raddr1_i];
    assign rdata2_o = regs[raddr2_i];

endmodule 

