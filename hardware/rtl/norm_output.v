// ==============================================================================
// Module: norm_output.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Output Normalization and Formatting Unit (12-bit -> 8-bit)
//
// Modes (norm_mode):
//   1'b0 (Saturation / Clipping): Values > 255 saturate at 255.
//   1'b1 (Linear Scaling / Shift): Right-shift by 3 (divide by 8, scaling 2040 -> 255).
// ==============================================================================

`timescale 1ns / 1ps

module norm_output #(
    parameter IN_WIDTH  = 12,
    parameter OUT_WIDTH = 8
)(
    input  wire [IN_WIDTH-1:0]  mag_in,
    input  wire                 norm_mode,
    output reg  [OUT_WIDTH-1:0] pixel_out
);

    wire [OUT_WIDTH-1:0] clipped_val;
    wire [OUT_WIDTH-1:0] scaled_val;

    // Saturation clipping
    assign clipped_val = (mag_in > 12'd255) ? 8'd255 : mag_in[7:0];

    // Linear scaling (divide by 8 via bit extraction [10:3])
    assign scaled_val  = (mag_in[11] == 1'b1) ? 8'd255 : mag_in[10:3];

    always @(*) begin
        if (norm_mode == 1'b0)
            pixel_out = clipped_val;
        else
            pixel_out = scaled_val;
    end

endmodule

