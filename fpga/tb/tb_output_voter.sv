`timescale 1ns / 1ps

module tb_output_voter;
    localparam integer CLK_PERIOD = 10;

    reg clk;
    reg rst_n;
    reg signed [7:0] nn_score;
    reg nn_score_valid;
    wire fall_alarm;
    wire fall_alarm_valid;

    string vector_file;
    integer vector_fd;
    integer scan_rc;
    integer row_count;
    integer expected_reset_n;
    integer expected_input_valid;
    integer score_value;
    integer expected_alarm;
    integer expected_alarm_valid;
    integer expected_count;
    integer expected_history;

    output_voter dut (
        .clk              (clk),
        .rst_n            (rst_n),
        .nn_score         (nn_score),
        .nn_score_valid   (nn_score_valid),
        .fall_alarm       (fall_alarm),
        .fall_alarm_valid (fall_alarm_valid)
    );

    initial clk = 1'b0;
    always #(CLK_PERIOD/2) clk = ~clk;

    initial begin
        if (!$value$plusargs("VECTOR_FILE=%s", vector_file))
            vector_file = "examples/voting/voting_vectors.txt";

        vector_fd = $fopen(vector_file, "r");
        if (vector_fd == 0) begin
            $display("TEST_FAIL cannot open voting vector file %s", vector_file);
            $fatal(1);
        end

        rst_n = 1'b0;
        nn_score = 8'sd0;
        nn_score_valid = 1'b0;
        row_count = 0;

        while (!$feof(vector_fd)) begin
            scan_rc = $fscanf(vector_fd, "%d %d %d %d %d %d %d\n",
                expected_reset_n, expected_input_valid, score_value,
                expected_alarm, expected_alarm_valid,
                expected_count, expected_history);
            if (scan_rc == 7) begin
                @(negedge clk);
                rst_n = expected_reset_n[0];
                nn_score_valid = expected_input_valid[0];
                nn_score = score_value;
                @(posedge clk);
                #1;
                row_count = row_count + 1;

                if (fall_alarm !== expected_alarm[0] ||
                    fall_alarm_valid !== expected_alarm_valid[0] ||
                    dut.valid_count !== expected_count[2:0] ||
                    dut.history !== expected_history[4:0]) begin
                    $display("TEST_FAIL row=%0d reset_n=%0d valid=%0d score=%0d",
                        row_count, expected_reset_n, expected_input_valid, score_value);
                    $display(" expected alarm/valid/count/history=%0d/%0d/%0d/%05b",
                        expected_alarm, expected_alarm_valid,
                        expected_count, expected_history[4:0]);
                    $display(" actual   alarm/valid/count/history=%0d/%0d/%0d/%05b",
                        fall_alarm, fall_alarm_valid,
                        dut.valid_count, dut.history);
                    $fatal(1);
                end
            end else if (!$feof(vector_fd)) begin
                $display("TEST_FAIL malformed vector row after row=%0d scan_rc=%0d",
                    row_count, scan_rc);
                $fatal(1);
            end
        end

        $fclose(vector_fd);
        $display("TEST_PASS output_voter vectors=%0d", row_count);
        repeat (2) @(posedge clk);
        $finish;
    end
endmodule
