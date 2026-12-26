// Capture bench for rtl/decimator.v: replays a stored bitstream into the
// unmodified DUT at simulator speed and records every dout_valid strobe with
// its edge number, so a 2^17-word capture takes about a minute of simulator
// time instead of hours of per-clock cocotb traffic. run_tests.py writes the
// bitstream and names the output files; test_capture.py starts the replay,
// waits for done and grades the recorded words.
//
// Edge numbering follows DR-0003 D5: DUT edge 0 is the first rising edge with
// the DUT out of reset; din then holds bits[0]. The strobe of word j is seen
// after DUT edge 128*j + 53 and is recorded with that edge number. The bench
// owns the DUT reset: `start` loads bits[0] into the input register while the
// DUT is still in reset, and the next edge is DUT edge 0.
//
// Plusargs: +bits=<hex file> +count=<clocks> +words_out=<hex file>
// +edges_out=<hex file>. The bench clock is 244.140 ns (row 2.1 rounded to the
// 1 ps precision of the RTL). The bitstream memory is read only inside the
// clocked process: a variable-index memory read in a continuous assignment
// makes Icarus multiplex the whole array on every evaluation.
`timescale 1ns/1ps
module decimator_capture #(
    parameter MAX_BITS  = 1 << 25,
    parameter MAX_WORDS = 1 << 18
) (
    input  wire rst,
    input  wire start,
    output reg  done
);
    reg         clk = 1'b0;
    reg         bits  [0:MAX_BITS-1];
    reg  [15:0] words [0:MAX_WORDS-1];
    reg  [31:0] edges [0:MAX_WORDS-1];
    reg  [31:0] n_bits;
    reg  [31:0] cycles;      // index of the next DUT edge
    reg  [31:0] count;
    reg  [4095:0] path, words_path, edges_path;
    reg         running;
    reg         din_r;
    wire        rst_dut = rst | ~running;
    wire [15:0] dout;
    wire        dout_valid;

    always #122.070 clk = ~clk;

    decimator u_dut (.clk(clk), .rst(rst_dut), .din(din_r), .dout(dout), .dout_valid(dout_valid));

    always @(posedge clk) begin
        if (rst) begin
            running <= 1'b0;
            done <= 1'b0;
            cycles <= 32'd0;
            count <= 32'd0;
            din_r <= 1'b0;
        end else if (start && !running && !done) begin
            running <= 1'b1;          // from this edge on the DUT is out of reset; the next edge is DUT edge 0
            cycles <= 32'd0;
            count <= 32'd0;
            din_r <= bits[0];
        end else if (running) begin
            // Outputs registered at DUT edge `cycles - 1` are visible before this edge.
            if (cycles != 0 && dout_valid) begin
                words[count] = dout;
                edges[count] = cycles - 32'd1;
                count <= count + 32'd1;
            end
            if (cycles == n_bits) begin
                running <= 1'b0;
                done <= 1'b1;
                din_r <= 1'b0;
                $writememh(words_path, words);   // written here, not in a final block: the test reads them
                $writememh(edges_path, edges);
            end else begin
                din_r <= (cycles + 1 < n_bits) ? bits[cycles + 1] : 1'b0;
                cycles <= cycles + 32'd1;
            end
        end
    end

    initial begin
        if (!$value$plusargs("bits=%s", path)) begin
            $display("ERROR: +bits=<hex file> is required");
            $finish;
        end
        if (!$value$plusargs("count=%d", n_bits)) begin
            $display("ERROR: +count=<clocks> is required");
            $finish;
        end
        if (n_bits > MAX_BITS) begin
            $display("ERROR: %0d clocks exceed MAX_BITS %0d", n_bits, MAX_BITS);
            $finish;
        end
        if (!$value$plusargs("words_out=%s", words_path) || !$value$plusargs("edges_out=%s", edges_path)) begin
            $display("ERROR: +words_out= and +edges_out=<hex file> are required");
            $finish;
        end
        $readmemh(path, bits, 0, n_bits - 1);
    end
endmodule
