"""Exporter 10: expected_edge_magnitude.hex (raw 12-bit unsigned |Gx| + |Gy|)."""

from __future__ import annotations

from backend.exporters.hex_utils import write_hex_array
from backend.src.golden_reference import FullImageGoldenDataset


def export_expected_edge_magnitude_hex(output_path: str, full_img: FullImageGoldenDataset) -> int:
    return write_hex_array(output_path, full_img.raw_magnitude, full_img.magnitude_width)
