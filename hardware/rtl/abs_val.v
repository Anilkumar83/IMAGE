// ==============================================================================
// Module: abs_val.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Absolute Value Processing Unit with Negation Architecture Selection
//
// Selection Modes (method_sel):
//   2'b00: Exact Two's Complement Negation (-x = ~x + 1)
//   2'b01: One's Complement Negation (-x ≈ ~x)
//   2'b10: Truncated-Carry Negation (TCN, parameter M)
//   2'b11: Corrected Truncated-Carry Negation (CTCN, parameter M)
//
// Behavior:
//   - If in_grad >= 0 (sign bit == 0): out_abs = in_grad (passed through unchanged)
//   - If in_grad <  0 (sign bit == 1): out_abs = selected_negation(in_grad)
// ==============================================================================

`timescale 1ns / 1ps

module abs_val #(
    parameter WIDTH = 11,
    parameter M     = 2
)(
    input  wire signed [WIDTH-1:0] in_grad,
    input  wire [1:0]              method_sel,
    output wire [WIDTH-1:0]        out_abs
);

    wire signed [WIDTH-1:0] neg_exact_out;
    wire signed [WIDTH-1:0] neg_ones_out;
    wire signed [WIDTH-1:0] neg_tcn_out;
    wire signed [WIDTH-1:0] neg_ctcn_out;

    reg  signed [WIDTH-1:0] selected_neg;

    // Instantiate all 4 negation architectures
    neg_exact #(.WIDTH(WIDTH)) u_exact (
        .in_val(in_grad),
        .out_val(neg_exact_out)
    );

    neg_ones_cpl #(.WIDTH(WIDTH)) u_ones (
        .in_val(in_grad),
        .out_val(neg_ones_out)
    );

    neg_tcn #(.WIDTH(WIDTH), .M(M)) u_tcn (
        .in_val(in_grad),
        .out_val(neg_tcn_out)
    );

    neg_ctcn #(.WIDTH(WIDTH), .M(M)) u_ctcn (
        .in_val(in_grad),
        .out_val(neg_ctcn_out)
    );

    // MUX between negation architectures
    always @(*) begin
        case (method_sel)
            2'b00:   selected_neg = neg_exact_out;
            2'b01:   selected_neg = neg_ones_out;
            2'b10:   selected_neg = neg_tcn_out;
            2'b11:   selected_neg = neg_ctcn_out;
            default: selected_neg = neg_exact_out;
        endcase
    end

    // Absolute value selection: pass positive unchanged, negate negative
    assign out_abs = (in_grad[WIDTH-1] == 1'b1) ? selected_neg[WIDTH-1:0] : in_grad[WIDTH-1:0];

endmodule

