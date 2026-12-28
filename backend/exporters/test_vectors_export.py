"""Exporter 2: test_vectors.csv (standalone arithmetic verification vectors)."""

from __future__ import annotations

import csv

from backend.exporters.hex_utils import format_hex_line
from backend.src.golden_reference import ArithmeticGoldenDataset


TEST_VECTOR_COLUMNS = [
    "vector_id",
    "input_value",
    "input_hex",
    "bit_width",
    "method",
    "parameter_m",
    "expected_exact",
    "expected_exact_hex",
    "expected_approximate",
    "expected_approximate_hex",
    "expected_error",
]


def export_test_vectors(output_path: str, arith: ArithmeticGoldenDataset) -> int:
    w = arith.bit_width
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(TEST_VECTOR_COLUMNS)
        for i in range(arith.vector_count):
            in_val = int(arith.input_signed[i])
            ex_val = int(arith.exact_signed[i])
            ap_val = int(arith.approx_signed[i])
            er_val = int(arith.error_signed[i])
            writer.writerow([
                i,
                in_val,
                format_hex_line(in_val, w),
                w,
                arith.method,
                arith.parameter_m,
                ex_val,
                format_hex_line(ex_val, w),
                ap_val,
                format_hex_line(ap_val, w),
                er_val,
            ])
    return arith.vector_count
