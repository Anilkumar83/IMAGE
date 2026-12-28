// ==============================================================================
// Testbench: tb_sobel_gradients.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Verification for Sobel Gx and Gy Gradient Convolvers
//
// Tests:
//   - Uniform flat field (all 128 -> Gx = 0, Gy = 0)
//   - Horizontal step edge (Gx = high positive / negative, Gy = 0)
//   - Vertical step edge (Gx = 0, Gy = high positive / negative)
//   - Maximum possible gradient magnitudes (+1020, -1020)
// ==============================================================================

`timescale 1ns / 1ps

module tb_sobel_gradients;

    parameter PIXEL_WIDTH = 8;
    parameter GRAD_WIDTH  = 11;

    reg  [PIXEL_WIDTH-1:0] p00, p01, p02;
    reg  [PIXEL_WIDTH-1:0] p10, p11, p12;
    reg  [PIXEL_WIDTH-1:0] p20, p21, p22;

    wire signed [GRAD_WIDTH-1:0] gx;
    wire signed [GRAD_WIDTH-1:0] gy;

    integer pass_count = 0;
    integer fail_count = 0;

    sobel_gx #(
        .PIXEL_WIDTH(PIXEL_WIDTH),
        .GRAD_WIDTH(GRAD_WIDTH)
    ) dut_gx (
        .p00(p00), .p01(p01), .p02(p02),
        .p10(p10), .p11(p11), .p12(p12),
        .p20(p20), .p21(p21), .p22(p22),
        .gx(gx)
    );

    sobel_gy #(
        .PIXEL_WIDTH(PIXEL_WIDTH),
        .GRAD_WIDTH(GRAD_WIDTH)
    ) dut_gy (
        .p00(p00), .p01(p01), .p02(p02),
        .p10(p10), .p11(p11), .p12(p12),
        .p20(p20), .p21(p21), .p22(p22),
        .gy(gy)
    );

    task check_gradients(
        input signed [GRAD_WIDTH-1:0] expected_gx,
        input signed [GRAD_WIDTH-1:0] expected_gy,
        input [128*8:1] test_name
    );
        begin
            #5;
            if (gx === expected_gx && gy === expected_gy) begin
                $display("[PASS] %0s: Gx=%0d (exp %0d), Gy=%0d (exp %0d)", test_name, gx, expected_gx, gy, expected_gy);
                pass_count = pass_count + 1;
            end else begin
                $display("[FAIL] %0s: Gx=%0d (exp %0d), Gy=%0d (exp %0d)", test_name, gx, expected_gx, gy, expected_gy);
                fail_count = fail_count + 1;
            end
        end
    endtask

    initial begin
        $display("==================================================================");
        $display("   TESTBENCH: Sobel Gradient (Gx, Gy) RTL Verification");
        $display("==================================================================");

        // Case 1: Uniform flat background (all pixels = 128)
        p00=128; p01=128; p02=128;
        p10=128; p11=128; p12=128;
        p20=128; p21=128; p22=128;
        check_gradients(11'sd0, 11'sd0, "Flat Uniform Field (128)");

        // Case 2: Pure horizontal step edge (left=0, right=200)
        // Gx = (200 - 0) + 2*(200 - 0) + (200 - 0) = 4 * 200 = +800
        // Gy = 0
        p00=0; p01=100; p02=200;
        p10=0; p11=100; p12=200;
        p20=0; p21=100; p22=200;
        check_gradients(11'sd800, 11'sd0, "Horizontal Step Edge (+800)");

        // Case 3: Reversed horizontal step edge (left=200, right=0)
        // Gx = -800, Gy = 0
        p00=200; p01=100; p02=0;
        p10=200; p11=100; p12=0;
        p20=200; p21=100; p22=0;
        check_gradients(-11'sd800, 11'sd0, "Reversed Horizontal Step Edge (-800)");

        // Case 4: Pure vertical step edge (top=0, bottom=200)
        // Gx = 0
        // Gy = (200 - 0) + 2*(200 - 0) + (200 - 0) = +800
        p00=0;   p01=0;   p02=0;
        p10=100; p11=100; p12=100;
        p20=200; p21=200; p22=200;
        check_gradients(11'sd0, 11'sd800, "Vertical Step Edge (+800)");

        // Case 5: Maximum positive horizontal gradient (+1020)
        // left column = 0, right column = 255 -> Gx = 4 * 255 = +1020
        p00=0; p01=0; p02=255;
        p10=0; p11=0; p12=255;
        p20=0; p21=0; p22=255;
        check_gradients(11'sd1020, 11'sd0, "Maximum Positive Gx (+1020)");

        // Case 6: Maximum negative horizontal gradient (-1020)
        p00=255; p01=0; p02=0;
        p10=255; p11=0; p12=0;
        p20=255; p21=0; p22=0;
        check_gradients(-11'sd1020, 11'sd0, "Maximum Negative Gx (-1020)");

        // Case 7: Maximum positive vertical gradient (+1020)
        p00=0;   p01=0;   p02=0;
        p10=0;   p11=0;   p12=0;
        p20=255; p21=255; p22=255;
        check_gradients(11'sd0, 11'sd1020, "Maximum Positive Gy (+1020)");

        // Case 8: Maximum negative vertical gradient (-1020)
        p00=255; p01=255; p02=255;
        p10=0;   p11=0;   p12=0;
        p20=0;   p21=0;   p22=0;
        check_gradients(11'sd0, -11'sd1020, "Maximum Negative Gy (-1020)");

        $display("------------------------------------------------------------------");
        $display("   RESULTS: Passed=%0d, Failed=%0d", pass_count, fail_count);
        if (fail_count == 0) begin
            $display("   STATUS: ALL SOBEL GRADIENT TESTS PASSED SUCCESSFULLY! [OK]");
        end else begin
            $display("   STATUS: SOME GRADIENT TESTS FAILED! [ERROR]");
        end
        $display("==================================================================\n");
        $finish;
    end

endmodule

