// ==============================================================================
// Module: neg_ctcn.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Corrected Truncated-Carry Negation (CTCN) Architecture
//
// Reference: "Approximate Negation Circuits for Image Edge Detection"
// Architecture:
//   - Extends TCN by adding dedicated carry-compensation logic.
//   - TCN drops the carry out from position M-1 into bit M.
//   - In exact negation, an M-bit zero produces a carry-out of 1 (~0 + 1 = 2^M).
//   - CTCN restores this dropped carry by adding 2^M when the lower M bits are zero.
//
// Special Cases:
//   - M = 0: baseline One's Complement.
//   - M = WIDTH: exact Two's Complement.
// ==============================================================================

`timescale 1ns / 1ps

module neg_ctcn #(
    parameter WIDTH = 11,
    parameter M     = 2     // Number of truncated carry bits (0 <= M <= WIDTH)
)(
    input  wire signed [WIDTH-1:0] in_val,
    output wire signed [WIDTH-1:0] out_val
);

    generate
        if (M == 0) begin : gen_ctcn_m0
            assign out_val = ~in_val;
        end
        else if (M >= WIDTH) begin : gen_ctcn_full
            assign out_val = -in_val;
        end
        else begin : gen_ctcn_corrected
            wire [WIDTH-1:0] tcn_raw;
            wire             carry_out_m;
            wire [WIDTH-1:0] correction;

            // Step 1: Base TCN computation
            neg_tcn #(
                .WIDTH(WIDTH),
                .M(M)
            ) u_tcn_base (
                .in_val(in_val),
                .out_val(tcn_raw)
            );

            // Step 2: Carry-out condition detection (NOR reduction of lower M bits)
            // Carry out of M-bit negation is 1 iff all lower M bits are 0
            assign carry_out_m = (in_val[M-1:0] == {M{1'b0}}) ? 1'b1 : 1'b0;

            // Step 3: Add compensation weight 2^M
            assign correction = carry_out_m ? ({{(WIDTH-1-M){1'b0}}, 1'b1, {M{1'b0}}}) : {WIDTH{1'b0}};

            assign out_val = tcn_raw + correction;
        end
    endgenerate

endmodule

