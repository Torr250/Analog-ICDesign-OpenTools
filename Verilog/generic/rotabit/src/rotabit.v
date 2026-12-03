// Rotabit

module rotabit (i_clk, i_clear, Q);

`ifdef SIM
    parameter input_freq = 40;       // Frecuencia reducida para simulación rápida (-DSIM)
`else
    parameter input_freq = 50000000; // Frecuencia real de 50 MHz para síntesis/tapeout
`endif

parameter N_reg = 9; 
parameter output_freq = 4; // Frecuencia de desplazamiento de 4 Hz (flanco cada 125 ms)

input i_clk;
input i_clear;
output reg [N_reg-1:0] Q = 1; // Q[8]=0 desplaza a la izquierda; Q[8]=1 desplaza a la derecha

reg [24:0] divider = 0;

// MODIFICACIÓN 1: Inicializar clk_div en 0.
// Evita que la señal arranque en estado indefinido ('X') al inicio de la simulación RTL.
reg clk_div = 0;

// Divisor de frecuencia con reset síncrono (indispensable para GLS):
// En compuertas físicas se ignora el "= 0" inicial; sin i_clear aquí, divider
// arrancaría en 'X', 'X + 1' seguiría siendo 'X' y clk_div jamás oscilaría.
always @(posedge i_clk) begin
    if (i_clear == 1'b0) begin
        divider <= 0;
        clk_div <= 1'b0;
    end else if (divider == (input_freq/output_freq)/2 - 1) begin
        divider <= 0;
        clk_div <= 1'b1; // Flanco de subida cada 125 ms
    end else begin
        divider <= divider + 1;
        clk_div <= 1'b0;
    end
end

// MODIFICACIÓN 2: Agregar "or negedge i_clear" (Reset asíncrono).
// Por qué: Mientras i_clear == 0, el bloque de arriba mantiene clk_div congelado en 0.
// Si este bloque dependiera solo de "posedge clk_div", nunca detectaría el reset
// y en GLS los flip-flops de Q se quedarían atrapados en 'xxxxxxxxx' para siempre.
always @(posedge clk_div or negedge i_clear) begin
    if (i_clear == 1'b0)
        // MODIFICACIÓN 3: Reiniciar en 9'b0_0000_0001 en lugar de {N_reg{1'b1}} (111111111).
        // Por qué: Si todos los bits valen 1, al rotarlos siguen dando 111111111 (sin movimiento
        // visible) y nunca se cumplen las condiciones de rebote en los extremos.
        Q <= {{(N_reg-1){1'b0}}, 1'b1};
    else begin
        if (Q[N_reg-1] == 1'b0) begin
            // Extremo izquierdo alcanzado -> invierte dirección hacia la derecha
            if (Q[N_reg-2:0] == 8'b1000_0000)
                Q[N_reg-1] <= 1'b1;
            else // Desplazamiento a la izquierda
                Q[N_reg-2:0] <= {Q[N_reg-3:0], Q[N_reg-2]};
        end else begin
            // Extremo derecho alcanzado -> invierte dirección hacia la izquierda
            if (Q[N_reg-2:0] == 8'b0000_0001)
                Q[N_reg-1] <= 1'b0;
            else // Desplazamiento a la derecha
                Q[N_reg-2:0] <= {Q[0], Q[N_reg-2:1]};
        end
    end
end

endmodule
