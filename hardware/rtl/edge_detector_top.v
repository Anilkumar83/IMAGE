// ==============================================================================
// Module: edge_detector_top.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Top-Level Synthesizable Edge Detection Architecture
//
// Features:
//   - Parameterized word widths (Pixel: 8-bit, Gradient: 11-bit signed, Mag: 12-bit)
//   - Parameterized carry truncation parameter M (default M = 2)
//   - Runtime selection between 4 negation architectures (method_sel):
//       2'b00: Exact Two's Complement (-x = ~x + 1)
//       2'b01: One's Complement (-x ≈ ~x)
//       2'b10: Truncated-Carry Negation (TCN, parameter M)
//       2'b11: Corrected Truncated-Carry Negation (CTCN, parameter M)
//   - Configurable normalization mode (norm_mode: 0 = clipping, 1 = scale/shift)
//   - Registered pipelined output for high-frequency FPGA & ASIC timing closure
// ==============================================================================

`timescale 1ns / 1ps

module edge_detector_top #(
    parameter PIXEL_WIDTH = 8,
    parameter GRAD_WIDTH  = 11,
    parameter MAG_WIDTH   = 12,
    parameter OUT_WIDTH   = 8,
    parameter M           = 2
)(
    input  wire                   clk,
    input  wire                   rst_n,
    input  wire                   valid_in,

    // 3x3 pixel window inputs
    input  wire [PIXEL_WIDTH-1:0] p00, p01, p02,
    input  wire [PIXEL_WIDTH-1:0] p10, p11, p12,
    input  wire [PIXEL_WIDTH-1:0] p20, p21, p22,

    // Configuration controls
    input  wire [1:0]             method_sel,
    input  wire                   norm_mode,

    // Outputs
    output reg                    valid_out,
    output wire signed [GRAD_WIDTH-1:0] gx_out,
    output wire signed [GRAD_WIDTH-1:0] gy_out,
    output wire [MAG_WIDTH-1:0]   mag_raw_out,
    output reg  [OUT_WIDTH-1:0]   edge_pixel_out
);

    // -------------------------------------------------------------------------
    // 1. Sobel Gradient Convolutions
    // -------------------------------------------------------------------------
    wire signed [GRAD_WIDTH-1:0] gx;
    wire signed [GRAD_WIDTH-1:0] gy;

    sobel_gx #(
        .PIXEL_WIDTH(PIXEL_WIDTH),
        .GRAD_WIDTH(GRAD_WIDTH)
    ) u_sobel_gx (
        .p00(p00), .p01(p01), .p02(p02),
        .p10(p10), .p11(p11), .p12(p12),
        .p20(p20), .p21(p21), .p22(p22),
        .gx(gx)
    );

    sobel_gy #(
        .PIXEL_WIDTH(PIXEL_WIDTH),
        .GRAD_WIDTH(GRAD_WIDTH)
    ) u_sobel_gy (
        .p00(p00), .p01(p01), .p02(p02),
        .p10(p10), .p11(p11), .p12(p12),
        .p20(p20), .p21(p21), .p22(p22),
        .gy(gy)
    );

    assign gx_out = gx;
    assign gy_out = gy;

    // -------------------------------------------------------------------------
    // 2. Absolute Value Generation via Selected Negation Architecture
    // -------------------------------------------------------------------------
    wire [GRAD_WIDTH-1:0] abs_gx;
    wire [GRAD_WIDTH-1:0] abs_gy;

    abs_val #(
        .WIDTH(GRAD_WIDTH),
        .M(M)
    ) u_abs_gx (
        .in_grad(gx),
        .method_sel(method_sel),
        .out_abs(abs_gx)
    );

    abs_val #(
        .WIDTH(GRAD_WIDTH),
        .M(M)
    ) u_abs_gy (
        .in_grad(gy),
        .method_sel(method_sel),
        .out_abs(abs_gy)
    );

    // -------------------------------------------------------------------------
    // 3. Edge Magnitude Computation: M = |Gx| + |Gy|
    // -------------------------------------------------------------------------
    wire [MAG_WIDTH-1:0] mag_raw;

    edge_magnitude #(
        .IN_WIDTH(GRAD_WIDTH),
        .MAG_WIDTH(MAG_WIDTH)
    ) u_edge_mag (
        .abs_gx(abs_gx),
        .abs_gy(abs_gy),
        .magnitude(mag_raw)
    );

    assign mag_raw_out = mag_raw;

    // -------------------------------------------------------------------------
    // 4. Output Normalization / Formatting to 8-bit
    // -------------------------------------------------------------------------
    wire [OUT_WIDTH-1:0] pixel_norm;

    norm_output #(
        .IN_WIDTH(MAG_WIDTH),
        .OUT_WIDTH(OUT_WIDTH)
    ) u_norm (
        .mag_in(mag_raw),
        .norm_mode(norm_mode),
        .pixel_out(pixel_norm)
    );

    // -------------------------------------------------------------------------
    // 5. Output Register Stage (Clean timing closure)
    // -------------------------------------------------------------------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_out      <= 1'b0;
            edge_pixel_out <= {OUT_WIDTH{1'b0}};
        end
        else begin
            valid_out      <= valid_in;
            edge_pixel_out <= pixel_norm;
        end
    end

endmodule

