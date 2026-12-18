module mux4 #(
    parameter int WIDTH = 8
) (
    input  logic [WIDTH-1:0] d0_i,
    input  logic [WIDTH-1:0] d1_i,
    input  logic [WIDTH-1:0] d2_i,
    input  logic [WIDTH-1:0] d3_i,
    input  logic [1:0]       sel_i,
    output logic [WIDTH-1:0] y_o
);

    assign y_o = (sel_i == 2'b00) ? d0_i :
                 (sel_i == 2'b01) ? d1_i :
                 (sel_i == 2'b10) ? d2_i :
                 (sel_i == 2'b11) ? d3_i : '0;
endmodule 

