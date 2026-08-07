`timescale 1ns / 1ps

module tb_cnn_only_latency;
    localparam integer CLK_PERIOD    = 10;
    localparam integer FRAME_PIXELS  = 62 * 50;
    localparam integer FRAME_COUNT   = 16;
    localparam integer TOTAL_SAMPLES = FRAME_PIXELS * FRAME_COUNT;
    localparam integer TIMEOUT_CYCLES= 500000;
    localparam [8:0] LAYER0 = 9'b000000010;

    reg        clk;
    reg        rst_n;
    reg        cnn_start;
    reg [7:0]  din;
    reg        din_valid;
    wire [7:0] nn_score;
    wire       nn_score_valid;

    reg [7:0] sample_mem [0:TOTAL_SAMPLES-1];
    string input_file;
    string event_file;
    integer input_fd;
    integer event_fd;
    integer scan_rc;
    integer sample_value;
    integer sample_idx;
    integer frame_idx;
    integer cycle_count;
    integer output_count;
    integer last_score;
    time input_start_time;
    time output_time;

    cnn_only_top dut (
        .clk            (clk),
        .rst_n          (rst_n),
        .cnn_start      (cnn_start),
        .din            (din),
        .din_valid      (din_valid),
        .nn_score       (nn_score),
        .nn_score_valid (nn_score_valid)
    );

    initial clk = 1'b0;
    always #(CLK_PERIOD/2) clk = ~clk;

    task automatic send_sample(input [7:0] value);
        begin
            @(negedge clk);
            din       = value;
            din_valid = 1'b1;
        end
    endtask

    task automatic send_nn_frame(input integer index);
        integer k;
        begin
            for (k = 0; k < FRAME_PIXELS; k = k + 1)
                send_sample(sample_mem[index * FRAME_PIXELS + k]);
            @(negedge clk);
            din = 8'd0;
            din_valid = 1'b0;
        end
    endtask

    task automatic wait_nn_frame_ready;
        integer guard;
        begin
            guard = 0;
            while (dut.u_CNN2D.top_state == LAYER0 && guard < TIMEOUT_CYCLES) begin
                @(posedge clk);
                guard = guard + 1;
            end
            while (dut.u_CNN2D.top_state != LAYER0 && guard < TIMEOUT_CYCLES) begin
                @(posedge clk);
                guard = guard + 1;
            end
            if (guard >= TIMEOUT_CYCLES)
                $fatal(1, "TEST_FAIL waiting for next-frame readiness");
        end
    endtask

    always @(posedge nn_score_valid) begin
        if (rst_n) begin
            output_count = output_count + 1;
            last_score = $signed(nn_score);
            output_time = $time;
            $fdisplay(event_fd, "%0t,CNN_OUTPUT,%0d", $time, $signed(nn_score));
        end
    end

    initial begin
        if (!$value$plusargs("INPUT_FILE=%s", input_file))
            input_file = "examples/sample_input/full_path_16x62x50_u8.txt";
        if (!$value$plusargs("EVENT_FILE=%s", event_file))
            event_file = "reports/rebuild/cnn_only_events.csv";

        input_fd = $fopen(input_file, "r");
        if (input_fd == 0) $fatal(1, "TEST_FAIL cannot open %s", input_file);
        for (sample_idx = 0; sample_idx < TOTAL_SAMPLES; sample_idx = sample_idx + 1) begin
            scan_rc = $fscanf(input_fd, "%d", sample_value);
            if (scan_rc != 1) $fatal(1, "TEST_FAIL input ended at %0d", sample_idx);
            sample_mem[sample_idx] = sample_value[7:0];
        end
        $fclose(input_fd);

        event_fd = $fopen(event_file, "w");
        if (event_fd == 0) $fatal(1, "TEST_FAIL cannot open %s", event_file);
        $fdisplay(event_fd, "time_ps,event,score");

        rst_n = 1'b0;
        cnn_start = 1'b0;
        din = 8'd0;
        din_valid = 1'b0;
        output_count = 0;
        last_score = 0;
        input_start_time = 0;
        output_time = 0;

        repeat (10) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;
        wait (dut.rst_n_sys === 1'b1);
        repeat (2) @(posedge clk);

        @(negedge clk);
        cnn_start = 1'b1;
        wait (dut.u_CNN2D.top_state == LAYER0);
        input_start_time = $time;
        $fdisplay(event_fd, "%0t,NN_INPUT_START,0", $time);

        for (frame_idx = 0; frame_idx < FRAME_COUNT; frame_idx = frame_idx + 1) begin
            send_nn_frame(frame_idx);
            if (frame_idx != FRAME_COUNT - 1)
                wait_nn_frame_ready();
        end

        cycle_count = 0;
        while (output_count == 0 && cycle_count < TIMEOUT_CYCLES) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;
        end
        if (output_count != 1 || last_score != -6)
            $fatal(1, "TEST_FAIL outputs=%0d score=%0d", output_count, last_score);

        cnn_start = 1'b0;
        $display("LATENCY_RESULT cnn_raw_ps=%0t", output_time - input_start_time);
        $display("TEST_PASS cnn_only outputs=%0d signed_score=%0d", output_count, last_score);
        $fdisplay(event_fd, "%0t,TEST_PASS,%0d", $time, last_score);
        repeat (20) @(posedge clk);
        $fclose(event_fd);
        $finish;
    end
endmodule
