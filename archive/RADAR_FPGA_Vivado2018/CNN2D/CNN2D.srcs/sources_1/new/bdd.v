/*
 * @Author: Zuo Zhang
 * @Date: 2026-03-28 15:25:08
 * @email: zhangzuo24@m.fudan.edu.cn
 * @github: https://github.com/zuoupup
 * @LastEditors: Zuo Zhang
 * @LastEditTime: 2026-03-28 21:32:30
 * @Description: This is a part of the Radar-AI Accelerator Design
 */
module bdd #(
    parameter DATA_WIDTH      = 8,
    parameter DELTA_THRESHOLD = 7,
    parameter FRAME_NUM       = 16
) (
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire [DATA_WIDTH-1:0] raw_data,
    input  wire                  din_valid,
    output reg                   trigger_pluse
);

    // ---------------- frame_ctrl outputs ----------------
    wire [17:0] frame_non_zero_acc;
    wire [11:0] frame_non_zero_counts;
    wire        frame_done;
    wire        frame_valid;

    // ---------------- frame tracking ----------------
    reg [3:0] frame_index;
    reg [4:0] frame_cnt;

    // current max centroid frame
    reg [17:0] max_acc;
    reg [11:0] max_cnt;
    reg [3:0]  max_index;

    // current min centroid frame
    reg [17:0] min_acc;
    reg [11:0] min_cnt;
    reg [3:0]  min_index;

    // ---------------------------------------------------
    // current-frame compare (for max/min update)
    // ---------------------------------------------------
    wire [29:0] cur_gt_max_lhs;
    wire [29:0] cur_gt_max_rhs;
    wire [29:0] cur_lt_min_lhs;
    wire [29:0] cur_lt_min_rhs;

    assign cur_gt_max_lhs = frame_non_zero_acc * max_cnt;
    assign cur_gt_max_rhs = max_acc            * frame_non_zero_counts;

    assign cur_lt_min_lhs = frame_non_zero_acc * min_cnt;
    assign cur_lt_min_rhs = min_acc            * frame_non_zero_counts;

    wire cur_is_larger;
    wire cur_is_smaller;

    assign cur_is_larger  = (cur_gt_max_lhs > cur_gt_max_rhs);
    assign cur_is_smaller = (cur_lt_min_lhs < cur_lt_min_rhs);

    wire cur_frame_valid_data;
    assign cur_frame_valid_data = (frame_non_zero_counts != 0);

    // ---------------------------------------------------
    // stage 1: register heavy multiply results
    // ---------------------------------------------------
    reg [29:0] diff_lhs_a_r;
    reg [29:0] diff_lhs_b_r;
    reg [41:0] diff_rhs_r;

    reg        order_ok_s1;
    reg        final_frame_s1;

    // ---------------------------------------------------
    // stage 2: register abs/sub/compare result
    // ---------------------------------------------------
    wire [30:0] diff_abs_w;
    wire        delta_over_th_w;

    reg         delta_over_th_s2;
    reg         order_ok_s2;
    reg         final_frame_s2;

    assign diff_abs_w      = (diff_lhs_a_r >= diff_lhs_b_r) ? (diff_lhs_a_r - diff_lhs_b_r) : 31'd0;
    assign delta_over_th_w = (diff_abs_w > diff_rhs_r);

    // ---------------------------------------------------
    // stage 0: maintain 16-frame min/max window
    // ---------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            frame_index <= 4'd0;
            frame_cnt   <= 5'd0;

            max_acc     <= 18'd0;
            max_cnt     <= 12'd0;
            max_index   <= 4'd0;

            min_acc     <= 18'd0;
            min_cnt     <= 12'd0;
            min_index   <= 4'd0;
        end else begin
            if (frame_valid) begin
                if (cur_frame_valid_data) begin
                    if (frame_cnt == 0) begin
                        max_acc   <= frame_non_zero_acc;
                        max_cnt   <= frame_non_zero_counts;
                        max_index <= frame_index;

                        min_acc   <= frame_non_zero_acc;
                        min_cnt   <= frame_non_zero_counts;
                        min_index <= frame_index;

                        frame_cnt <= 5'd1;
                    end else begin
                        if (cur_is_larger) begin
                            max_acc   <= frame_non_zero_acc;
                            max_cnt   <= frame_non_zero_counts;
                            max_index <= frame_index;
                        end

                        if (cur_is_smaller) begin
                            min_acc   <= frame_non_zero_acc;
                            min_cnt   <= frame_non_zero_counts;
                            min_index <= frame_index;
                        end

                        frame_cnt <= frame_cnt + 1'b1;
                    end
                end

                if (frame_cnt == FRAME_NUM - 1 && cur_frame_valid_data) begin
                    frame_cnt   <= 5'd0;
                    frame_index <= 4'd0;
                end else begin
                    frame_index <= frame_index + 1'b1;
                end
            end
        end
    end

    // ---------------------------------------------------
    // stage 1: latch multiply results for delta threshold
    // ---------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            diff_lhs_a_r  <= 30'd0;
            diff_lhs_b_r  <= 30'd0;
            diff_rhs_r    <= 42'd0;
            order_ok_s1   <= 1'b0;
            final_frame_s1<= 1'b0;
        end else begin
            final_frame_s1 <= 1'b0;

            if (frame_valid) begin
                diff_lhs_a_r   <= max_acc * min_cnt;
                diff_lhs_b_r   <= min_acc * max_cnt;
                diff_rhs_r     <= DELTA_THRESHOLD * max_cnt * min_cnt;

                order_ok_s1    <= (min_index < max_index);
                final_frame_s1 <= (frame_cnt == FRAME_NUM - 1) && cur_frame_valid_data;
            end
        end
    end

    // ---------------------------------------------------
    // stage 2: latch delta comparison result
    // ---------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            delta_over_th_s2 <= 1'b0;
            order_ok_s2      <= 1'b0;
            final_frame_s2   <= 1'b0;
        end else begin
            delta_over_th_s2 <= delta_over_th_w;
            order_ok_s2      <= order_ok_s1;
            final_frame_s2   <= final_frame_s1;
        end
    end

    // ---------------------------------------------------
    // stage 3: final trigger pulse
    // ---------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            trigger_pluse <= 1'b0;
        end else begin
            trigger_pluse <= final_frame_s2 && order_ok_s2 && delta_over_th_s2;
        end
    end

    frame_ctrl inst_frame_ctrl (
        .clk                   (clk),
        .rst_n                 (rst_n),
        .raw_data              (raw_data),
        .din_valid             (din_valid),
        .frame_non_zero_acc    (frame_non_zero_acc),
        .frame_non_zero_counts (frame_non_zero_counts),
        .frame_done            (frame_done),
        .frame_valid           (frame_valid)
    );

endmodule