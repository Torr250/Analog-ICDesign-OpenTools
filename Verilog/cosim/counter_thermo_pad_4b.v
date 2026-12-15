// Same logic as counter_thermo_4b, plus 4 unused scalar outputs declared FIRST (pad0..pad3)
// so that output-bit index 3 is a constant pad (see "Lost first event" in cosim_guide.md).
module counter_thermo_pad_4b(
  input clk, rst, en,
  output pad0, pad1, pad2, pad3,
  output [3:0] count,
  output [14:0] thermo);
  assign {pad0, pad1, pad2, pad3} = 4'b0;
  counter_4b u_cnt(.clk(clk), .rst(rst), .en(en), .count(count));
  thermo_4b  u_thm(.bin(count), .thermo(thermo));
endmodule
