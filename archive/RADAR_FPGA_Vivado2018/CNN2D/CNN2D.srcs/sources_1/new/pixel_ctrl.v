/*
 * @Author: Zuo Zhang
 * @Date: 2026-03-28 15:22:54
 * @email: zhangzuo24@m.fudan.edu.cn
 * @github: https://github.com/zuoupup
 * @LastEditors: Zuo Zhang
 * @LastEditTime: 2026-03-28 21:39:57
 * @Description: This is a part of the Radar-AI Accelerator Design
 */
module pixel_ctrl
	#(
	parameter DATA_WIDTH = 'd8,
	parameter AMP_THRESHOLD = 'd85,
	parameter COL_NUMS = 'd50
	)
	(
	input clk,    // Clock
	input rst_n,  // Asynchronous reset active low
	input [DATA_WIDTH-1:0] raw_data,
	input din_valid,
	output reg [5:0] row_non_zero_cnt_final,
	output reg row_done
);

	wire pixel_valid;
	wire [5:0] row_non_zero_cnt_next;

	reg [5:0] row_non_zero_cnt;
	reg [5:0] curr_col;

	assign pixel_valid = din_valid && (raw_data >= AMP_THRESHOLD) ;
	assign row_non_zero_cnt_next = row_non_zero_cnt + (pixel_valid ? 1'b1 : 1'b0);

	
	always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            curr_col              <= 6'd0;
            row_done              <= 1'b0;

            row_non_zero_cnt      <= 6'd0;
            row_non_zero_cnt_final<= 6'd0;
        end else begin
            row_done <= 1'b0;

            if (din_valid) begin
                if (curr_col == COL_NUMS - 1) begin
                    row_non_zero_cnt_final <= row_non_zero_cnt_next;
                    row_non_zero_cnt       <= 6'd0;
					
                    curr_col               <= 6'd0;
                    row_done               <= 1'b1;
                end else begin
                    row_non_zero_cnt <= row_non_zero_cnt_next;
                    curr_col         <= curr_col + 6'd1;
                end
            end
        end
    end


endmodule 