module counter_4b_tb;

reg rst,clk,en;
wire [3:0] count;

counter_4b UUT(.count(count),.clk(clk),.rst(rst),.en(en));

always begin
    #10
    clk = ~clk;
    $display("Counter value:%d, %b, @ time %f",count,count,$time);
end

initial begin
$dumpfile("counter_4b_tb.vcd");
$dumpvars(0,counter_4b_tb);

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
