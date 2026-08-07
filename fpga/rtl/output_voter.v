`timescale 1ns / 1ps

// Sliding 3-of-5 output voter used by the deployed Light-STNet path.
//
// Only valid NN scores advance the history.  The first four valid decisions
// follow the evaluation code's init_mode="raw" contract; from the fifth valid
// decision onward, fall_alarm is the majority of the newest five decisions.
// The deployed final-layer value is a signed, zero-centered score, so a fall
// vote is generated only for a value strictly greater than zero.
module output_voter #(
    parameter integer SCORE_WIDTH = 8
) (
    input  wire                          clk,
    input  wire                          rst_n,
    input  wire signed [SCORE_WIDTH-1:0] nn_score,
    input  wire                          nn_score_valid,
    output reg                           fall_alarm,
    output reg                           fall_alarm_valid
);

reg [4:0] history;
reg [2:0] valid_count;

wire raw_fall;
wire [2:0] next_window_fall_count;

assign raw_fall = ($signed(nn_score) > 0);

// history[3:0] are the four newest decisions preceding the current score.
// Explicit widening prevents one-bit Verilog expression truncation.
assign next_window_fall_count =
    {2'b00, history[3]} +
    {2'b00, history[2]} +
    {2'b00, history[1]} +
    {2'b00, history[0]} +
    {2'b00, raw_fall};

always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        history          <= 5'b00000;
        valid_count      <= 3'd0;
        fall_alarm       <= 1'b0;
        fall_alarm_valid <= 1'b0;
    end else begin
        fall_alarm_valid <= 1'b0;

        if (nn_score_valid) begin
            history <= {history[3:0], raw_fall};
            if (valid_count < 3'd5)
                valid_count <= valid_count + 1'b1;

            if (valid_count < 3'd4)
                fall_alarm <= raw_fall;
            else
                fall_alarm <= (next_window_fall_count >= 3'd3);

            fall_alarm_valid <= 1'b1;
        end
    end
end

endmodule
