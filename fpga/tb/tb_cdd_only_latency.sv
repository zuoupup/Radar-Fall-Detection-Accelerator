`timescale 1ns / 1ps

module tb_cdd_only_latency;
    localparam integer CLK_PERIOD    = 10;
    localparam integer FRAME_PIXELS  = 62 * 50;
    localparam integer FRAME_COUNT   = 16;
    localparam integer TOTAL_SAMPLES = FRAME_PIXELS * FRAME_COUNT;
    localparam integer TIMEOUT_CYCLES= 100000;

    reg        clk;
    reg        rst_n;
    reg [7:0]  din;
    reg        din_valid;
    wire       trigger_pulse;

    reg [7:0] sample_mem [0:TOTAL_SAMPLES-1];
    string input_file;
    string event_file;
    integer input_fd;
    integer event_fd;
    integer scan_rc;
    integer sample_value;
    integer sample_idx;
    integer cycle_count;
    integer trigger_count;
    reg first_frame_seen;
    time first_frame_time;
    time trigger_time;

    cdd_only_top dut (
        .clk           (clk),
        .rst_n         (rst_n),
        .din           (din),
        .din_valid     (din_valid),
        .trigger_pulse (trigger_pulse)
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

    always @(posedge dut.u_bdd.frame_done) begin
        if (rst_n && !first_frame_seen) begin
            first_frame_seen = 1'b1;
            first_frame_time = $time;
            $fdisplay(event_fd, "%0t,LATENCY_START", $time);
        end
    end

    always @(posedge trigger_pulse) begin
        if (rst_n) begin
            trigger_count = trigger_count + 1;
            trigger_time = $time;
            $fdisplay(event_fd, "%0t,CDD_TRIGGER", $time);
        end
    end

    initial begin
        if (!$value$plusargs("INPUT_FILE=%s", input_file))
            input_file = "examples/sample_input/full_path_16x62x50_u8.txt";
        if (!$value$plusargs("EVENT_FILE=%s", event_file))
            event_file = "reports/rebuild/cdd_only_events.csv";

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
        $fdisplay(event_fd, "time_ps,event");

        rst_n = 1'b0;
        din = 8'd0;
        din_valid = 1'b0;
        trigger_count = 0;
        first_frame_seen = 1'b0;
        first_frame_time = 0;
        trigger_time = 0;

        repeat (10) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;
        wait (dut.rst_n_sys === 1'b1);
        repeat (2) @(posedge clk);

        $fdisplay(event_fd, "%0t,INPUT_START", $time);
        for (sample_idx = 0; sample_idx < TOTAL_SAMPLES; sample_idx = sample_idx + 1)
            send_sample(sample_mem[sample_idx]);
        @(negedge clk);
        din = 8'd0;
        din_valid = 1'b0;

        cycle_count = 0;
        while (trigger_count == 0 && cycle_count < TIMEOUT_CYCLES) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;
        end
        if (!first_frame_seen || trigger_count != 1)
            $fatal(1, "TEST_FAIL frame_seen=%0b triggers=%0d", first_frame_seen, trigger_count);

        $display("LATENCY_RESULT cdd_ps=%0t", trigger_time - first_frame_time);
        $display("TEST_PASS cdd_only trigger_count=%0d", trigger_count);
        $fdisplay(event_fd, "%0t,TEST_PASS", $time);
        repeat (20) @(posedge clk);
        $fclose(event_fd);
        $finish;
    end
endmodule
