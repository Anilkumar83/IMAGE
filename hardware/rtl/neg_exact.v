// ==============================================================================
// Module: neg_exact.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Exact Two's-Complement Negation Reference Architecture
//
// Formula: -x = ~x + 1
// Precision: Parameterized WIDTH (default 11 bits, signed range [-1024, +1023])
// Arithmetic: Ripple/Adder based two's-complement sign inversion.
//             Serves as the golden reference for verifying approximate designs.
// ==============================================================================

`timescale 1ns / 1ps

module neg_exact #(
    parameter WIDTH = 11
)(
    input  wire signed [WIDTH-1:0] in_val,
    output wire signed [WIDTH-1:0] out_val
);

    // Standard two's-complement arithmetic negation
    assign out_val = -in_val;

endmodule

