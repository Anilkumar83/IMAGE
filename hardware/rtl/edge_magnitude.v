// ==============================================================================
// Module: edge_magnitude.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Edge Magnitude Calculator: M = |Gx| + |Gy|
//
// Dynamic Range:
//   |Gx|: [0, 1020] (11 bits unsigned)
//   |Gy|: [0, 1020] (11 bits unsigned)
//   Sum:  [0, 2040] (requires 12-bit unsigned output)
// ==============================================================================

`timescale 1ns / 1ps

module edge_magnitude #(
    parameter IN_WIDTH  = 11,
    parameter MAG_WIDTH = 12
)(
    input  wire [IN_WIDTH-1:0]  abs_gx,
    input  wire [IN_WIDTH-1:0]  abs_gy,
    output wire [MAG_WIDTH-1:0] magnitude
);

    // Unsigned addition with full 12-bit precision to prevent overflow
    assign magnitude = {1'b0, abs_gx} + {1'b0, abs_gy};

endmodule

