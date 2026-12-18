module alu (
    input  logic [7:0] a_i,
    input  logic [7:0] b_i,
    input  logic [2:0] alu_ctrl_i,
    output logic [7:0] result_o,
    output logic       zero_o
);

    always_comb begin
        case (alu_ctrl_i)
            3'b000:  result_o = a_i + b_i;                                  
            3'b001:  result_o = a_i - b_i;                              
            3'b010:  result_o = a_i & b_i;                       
            3'b011:  result_o = a_i | b_i;                
            3'b101:  result_o = ($signed(a_i) < $signed(b_i)) ? 8'd1 : 8'd0; 
            default: result_o = 8'd0;
        endcase
    end

    assign zero_o = (result_o == 8'd0);

endmodule 

