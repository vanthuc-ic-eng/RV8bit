module regfile (
    input  logic       clk_i,
    input  logic       rst_ni,
    input  logic       we_i,
    input  logic [7:0] raddr1_i,
    input  logic [7:0] raddr2_i,
    input  logic [2:0] waddr_i,
    input  logic [7:0] wdata_i,
    output logic [7:0] rdata1_o,
    output logic [7:0] rdata2_o
);

    logic [7:0] regs[0:7];

    // One reset branch per byte. One-hot read selects arrive from IF.
    for (genvar r=0; r<8; r=r+1) begin : g_word
        logic [7:0] word_q;
        logic reset_n;
        assign regs[r] = word_q;
`ifdef SCL_sky130_fd_sc_hd
        sky130_fd_sc_hd__buf_2 u_reset (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(rst_ni), .X(reset_n));
`else
        assign reset_n = rst_ni;
`endif
        logic word_we;
`ifdef SCL_sky130_fd_sc_hd
        sky130_fd_sc_hd__buf_2 u_we (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(we_i && (waddr_i == r)), .X(word_we));
`else
        assign word_we = we_i && (waddr_i == r);
`endif
        always_ff @(posedge clk_i or negedge reset_n) begin
            if (!reset_n) word_q <= 8'd0;
            else if (word_we) word_q <= wdata_i;
        end
    end

    // Two-level (AOI22, NAND4) one-hot reads keep the register-to-ALU path short.
    // Generic simulators and SAT use the Boolean form of exactly the same logic.
    for (genvar b=0; b<8; b=b+1) begin : g_bit
        wire [7:0] column;
        for (genvar j=0; j<8; j=j+1) begin : g_read
            assign column[j] = regs[j][b];
        end
`ifdef SCL_sky130_fd_sc_hd
        wire [3:0] lo, hi;
        for (genvar k=0; k<4; k=k+1) begin : g_pair
            sky130_fd_sc_hd__a22oi_2 u_read1 (
`ifdef USE_POWER_PINS
                .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
                .A1(column[2*k]), .A2(raddr1_i[2*k]), .B1(column[2*k+1]), .B2(raddr1_i[2*k+1]), .Y(lo[k]));
            sky130_fd_sc_hd__a22oi_2 u_read2 (
`ifdef USE_POWER_PINS
                .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
                .A1(column[2*k]), .A2(raddr2_i[2*k]), .B1(column[2*k+1]), .B2(raddr2_i[2*k+1]), .Y(hi[k]));
        end
        sky130_fd_sc_hd__nand4_2 u_out1 (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(lo[0]), .B(lo[1]), .C(lo[2]), .D(lo[3]), .Y(rdata1_o[b]));
        sky130_fd_sc_hd__nand4_2 u_out2 (
`ifdef USE_POWER_PINS
            .VPWR(1'b1), .VGND(1'b0), .VPB(1'b1), .VNB(1'b0),
`endif
            .A(hi[0]), .B(hi[1]), .C(hi[2]), .D(hi[3]), .Y(rdata2_o[b]));
`else
        assign rdata1_o[b] = |(column & raddr1_i);
        assign rdata2_o[b] = |(column & raddr2_i);
`endif
    end
endmodule
