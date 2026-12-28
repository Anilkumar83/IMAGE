"""Exporter 5: expected_outputs.hex (fixed-width signed two's-complement arithmetic outputs)."""

from __future__ import annotations

from backend.exporters.hex_utils import write_hex_array
from backend.src.golden_reference import ArithmeticGoldenDataset


def export_expected_outputs_hex(output_path: str, arith: ArithmeticGoldenDataset) -> int:
    return write_hex_array(output_path, arith.approx_signed, arith.bit_width)
