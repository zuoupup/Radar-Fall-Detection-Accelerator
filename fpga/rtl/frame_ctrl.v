/*
 * @Author: Zuo Zhang
 * @Date: 2026-03-28 15:49:01
 * @email: zhangzuo24@m.fudan.edu.cn
 * @github: https://github.com/zuoupup
 * @LastEditors: Zuo Zhang
 * @LastEditTime: 2026-03-28 21:41:29
 * @Description: This is a part of the Radar-AI Accelerator Design
 */
 module frame_ctrl
#(
    parameter DATA_WIDTH         = 8,
    parameter FRAME_VALID_COUNTS = 100,
    parameter ROW_NUMS           = 62
)(
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire [DATA_WIDTH-1:0] raw_data,
    input  wire                  din_valid,

    output reg  [17:0]           frame_non_zero_acc,
    output reg  [11:0]           frame_non_zero_counts,
    output reg                   frame_done,
    output wire                  frame_valid
);

   // pixel_ctrl outputs
   wire [5:0] row_non_zero_cnt_final;
   wire       row_done;

   // internal accumulators
   reg [5:0]  row_index;
   reg [17:0] frame_non_zero_acc_acc;
   reg [11:0] frame_non_zero_counts_acc;

   wire [11:0] frame_non_zero_counts_next;
   wire [17:0] frame_non_zero_acc_next;

   assign frame_non_zero_counts_next = frame_non_zero_counts_acc + row_non_zero_cnt_final;
   assign frame_non_zero_acc_next    = frame_non_zero_acc_acc + row_index * row_non_zero_cnt_final;

   always @(posedge clk or negedge rst_n) begin
      if (!rst_n) begin
         row_index                <= 6'd0;
         frame_non_zero_acc_acc   <= 18'd0;
         frame_non_zero_counts_acc<= 12'd0;

         frame_non_zero_acc       <= 18'd0;
         frame_non_zero_counts    <= 12'd0;
         frame_done               <= 1'b0;
      end else begin
         frame_done <= 1'b0;

         if (row_done) begin
            if (row_index == ROW_NUMS - 1) begin
               // The last row of this frame：
               // 1) Reg this frame as result to next module
               frame_non_zero_counts <= frame_non_zero_counts_next;
               frame_non_zero_acc    <= frame_non_zero_acc_next;
               frame_done            <= 1'b1;

               // 2) Frame to zero
               frame_non_zero_counts_acc <= 12'd0;
               frame_non_zero_acc_acc    <= 18'd0;
               row_index                 <= 6'd0;
            end else begin
               // In-frame, add
               frame_non_zero_counts_acc <= frame_non_zero_counts_next;
               frame_non_zero_acc_acc    <= frame_non_zero_acc_next;
               row_index                 <= row_index + 1'b1;
            end
         end
      end
   end

   assign frame_valid = frame_done && (frame_non_zero_counts >= FRAME_VALID_COUNTS);

   pixel_ctrl inst_pixel_ctrl(
      .clk                   (clk),
      .rst_n                 (rst_n),
      .raw_data              (raw_data),
      .din_valid             (din_valid),
      .row_non_zero_cnt_final(row_non_zero_cnt_final),
      .row_done              (row_done)
   );

endmodule
