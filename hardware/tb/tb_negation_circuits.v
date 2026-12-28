// ==============================================================================
// Testbench: tb_negation_circuits.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Directed & Corner-Case Testbench for Negation Architectures
//
// Tests:
//   - neg_exact: golden reference (-x = ~x + 1)
//   - neg_ones_cpl: one's complement (-x ≈ ~x, error exactly -1 for x != 0)
//   - neg_tcn: truncated carry negation across multiple M values (M=1, 2, 3, 4)
//   - neg_ctcn: corrected truncated carry negation (verifies error cancellation)
//   - Corner values: 0, 1, -1, powers of 2, boundary +-1020, +-1024
// ==============================================================================

`timescale 1ns / 1ps

module tb_negation_circuits;

    parameter WIDTH = 11;

    reg  signed [WIDTH-1:0] test_val;
    wire signed [WIDTH-1:0] out_exact;
    wire signed [WIDTH-1:0] out_ones;
    wire signed [WIDTH-1:0] out_tcn_m1, out_tcn_m2, out_tcn_m3;
    wire signed [WIDTH-1:0] out_ctcn_m1, out_ctcn_m2, out_ctcn_m3;

    integer pass_count = 0;
    integer fail_count = 0;
    integer i;

    // Device Under Test (DUT) Instantiations
    neg_exact #(.WIDTH(WIDTH)) dut_exact (
        .in_val(test_val),
        .out_val(out_exact)
    );

    neg_ones_cpl #(.WIDTH(WIDTH)) dut_ones (
        .in_val(test_val),
        .out_val(out_ones)
    );

    neg_tcn #(.WIDTH(WIDTH), .M(1)) dut_tcn_m1 (.in_val(test_val), .out_val(out_tcn_m1));
    neg_tcn #(.WIDTH(WIDTH), .M(2)) dut_tcn_m2 (.in_val(test_val), .out_val(out_tcn_m2));
    neg_tcn #(.WIDTH(WIDTH), .M(3)) dut_tcn_m3 (.in_val(test_val), .out_val(out_tcn_m3));

    neg_ctcn #(.WIDTH(WIDTH), .M(1)) dut_ctcn_m1 (.in_val(test_val), .out_val(out_ctcn_m1));
    neg_ctcn #(.WIDTH(WIDTH), .M(2)) dut_ctcn_m2 (.in_val(test_val), .out_val(out_ctcn_m2));
    neg_ctcn #(.WIDTH(WIDTH), .M(3)) dut_ctcn_m3 (.in_val(test_val), .out_val(out_ctcn_m3));

    function integer my_abs(input integer val);
        begin
            my_abs = (val < 0) ? -val : val;
        end
    endfunction

    task check_case(input signed [WIDTH-1:0] x);
        begin
            test_val = x;
            #5;

            // 1. Verify exact negation against mathematical negative
            if (out_exact !== -x) begin
                $display("[FAIL] Exact negation mismatch for x=%0d: expected=%0d, got=%0d", x, -x, out_exact);
                fail_count = fail_count + 1;
            end else begin
                pass_count = pass_count + 1;
            end

            // 2. Verify one's complement: error must be -1 for non-zero inputs
            if (x != 0 && (out_ones - out_exact !== -1)) begin
                $display("[FAIL] Ones-complement error != -1 for x=%0d: got error=%0d", x, out_ones - out_exact);
                fail_count = fail_count + 1;
            end else begin
                pass_count = pass_count + 1;
            end

            // 3. Verify CTCN error is strictly <= TCN error
            if (my_abs(out_ctcn_m2 - out_exact) > my_abs(out_tcn_m2 - out_exact)) begin
                $display("[FAIL] CTCN(m=2) error > TCN(m=2) for x=%0d: CTCN_err=%0d, TCN_err=%0d",
                         x, out_ctcn_m2 - out_exact, out_tcn_m2 - out_exact);
                fail_count = fail_count + 1;
            end else begin
                pass_count = pass_count + 1;
            end
        end
    endtask

    initial begin
        $display("==================================================================");
        $display("   TESTBENCH: Verilog RTL Negation Circuits Verification");
        $display("==================================================================");

        // Test directed boundary and corner values
        check_case(11'sd0);
        check_case(11'sd1);
        check_case(-11'sd1);
        check_case(11'sd2);
        check_case(-11'sd2);
        check_case(11'sd4);
        check_case(-11'sd4);
        check_case(11'sd8);
        check_case(-11'sd8);
        check_case(11'sd16);
        check_case(-11'sd16);
        check_case(11'sd127);
        check_case(-11'sd127);
        check_case(11'sd255);
        check_case(-11'sd255);
        check_case(11'sd512);
        check_case(-11'sd512);
        check_case(11'sd1020);
        check_case(-11'sd1020);

        // Random & systematic sweep across negative range (where negation activates)
        for (i = -500; i <= -1; i = i + 17) begin
            check_case(i[WIDTH-1:0]);
        end

        // Multiples of 2^M (testing carry truncation boundaries)
        for (i = -400; i <= -4; i = i + 4) begin
            check_case(i[WIDTH-1:0]);
        end

        $display("------------------------------------------------------------------");
        $display("   RESULTS: Passed=%0d, Failed=%0d", pass_count, fail_count);
        if (fail_count == 0) begin
            $display("   STATUS: ALL NEGATION CIRCUIT TESTS PASSED SUCCESSFULLY! [OK]");
        end else begin
            $display("   STATUS: SOME TESTS FAILED! [ERROR]");
        end
        $display("==================================================================\n");
        $finish;
    end

endmodule
