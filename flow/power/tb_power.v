// Gate-level activity bench for the as-built decimator netlist (issue #73).
// Replays a modulator bitstream, records every dout_valid strobe with its edge
// number, and dumps a VCD of the DUT nets over `capture` clocks starting
// `warmup` clocks after reset. DUT edge 0 is the first rising edge with rst low.
// rst and din change on the falling edge, so din is never near the clock edge.
// The VCD starts and ends on a falling edge: its span is capture * 244.140 ns.
//
// Plusargs: +bits=<file> +warmup=<clocks> +capture=<clocks> +words=<out> +vcd=<out>
// [+sdf=<file>]
`timescale 1ns/1ps
module tb_power;
    reg clk = 1'b0;
    reg rst = 1'b1;
    reg din = 1'b0;
    wire [15:0] dout;
    wire dout_valid;
    reg bits [0:(1<<16)-1];
    reg [4095:0] bits_path, words_path, vcd_path, sdf_path;
    integer warmup, capture, n, edge_i, fd;

    decimator u_dut (.clk(clk), .rst(rst), .din(din), .dout(dout), .dout_valid(dout_valid));

    always #122.070 clk = ~clk;

    initial begin
        if (!$value$plusargs("bits=%s", bits_path) || !$value$plusargs("warmup=%d", warmup) ||
            !$value$plusargs("capture=%d", capture) || !$value$plusargs("words=%s", words_path) ||
            !$value$plusargs("vcd=%s", vcd_path)) begin
            $display("ERROR: missing plusarg");
            $fatal;
        end
        if ($value$plusargs("sdf=%s", sdf_path)) $sdf_annotate(sdf_path, u_dut);
        n = warmup + capture;
        $readmemh(bits_path, bits, 0, n - 1);
        fd = $fopen(words_path, "w");
        repeat (8) @(negedge clk);
        for (edge_i = 0; edge_i < n; edge_i = edge_i + 1) begin
            rst = 1'b0;
            din = bits[edge_i];
            if (edge_i == warmup) begin
                $dumpfile(vcd_path);
                $dumpvars(2, u_dut);
            end
            @(negedge clk);
            // outputs registered at DUT edge edge_i have settled by now
            if (dout_valid !== 1'b0) $fdisplay(fd, "%0d %b %h", edge_i, dout_valid, dout);
        end
        $dumpflush;
        $fclose(fd);
        $finish;
    end
endmodule
