`timescale 1ns / 1ps

// Vivado-GUI-ready latency-aligned full-path testbench.
//
// The CDD receives one continuous 16-frame window.  After CDD activation, the
// same 16 frames are sent to Light-STNet.  A new NN frame is presented as soon
// as the accelerator has completed the preceding frame and re-entered LAYER0;
// no arbitrary inter-frame delay is inserted.  The manuscript full-path
// latency is measured from completion of the first CDD frame to the final
// voting-stage fall_alarm_valid output.  The raw signed NN score remains
// visible hierarchically for numeric checking but is not a top-level result.
//
// No command-line plusargs are required.  When this testbench is launched from
// ZC702_RADAR.xpr, XSim runs in ZC702_RADAR.sim/sim_1/behav/xsim; therefore the
// relative paths below resolve to the project's data/ and DUT/ directories.
module tb_fullpath_latency_aligned;
    localparam integer CLK_PERIOD    = 10;
    localparam integer FRAME_PIXELS  = 62 * 50;
    localparam integer FRAME_COUNT   = 16;
    localparam integer TOTAL_SAMPLES = FRAME_PIXELS * FRAME_COUNT;
    localparam integer TIMEOUT_CYCLES= 500000;

    localparam [8:0] IDLE   = 9'b000000001;
    localparam [8:0] LAYER0 = 9'b000000010;
    localparam [8:0] LAYER1 = 9'b000000100;
    localparam [8:0] LAYER2 = 9'b000001000;
    localparam [8:0] LAYER3 = 9'b000010000;
    localparam [8:0] LAYER4 = 9'b000100000;
    localparam [8:0] LAYER5 = 9'b001000000;
    localparam [8:0] LAYER6 = 9'b010000000;
    localparam [8:0] LAYER7 = 9'b100000000;

    reg         clk;
    reg         rst_n;
    reg  [7:0]  din;
    reg         din_valid;
    wire        fall_alarm;
    wire        fall_alarm_valid;
    wire signed [7:0] nn_score       = dut.nn_score;
    wire              nn_score_valid = dut.nn_score_valid;

    // Short aliases intentionally exposed at testbench scope for Add to Wave.
    wire        cdd_trigger  = dut.u_bdd.trigger_pluse;
    wire        nn_active    = dut.cnn_start;
    wire [8:0]  cnn_state    = dut.u_CNN2D.top_state;
    wire        conv_mode_1d = dut.u_CNN2D.conv_mode;
    wire        fc_valid     = dut.u_CNN2D.FC_valid;
    wire [7:0]  ram_we       = dut.u_CNN2D.ram_we;

    // These windows make the three reported latency intervals directly
    // measurable with Vivado waveform cursors.
    reg         cdd_latency_window;
    reg         nn_latency_window;
    reg         full_latency_window;
    reg         golden_match;
    reg         test_pass;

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
    integer cdd_trigger_count;
    integer raw_output_count;
    integer decision_count;
    integer last_raw_output;
    integer last_alarm;
    reg [8:0] previous_state;
    reg [8:0] state_seen;
    reg       saw_conv2d;
    reg       saw_conv1d;
    reg       saw_pingpong_write;
    reg       saw_fc_valid;
    reg       first_frame_seen;
    reg       first_cdd_trigger_seen;
    time      latency_start_time;
    time      first_cdd_trigger_time;
    time      cnn_input_start_time;
    time      raw_output_time;
    time      decision_time;

    CNN_top dut (
        .clk        (clk),
        .rst_n      (rst_n),
        .din        (din),
        .din_valid  (din_valid),
        .fall_alarm       (fall_alarm),
        .fall_alarm_valid (fall_alarm_valid)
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

    task automatic end_stream;
        begin
            @(negedge clk);
            din       = 8'd0;
            din_valid = 1'b0;
        end
    endtask

    task automatic send_cdd_window;
        integer k;
        begin
            for (k = 0; k < TOTAL_SAMPLES; k = k + 1)
                send_sample(sample_mem[k]);
            end_stream();
        end
    endtask

    task automatic send_nn_frame(input integer index);
        integer k;
        begin
            for (k = 0; k < FRAME_PIXELS; k = k + 1)
                send_sample(sample_mem[index * FRAME_PIXELS + k]);
            end_stream();
        end
    endtask

    // Wait for the just-fed frame to leave LAYER0, traverse the 2-D stack, and
    // return to LAYER0.  The next frame starts immediately on the next negedge.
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
            if (guard >= TIMEOUT_CYCLES) begin
                $display("TEST_FAIL timeout waiting for next-frame readiness");
                $fatal(1);
            end
        end
    endtask

    // The first completed frame is the time origin used by the manuscript's
    // 16-frame-window latency convention: fifteen subsequent frame intervals
    // remain before the CDD decision.
    always @(posedge dut.u_bdd.frame_done) begin
        if (rst_n && !first_frame_seen) begin
            first_frame_seen   = 1'b1;
            latency_start_time = $time;
            cdd_latency_window = 1'b1;
            full_latency_window= 1'b1;
            $display("LATENCY_START first_CDD_frame_complete time=%0t", $time);
            $fdisplay(event_fd, "%0t,LATENCY_START,%09b,0,%0b,0,0,0,0", $time,
                dut.u_CNN2D.top_state, dut.cnn_start);
        end
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            previous_state <= IDLE;
        end else begin
            case (dut.u_CNN2D.top_state)
                IDLE:   state_seen[0] <= 1'b1;
                LAYER0: state_seen[1] <= 1'b1;
                LAYER1: state_seen[2] <= 1'b1;
                LAYER2: state_seen[3] <= 1'b1;
                LAYER3: state_seen[4] <= 1'b1;
                LAYER4: state_seen[5] <= 1'b1;
                LAYER5: state_seen[6] <= 1'b1;
                LAYER6: state_seen[7] <= 1'b1;
                LAYER7: state_seen[8] <= 1'b1;
                default: state_seen <= state_seen;
            endcase

            if (dut.u_CNN2D.top_state != previous_state) begin
                $fdisplay(event_fd, "%0t,STATE,%09b,%0b,%0b,%0b,%0d,%0b,%0b", $time,
                    dut.u_CNN2D.top_state, dut.u_bdd.trigger_pluse,
                    dut.cnn_start, nn_score_valid, $signed(nn_score),
                    fall_alarm_valid, fall_alarm);
                previous_state <= dut.u_CNN2D.top_state;
            end

            if (dut.cnn_start && dut.u_CNN2D.conv_mode == 1'b0)
                saw_conv2d <= 1'b1;
            if (dut.cnn_start && dut.u_CNN2D.conv_mode == 1'b1)
                saw_conv1d <= 1'b1;
            if (|dut.u_CNN2D.ram_we)
                saw_pingpong_write <= 1'b1;
            if (dut.u_CNN2D.FC_valid)
                saw_fc_valid <= 1'b1;

            if (dut.u_bdd.trigger_pluse) begin
                cdd_trigger_count = cdd_trigger_count + 1;
                if (!first_cdd_trigger_seen) begin
                    first_cdd_trigger_seen = 1'b1;
                    first_cdd_trigger_time = $time;
                    cdd_latency_window     = 1'b0;
                    $display("CDD_TRIGGER time=%0t", $time);
                    $fdisplay(event_fd, "%0t,CDD_TRIGGER,%09b,1,%0b,0,0,0,0", $time,
                        dut.u_CNN2D.top_state, dut.cnn_start);
                end
            end
        end
    end

    always @(posedge nn_score_valid) begin
        if (rst_n) begin
            raw_output_count = raw_output_count + 1;
            last_raw_output  = $signed(nn_score);
            raw_output_time  = $time;
            golden_match     = (nn_score == 8'hFA);
            $display("CNN_OUTPUT time=%0t signed_score=%0d score_hex=%02h",
                $time, $signed(nn_score), nn_score);
            $display("CNN_FINAL_DIAGNOSTIC acc=%0d bias=%0d shift=%0d fc_input=%h",
                $signed(dut.u_CNN2D.scale_din[19:0]),
                $signed(dut.u_CNN2D.u_scale_relu_layer.bias_reg[0]),
                dut.u_CNN2D.u_scale_relu_layer.scale_reg[0],
                dut.u_CNN2D.fc_din);
            $fdisplay(event_fd, "%0t,CNN_OUTPUT,%09b,%0b,%0b,1,%0d,0,%0b", $time,
                dut.u_CNN2D.top_state, dut.u_bdd.trigger_pluse,
                dut.cnn_start, $signed(nn_score), fall_alarm);
        end
    end

    always @(posedge fall_alarm_valid) begin
        if (rst_n) begin
            decision_count = decision_count + 1;
            last_alarm     = fall_alarm;
            decision_time  = $time;
            nn_latency_window   = 1'b0;
            full_latency_window = 1'b0;
            $display("VOTE_OUTPUT time=%0t fall_alarm=%0b history=%05b count=%0d",
                $time, fall_alarm, dut.u_output_voter.history,
                dut.u_output_voter.valid_count);
            $fdisplay(event_fd, "%0t,VOTE_OUTPUT,%09b,%0b,%0b,0,%0d,1,%0b", $time,
                dut.u_CNN2D.top_state, dut.u_bdd.trigger_pluse,
                dut.cnn_start, $signed(nn_score), fall_alarm);
        end
    end

    initial begin
        if (!$value$plusargs("INPUT_FILE=%s", input_file))
            input_file = "examples/sample_input/full_path_16x62x50_u8.txt";
        if (!$value$plusargs("EVENT_FILE=%s", event_file))
            event_file = "reports/rebuild/fullpath_events.csv";

        input_fd = $fopen(input_file, "r");
        if (input_fd == 0) begin
            $display("TEST_FAIL cannot open input file %s", input_file);
            $fatal(1);
        end
        for (sample_idx = 0; sample_idx < TOTAL_SAMPLES; sample_idx = sample_idx + 1) begin
            scan_rc = $fscanf(input_fd, "%d", sample_value);
            if (scan_rc != 1) begin
                $display("TEST_FAIL input ended at sample %0d", sample_idx);
                $fatal(1);
            end
            sample_mem[sample_idx] = sample_value[7:0];
        end
        $fclose(input_fd);

        event_fd = $fopen(event_file, "w");
        if (event_fd == 0) begin
            $display("TEST_FAIL cannot open event file %s", event_file);
            $fatal(1);
        end
        $fdisplay(event_fd, "time_ps,event,top_state,trigger,cnn_start,nn_score_valid,nn_score,fall_alarm_valid,fall_alarm");

        rst_n                 = 1'b0;
        din                   = 8'd0;
        din_valid             = 1'b0;
        cdd_trigger_count     = 0;
        raw_output_count      = 0;
        decision_count        = 0;
        last_raw_output       = 0;
        last_alarm            = -1;
        previous_state        = IDLE;
        state_seen            = 9'd0;
        saw_conv2d            = 1'b0;
        saw_conv1d            = 1'b0;
        saw_pingpong_write    = 1'b0;
        saw_fc_valid          = 1'b0;
        first_frame_seen      = 1'b0;
        first_cdd_trigger_seen= 1'b0;
        cdd_latency_window    = 1'b0;
        nn_latency_window     = 1'b0;
        full_latency_window   = 1'b0;
        golden_match          = 1'b0;
        test_pass             = 1'b0;
        latency_start_time    = 0;
        first_cdd_trigger_time= 0;
        cnn_input_start_time  = 0;
        raw_output_time       = 0;
        decision_time         = 0;

        repeat (10) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;
        // Do not feed samples until the PLL has locked and the generated-clock
        // reset synchronizer has completed.  A fixed delay is not portable
        // across the Vivado IP model and the lightweight regression model.
        wait (dut.rst_n_sys === 1'b1);
        repeat (2) @(posedge clk);

        $display("CDD_WINDOW_INPUT_START time=%0t", $time);
        $fdisplay(event_fd, "%0t,CDD_WINDOW_INPUT_START,%09b,0,0,0,0,0,0", $time,
            dut.u_CNN2D.top_state);
        send_cdd_window();

        cycle_count = 0;
        while (!first_cdd_trigger_seen && cycle_count < TIMEOUT_CYCLES) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;
        end
        if (!first_cdd_trigger_seen || !first_frame_seen) begin
            $display("TEST_FAIL CDD latency markers not observed");
            $fatal(1);
        end

        while (dut.u_CNN2D.top_state != LAYER0)
            @(posedge clk);

        cnn_input_start_time = $time;
        nn_latency_window    = 1'b1;
        $display("NN_INPUT_START time=%0t", $time);
        $fdisplay(event_fd, "%0t,NN_INPUT_START,%09b,0,%0b,0,0,0,0", $time,
            dut.u_CNN2D.top_state, dut.cnn_start);

        for (frame_idx = 0; frame_idx < FRAME_COUNT; frame_idx = frame_idx + 1) begin
            send_nn_frame(frame_idx);
            if (frame_idx != FRAME_COUNT - 1)
                wait_nn_frame_ready();
        end

        cycle_count = 0;
        while (decision_count == 0 && cycle_count < TIMEOUT_CYCLES) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;
        end
        if (decision_count == 0) begin
            $display("TEST_FAIL timeout waiting for voted output state_seen=%09b", state_seen);
            $fatal(1);
        end
        if (raw_output_count != 1 || last_raw_output != -6) begin
            $display("TEST_FAIL raw score mismatch count=%0d expected=-6 actual=%0d",
                raw_output_count, last_raw_output);
            $fatal(1);
        end
        if (decision_count != 1 || last_alarm != 0) begin
            $display("TEST_FAIL voted result mismatch count=%0d expected_alarm=0 actual=%0d",
                decision_count, last_alarm);
            $fatal(1);
        end
        if (cdd_trigger_count != 1) begin
            $display("TEST_FAIL expected exactly one CDD trigger, observed=%0d", cdd_trigger_count);
            $fatal(1);
        end
        if ((state_seen & 9'b111111110) != 9'b111111110) begin
            $display("TEST_FAIL not all CNN layers visited state_seen=%09b", state_seen);
            $fatal(1);
        end
        if (!saw_conv2d || !saw_conv1d || !saw_pingpong_write || !saw_fc_valid) begin
            $display("TEST_FAIL detail flags conv2d=%0b conv1d=%0b pingpong=%0b fc=%0b",
                saw_conv2d, saw_conv1d, saw_pingpong_write, saw_fc_valid);
            $fatal(1);
        end

        $display("LATENCY_RESULT cdd_ps=%0t nn_raw_ps=%0t vote_update_ps=%0t full_ps=%0t",
            first_cdd_trigger_time - latency_start_time,
            raw_output_time - cnn_input_start_time,
            decision_time - raw_output_time,
            decision_time - latency_start_time);
        test_pass = 1'b1;
        $display("TEST_PASS voting_fullpath triggers=%0d raw_score=%0d raw_hex=%02h alarm=%0d state_seen=%09b",
            cdd_trigger_count, last_raw_output, last_raw_output[7:0],
            last_alarm, state_seen);
        $fdisplay(event_fd, "%0t,TEST_PASS,%09b,0,%0b,0,%0d,0,%0b", $time,
            dut.u_CNN2D.top_state, dut.cnn_start, last_raw_output, last_alarm);
        repeat (20) @(posedge clk);
        $fclose(event_fd);
        $finish;
    end
endmodule
