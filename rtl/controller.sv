module controller (
    input  logic       clk_i,
    input  logic       rst_ni,
    input  logic       imem_fire_i,
    input  logic       dmem_fire_i,
    output logic       imem_valid_o,
    output logic       dmem_valid_o,
    input  logic [3:0] op_i,
    input  logic       zero_i,
    output logic       pc_write_o,
    output logic       mem_write_o,
    output logic       ir_write_o,
    output logic       reg_write_o,
    output logic [1:0] imm_src_o,
    output logic [1:0] alu_src_a_o,
    output logic [1:0] alu_src_b_o,
    output logic [1:0] result_src_o,
    output logic [2:0] alu_ctrl_o
);

    typedef enum logic [3:0] {
        S0_FETCH    = 4'd0,
        S1_DECODE   = 4'd1,
        S2_MEMADR   = 4'd2,
        S3_MEMREAD  = 4'd3,
        S4_MEMWB    = 4'd4,
        S5_MEMWRITE = 4'd5,
        S6_EXECUTER = 4'd6,
        S7_ALUWB    = 4'd7,
        S8_EXECUTEI = 4'd8,
        S9_JUMP     = 4'd9,
        S10_BEQ     = 4'd10
    } state_e;

    state_e     state_q, next_state_d;
    logic       pc_update, branch;
    logic [1:0] alu_op;

    // No combinational dependency from ready to valid.
    assign imem_valid_o = rst_ni && (state_q == S0_FETCH);
    assign dmem_valid_o = rst_ni && ((state_q == S3_MEMREAD) || (state_q == S5_MEMWRITE));

    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            state_q <= S0_FETCH;
        end else begin
            state_q <= next_state_d;
        end
    end

    always_comb begin
        case (state_q)
            S0_FETCH: begin
                next_state_d = S0_FETCH;
                if (imem_fire_i) next_state_d = S1_DECODE;
            end
            S1_DECODE: begin
                case (op_i)
                    4'b0000,
                    4'b0001,
                    4'b0010,
                    4'b0100,
                    4'b0101: next_state_d = S6_EXECUTER;
                    4'b0011: next_state_d = S8_EXECUTEI;
                    4'b1000,
                    4'b1001: next_state_d = S2_MEMADR;
                    4'b1010: next_state_d = S10_BEQ;
                    4'b1011: next_state_d = S9_JUMP;
                    default: next_state_d = S0_FETCH;
                endcase
            end
            S2_MEMADR: begin
                if (op_i == 4'b1000) next_state_d = S3_MEMREAD;
                else next_state_d = S5_MEMWRITE;
            end
            S3_MEMREAD: begin
                next_state_d = S3_MEMREAD;
                if (dmem_fire_i) next_state_d = S4_MEMWB;
            end
            S4_MEMWB:    next_state_d = S0_FETCH;
            S5_MEMWRITE: begin
                next_state_d = S5_MEMWRITE;
                if (dmem_fire_i) next_state_d = S0_FETCH;
            end
            S6_EXECUTER: next_state_d = S7_ALUWB;
            S7_ALUWB:    next_state_d = S0_FETCH;
            S8_EXECUTEI: next_state_d = S7_ALUWB;
            S9_JUMP:     next_state_d = S0_FETCH;
            S10_BEQ:     next_state_d = S0_FETCH;
            default:     next_state_d = S0_FETCH;
        endcase
    end

    always_comb begin
        pc_update    = 1'b0;
        branch       = 1'b0;
        ir_write_o   = 1'b0;
        reg_write_o  = 1'b0;
        mem_write_o  = 1'b0;
        alu_src_a_o  = 2'b00;
        alu_src_b_o  = 2'b00;
        alu_op       = 2'b00;
        result_src_o = 2'b00;

        case (state_q)
            S0_FETCH: begin
                ir_write_o   = imem_fire_i;
                alu_src_a_o  = 2'b00;
                alu_src_b_o  = 2'b10;
                alu_op       = 2'b00;
                result_src_o = 2'b10;
                pc_update    = imem_fire_i;
            end
            S1_DECODE: begin
                alu_src_a_o  = 2'b01;
                alu_src_b_o  = 2'b01;
                alu_op       = 2'b00;
            end
            S2_MEMADR: begin
                alu_src_a_o  = 2'b10;
                alu_src_b_o  = 2'b01;
                alu_op       = 2'b00;
            end
            S3_MEMREAD: begin
                result_src_o = 2'b00;
            end
            S4_MEMWB: begin
                result_src_o = 2'b01;
                reg_write_o  = 1'b1;
            end
            S5_MEMWRITE: begin
                result_src_o = 2'b00;
                mem_write_o  = rst_ni;
            end
            S6_EXECUTER: begin
                alu_src_a_o  = 2'b10;
                alu_src_b_o  = 2'b00;
                alu_op       = 2'b10;
            end
            S7_ALUWB: begin
                result_src_o = 2'b00;
                reg_write_o  = 1'b1;
            end
            S8_EXECUTEI: begin
                alu_src_a_o  = 2'b10;
                alu_src_b_o  = 2'b01;
                alu_op       = 2'b10;
            end
            S9_JUMP: begin
                result_src_o = 2'b11;
                pc_update    = 1'b1;
            end
            S10_BEQ: begin
                alu_src_a_o  = 2'b10;
                alu_src_b_o  = 2'b00;
                alu_op       = 2'b01;
                branch       = 1'b1;
            end
            default: begin
                pc_update    = 1'b0;
            end
        endcase
    end

    assign pc_write_o = pc_update | (branch & zero_i);

    always_comb begin
        case (alu_op)
            2'b00:   alu_ctrl_o = 3'b000;
            2'b01:   alu_ctrl_o = 3'b001;
            default: begin
                case (op_i)
                    4'b0000,
                    4'b0011: alu_ctrl_o = 3'b000;
                    4'b0001: alu_ctrl_o = 3'b001;
                    4'b0010: alu_ctrl_o = 3'b101;
                    4'b0100: alu_ctrl_o = 3'b010;
                    4'b0101: alu_ctrl_o = 3'b011;
                    default: alu_ctrl_o = 3'b000;
                endcase
            end
        endcase
    end

    always_comb begin
        case (op_i)
            4'b0011,
            4'b1000: imm_src_o = 2'b00;
            4'b1001,
            4'b1010: imm_src_o = 2'b01;
            4'b1011: imm_src_o = 2'b10;
            default: imm_src_o = 2'b00;
        endcase
    end

endmodule
