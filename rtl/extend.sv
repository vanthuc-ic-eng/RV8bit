module extend (
    input  logic [11:0] instr_i,
    input  logic [1:0]  imm_src_i,
    output logic [7:0]  imm_ext_o
);
 
    logic unused_ok;
    assign unused_ok = &{1'b0, instr_i[8:6]};

    always_comb begin
        case (imm_src_i)
            2'b00:   imm_ext_o = {{2{instr_i[5]}},  instr_i[5:0]};                 // I-type: ADDI, LB
            2'b01:   imm_ext_o = {{2{instr_i[11]}}, instr_i[11:9], instr_i[2:0]};  // S/B-type: SB, BEQ
            2'b10:   imm_ext_o = instr_i[7:0];                                     // J-type: J
            default: imm_ext_o = 8'd0;
        endcase
    end

endmodule

