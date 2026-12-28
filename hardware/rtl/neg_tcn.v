// ==============================================================================
// Module: neg_tcn.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Truncated-Carry Negation (TCN) Architecture
//
// Reference: "Approximate Negation Circuits for Image Edge Detection"
// Architecture:
//   - Carry propagation is confined strictly to the 'M' least-significant bits.
//   - Lower M bits [M-1:0]: exact M-bit negation (-in_val[M-1:0]).
//   - Upper (WIDTH-M) bits [WIDTH-1:M]: pure bit-flip (~in_val[WIDTH-1:M]) without carry.
//
// Special Cases:
//   - M = 0: equivalent to One's Complement (~in_val).
//   - M = WIDTH: equivalent to Exact Two's Complement (-in_val).
// ==============================================================================

`timescale 1ns / 1ps

module neg_tcn #(
    parameter WIDTH = 11,
    parameter M     = 2     // Number of truncated carry bits (0 <= M <= WIDTH)
)(
    input  wire signed [WIDTH-1:0] in_val,
    output wire signed [WIDTH-1:0] out_val
);

    generate
        if (M == 0) begin : gen_m0
            // M=0: No carry chain, pure bitwise inverter
            assign out_val = ~in_val;
        end
        else if (M >= WIDTH) begin : gen_m_full
            // M >= WIDTH: Full width carry, exact negation
            assign out_val = -in_val;
        end
        else begin : gen_m_split
            wire [M-1:0]       low_exact_neg;
            wire [WIDTH-1-M:0] high_inverted;

            // Lower M bits: exact two's complement within M-bit domain
            assign low_exact_neg = -in_val[M-1:0];

            // Upper bits: bitwise inversion without incoming carry from position M-1
            assign high_inverted = ~in_val[WIDTH-1:M];

            // Concatenate upper inverted bits and lower negated bits
            assign out_val = {high_inverted, low_exact_neg};
        end
    endgenerate

endmodule

