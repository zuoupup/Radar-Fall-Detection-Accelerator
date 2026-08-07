`timescale 1ns / 1ps
module CNN_top#(
    parameter DIN_WIDTH     = 8,
    parameter DOUT_WIDTH    = 8
)
(
    input wire clk,
    input wire rst_n,

    input wire [DIN_WIDTH-1:0] din,
    input wire din_valid,

    output wire [DOUT_WIDTH-1:0] dout,
    output wire dout_valid
);

wire trigger_pluse;
reg cnn_start;
bdd u_bdd(
    .clk           (clk           ),
    .rst_n         (rst_n         ),
    .raw_data      (din           ),
    .din_valid     (din_valid     ),
    .trigger_pluse (trigger_pluse )
);

always @(posedge clk or negedge rst_n) begin
    if(~rst_n)begin
        cnn_start <= 1'b0;
    end
    else if(trigger_pluse) begin
        cnn_start <= 1'b1;
    end
    else if (dout_valid) begin
        cnn_start <= 1'b0;
    end
end

CNN2D u_CNN2D(
    .clk        (clk        ),
    .rst_n      (rst_n      ),
    .cnn_start  (cnn_start  ),
    .din        (din        ),
    .din_valid  (din_valid  ),
    .dout       (dout       ),
    .dout_valid (dout_valid )
);



endmodule
