module alu_tb;
    logic [7:0] a,b,y,exp;
    logic [2:0] op;
    logic z;
    alu u(.a_i(a), .b_i(b), .alu_ctrl_i(op), .result_o(y), .zero_o(z));
    initial begin
        for (int k=0;k<8;k++)
            for (int i=0;i<256;i++)
                for (int j=0;j<256;j++) begin
                    a=i[7:0]; b=j[7:0]; op=k[2:0];
                    case (k)
                      0: exp=a+b;
                      1: exp=a-b;
                      2: exp=a&b;
                      3: exp=a|b;
                      5: exp={7'b0, (i^128)<(j^128)};
                      default: exp=0;
                    endcase
                    #1;
                    if (y!==exp || z!==(exp==0)) $fatal(1,"op=%d a=%d b=%d",k,i,j);
                end
        $display("PASS ALU 524288 vectors including default codes");
        $finish;
    end
endmodule
