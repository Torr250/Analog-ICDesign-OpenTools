module counter_4b(
    input clk, rst, en,
    output reg [3:0] count
);

reg [3:0] ctr;

always@(posedge clk) begin
    if (rst)
        ctr <= 4'd0;
    else if (en)
        ctr <= ctr + 4'b1;
end

always@(*)
    count = ctr;

endmodule
