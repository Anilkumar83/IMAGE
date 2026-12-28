// ==============================================================================
// Module: sobel_gy.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Sobel Vertical Gradient (Gy) Convolver
//
// Kernel Definition:
//        [-1 -2 -1]
//   Gy = [ 0  0  0]
//        [ 1  2  1]
//
// Dynamic Range Analysis:
//   Input pixel: 8-bit unsigned [0, 255]
//   Max Positive: (255 + 2*255 + 255) - 0 = +1020
//   Max Negative: 0 - (255 + 2*255 + 255) = -1020
//   Requires 11-bit signed output [-1024, +1023]
// ==============================================================================

`timescale 1ns / 1ps

module sobel_gy #(
    parameter PIXEL_WIDTH = 8,
    parameter GRAD_WIDTH  = 11
)(
    // 3x3 pixel window inputs (P_row_col)
    input  wire [PIXEL_WIDTH-1:0] p00, p01, p02,
    input  wire [PIXEL_WIDTH-1:0] p10, p11, p12,
    input  wire [PIXEL_WIDTH-1:0] p20, p21, p22,

    output wire signed [GRAD_WIDTH-1:0] gy
);

    // Intermediate 11-bit signed terms
    // Positive terms: P20 + 2*P21 + P22
    // Negative terms: P00 + 2*P01 + P02
    wire signed [GRAD_WIDTH-1:0] pos_term;
    wire signed [GRAD_WIDTH-1:0] neg_term;

    assign pos_term = $signed({3'b000, p20}) +
                      $signed({2'b00, p21, 1'b0}) +  // 2 * p21
                      $signed({3'b000, p22});

    assign neg_term = $signed({3'b000, p00}) +
                      $signed({2'b00, p01, 1'b0}) +  // 2 * p01
                      $signed({3'b000, p02});

    assign gy = pos_term - neg_term;

endmodule

