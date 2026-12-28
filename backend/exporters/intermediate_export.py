"""Exporter 4: intermediate_golden.csv (intermediate arithmetic & gradient signals)."""

from __future__ import annotations

import csv

from backend.exporters.hex_utils import format_hex_line
from backend.src.golden_reference import ArithmeticGoldenDataset, FullImageGoldenDataset


INTERMEDIATE_COLUMNS = [
    "vector_id",
    "gx",
    "gy",
    "selected_signed_input",
    "x_low_hex",
    "x_high_hex",
    "tcn_raw_signed",
    "carry_out",
    "correction_term",
    "abs_gx",
    "abs_gy",
    "raw_magnitude",
    "expected_exact",
    "expected_result",
    "expected_result_hex",
    "error_signed",
]


def export_intermediate_golden(
    output_path: str,
    arith: ArithmeticGoldenDataset | None = None,
    full_img: FullImageGoldenDataset | None = None,
) -> int:
    """Export intermediate golden CSV.

    If `arith` is supplied (arithmetic / combined mode), every standalone arithmetic
    vector includes exact low/high splits, TCN raw, carry-out, correction, exact,
    approximate result, and error. If `full_img` is also supplied, corresponding
    Sobel gx/gy/abs_gx/abs_gy/raw_magnitude values are populated for matching indices
    (empty when only standalone arithmetic mode is active).
    """
    gx_f = full_img.gx_signed.ravel() if full_img is not None else None
    gy_f = full_img.gy_signed.ravel() if full_img is not None else None
    agx_f = full_img.abs_gx.ravel() if full_img is not None else None
    agy_f = full_img.abs_gy.ravel() if full_img is not None else None
    mag_f = full_img.raw_magnitude.ravel() if full_img is not None else None

    if arith is None:
        raise ValueError("Arithmetic golden dataset is required for intermediate_golden.csv.")

    w = arith.bit_width
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(INTERMEDIATE_COLUMNS)
        for i in range(arith.vector_count):
            gx_v = int(gx_f[i]) if (gx_f is not None and i < len(gx_f)) else ""
            gy_v = int(gy_f[i]) if (gy_f is not None and i < len(gy_f)) else ""
            agx_v = int(agx_f[i]) if (agx_f is not None and i < len(agx_f)) else ""
            agy_v = int(agy_f[i]) if (agy_f is not None and i < len(agy_f)) else ""
            mag_v = int(mag_f[i]) if (mag_f is not None and i < len(mag_f)) else ""
            res_v = int(arith.approx_signed[i])
            writer.writerow([
                i,
                gx_v,
                gy_v,
                int(arith.input_signed[i]),
                format_hex_line(int(arith.x_low[i]), w),
                format_hex_line(int(arith.x_high[i]), w),
                int(arith.tcn_raw_signed[i]),
                int(arith.carry_out[i]),
                int(arith.correction_term[i]),
                agx_v,
                agy_v,
                mag_v,
                int(arith.exact_signed[i]),
                res_v,
                format_hex_line(res_v, w),
                int(arith.error_signed[i]),
            ])
    return arith.vector_count
