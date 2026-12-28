"""Exporter 7: grayscale_pixels.hex (8-bit unsigned row-major grayscale image pixels)."""

from __future__ import annotations

from backend.exporters.hex_utils import write_hex_array
from backend.src.golden_reference import FullImageGoldenDataset


def export_grayscale_pixels_hex(output_path: str, full_img: FullImageGoldenDataset) -> int:
    return write_hex_array(output_path, full_img.gray_pixels, full_img.pixel_width)
