module walk_s13(input clk, rst, en, output q12, q11, q10, q9, q8, q7, q6, q5, q4, q3, q2, q1, q0);
  reg [12:0] sr;
  assign {q12,q11,q10,q9,q8,q7,q6,q5,q4,q3,q2,q1,q0} = sr;
  always @(posedge clk)
    if (rst) sr <= 13'd0;
    else if (en) sr <= (sr == 13'd0) ? 13'd1 : (sr << 1);
endmodule
