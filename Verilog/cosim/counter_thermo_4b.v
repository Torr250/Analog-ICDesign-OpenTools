// Todo el bloque digital en UN solo modulo (un solo .so / un solo d_cosim)
module counter_thermo_4b(
input clk, rst, en,
output [3:0] count,
output [14:0]thermo);
  counter_4b u_cnt(.clk(clk), .rst(rst), .en(en), .count(count));
  thermo_4b  u_thm(.bin(count), .thermo(thermo));
endmodule
