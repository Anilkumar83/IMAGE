// ==============================================================================
// Module: neg_ones_cpl.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: One's-Complement Approximate Negation Architecture
//
// Formula: -x ≈ ~x
// Characteristics:
//   - Drops the "+1" carry addition entirely.
//   - Zero adder logic required (pure bitwise inverters, 0 carry propagation delay).
//   - Bounded arithmetic error: exactly -1 LSB for non-zero inputs.
// ==============================================================================

`timescale 1ns / 1ps

module neg_ones_cpl #(
    parameter WIDTH = 11
)(
    input  wire signed [WIDTH-1:0] in_val,
    output wire signed [WIDTH-1:0] out_val
);

    // Bitwise NOT operation with zero carry propagation
    assign out_val = ~in_val;

endmodule

