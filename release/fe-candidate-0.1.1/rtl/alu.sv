module alu (
    input  logic [7:0] a_i,
    input  logic [7:0] b_i,
    input  logic [2:0] alu_ctrl_i,
    output logic [7:0] result_o,
    output logic       zero_o
);

    logic sub, less;
    logic [7:0] sum;
    assign sub = (alu_ctrl_i == 3'b001) || (alu_ctrl_i == 3'b101);
    assign sum = a_i + (b_i ^ {8{sub}}) + {7'b0, sub};
    // For opposite signs the sign of A decides. Equal-sign subtraction fits.
    assign less = (a_i[7] != b_i[7]) ? a_i[7] : sum[7];

    always_comb begin
        case (alu_ctrl_i)
            3'b000, 3'b001: result_o = sum;
            3'b010: result_o = a_i & b_i;
            3'b011: result_o = a_i | b_i;
            3'b101: result_o = {7'b0, less};
            default: result_o = 8'd0;
        endcase
    end
    assign zero_o = (result_o == 8'd0);
endmodule
