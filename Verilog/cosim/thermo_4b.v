module thermo_4b(
  input [3:0] bin,
  output [14:0] thermo);
  wire [14:0] t;
  genvar i;
  generate for (i=0;i<15;i=i+1) begin : g
    assign t[i] = (bin > i);
  end endgenerate
  assign thermo = t;
endmodule
