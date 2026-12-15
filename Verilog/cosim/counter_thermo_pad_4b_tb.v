module counter_thermo_pad_4b_tb;

reg rst,clk,en;
wire [3:0] count;
wire [14:0] thermo;

counter_thermo_pad_4b UUT(.pad0(),.pad1(),.pad2(),.pad3(),.thermo(thermo),.count(count),.clk(clk),.rst(rst),.en(en));

always begin
    #10
    clk = ~clk;
    $display("Counter:%d,%b, Thermo:%b, Reset:%b @ time %f",count,count,thermo,rst,$time);
end

initial begin
$dumpfile("counter_thermo_pad_4b_tb.vcd");
$dumpvars(0,counter_thermo_pad_4b_tb);

// we have to start somewhere
clk = 0;
rst = 1;
en = 1;

#15
rst = 0;

#350

$finish;
end

endmodule
