`timescale 1ns / 1ps

module rotabit_tb;

    reg i_clk;
    reg i_clear;
    wire [8:0] Q;

    // Instancia del módulo RTL (usa input_freq = 40 al compilar con -DSIM)
    rotabit uut (
        .i_clk(i_clk),
        .i_clear(i_clear),
        .Q(Q)
    );

    // Reloj de 50 MHz (periodo = 20 ns)
    always #10 i_clk = ~i_clk;

    initial begin
        $dumpfile("rotabit_rtl.vcd");
        $dumpvars(0, rotabit_tb);
        $monitor("Tiempo = %0t ns | i_clear = %b | Q = %b", $time, i_clear, Q);

        // 1. Reset inicial activo en bajo (Q debe ponerse en 000000001)
        i_clk = 0;
        i_clear = 0;
        #60;

        // 2. Liberamos reset: 1800 ns = 18 pulsos (ida a la izquierda + rebote + regreso)
        i_clear = 1;
        #1800;

        // 3. Prueba de reset asíncrono a mitad de la secuencia
        i_clear = 0;
        #60;
        i_clear = 1;
        #300;

        $finish;
    end

endmodule
