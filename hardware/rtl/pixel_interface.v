// ==============================================================================
// Module: pixel_interface.v
// Project: Approximate Negation Circuits for Image Edge Detection (Phase 2)
// Description: Streaming 3x3 Sliding Window Generator with Dual Line Buffers
//
// Operates on raster-scanned incoming 8-bit pixels:
//   - Uses 2 line buffers of depth LINE_WIDTH to buffer previous rows.
//   - Shifts pixels across a 3x3 neighborhood register array.
//   - Asserts window_valid when at least 2 full rows and 2 pixels are buffered.
// ==============================================================================

`timescale 1ns / 1ps

module pixel_interface #(
    parameter PIXEL_WIDTH = 8,
    parameter LINE_WIDTH  = 512
)(
    input  wire                   clk,
    input  wire                   rst_n,
    input  wire                   pixel_valid_in,
    input  wire [PIXEL_WIDTH-1:0] pixel_in,

    output wire                   window_valid_out,
    output reg  [PIXEL_WIDTH-1:0] p00, p01, p02,
    output reg  [PIXEL_WIDTH-1:0] p10, p11, p12,
    output reg  [PIXEL_WIDTH-1:0] p20, p21, p22
);

    // Two line buffers storing previous two rows
    reg [PIXEL_WIDTH-1:0] line_buf_0 [0:LINE_WIDTH-1];
    reg [PIXEL_WIDTH-1:0] line_buf_1 [0:LINE_WIDTH-1];

    reg [15:0] wr_ptr;
    reg [15:0] col_count;
    reg [15:0] row_count;

    wire [PIXEL_WIDTH-1:0] row0_in;
    wire [PIXEL_WIDTH-1:0] row1_in;
    wire [PIXEL_WIDTH-1:0] row2_in;

    assign row2_in = pixel_in;
    assign row1_in = line_buf_0[wr_ptr];
    assign row0_in = line_buf_1[wr_ptr];

    // Status valid detection
    assign window_valid_out = (row_count >= 16'd2 && col_count >= 16'd2);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wr_ptr    <= 16'd0;
            col_count <= 16'd0;
            row_count <= 16'd0;

            p00 <= {PIXEL_WIDTH{1'b0}}; p01 <= {PIXEL_WIDTH{1'b0}}; p02 <= {PIXEL_WIDTH{1'b0}};
            p10 <= {PIXEL_WIDTH{1'b0}}; p11 <= {PIXEL_WIDTH{1'b0}}; p12 <= {PIXEL_WIDTH{1'b0}};
            p20 <= {PIXEL_WIDTH{1'b0}}; p21 <= {PIXEL_WIDTH{1'b0}}; p22 <= {PIXEL_WIDTH{1'b0}};
        end
        else if (pixel_valid_in) begin
            // Shift 3x3 register matrix
            p02 <= row0_in; p01 <= p02; p00 <= p01;
            p12 <= row1_in; p11 <= p12; p10 <= p11;
            p22 <= row2_in; p21 <= p22; p20 <= p21;

            // Write to line buffers
            line_buf_0[wr_ptr] <= row2_in;
            line_buf_1[wr_ptr] <= row1_in;

            // Manage buffer pointers & counters
            if (wr_ptr == LINE_WIDTH - 1) begin
                wr_ptr    <= 16'd0;
                col_count <= 16'd0;
                row_count <= row_count + 16'd1;
            end
            else begin
                wr_ptr    <= wr_ptr + 16'd1;
                col_count <= col_count + 16'd1;
            end
        end
    end

endmodule

