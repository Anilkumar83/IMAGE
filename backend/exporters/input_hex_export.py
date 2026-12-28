"""Exporter 3: input_vectors.hex (fixed-width signed two's-complement arithmetic inputs)."""

from __future__ import annotations

from backend.exporters.hex_utils import write_hex_array
from backend.src.golden_reference import ArithmeticGoldenDataset


def export_input_vectors_hex(output_path: str, arith: ArithmeticGoldenDataset) -> int:
    return write_hex_array(output_path, arith.input_signed, arith.bit_width)
