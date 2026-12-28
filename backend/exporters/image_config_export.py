"""Exporter 8: image_config.json (full-image dataset metadata and ordering contract)."""

from __future__ import annotations

import json

from backend.config import EXPORT_SCHEMA_VERSION
from backend.exporters.hex_utils import hex_digit_count
from backend.src.golden_reference import FullImageGoldenDataset


def export_image_config(output_path: str, full_img: FullImageGoldenDataset) -> dict:
    doc = {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "image_identifier": full_img.image_id,
        "width": full_img.width,
        "height": full_img.height,
        "pixel_count": full_img.width * full_img.height,
        "pixel_depth_bits": full_img.pixel_width,
        "pixel_hex_digits": hex_digit_count(full_img.pixel_width),
        "pixel_format": "unsigned_integer_hex",
        "color_model": "grayscale_8bit_L",
        "pixel_ordering": "row_major_top_left_to_bottom_right",
        "border_policy": full_img.border_policy,
        "sobel_kernel_convention": {
            "operator": "3x3_2d_correlation_unflipped",
            "gx_kernel": [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]],
            "gy_kernel": [[-1, -2, -1], [0, 0, 0], [1, 2, 1]],
        },
        "gradient_width_bits": full_img.gradient_width,
        "gradient_signedness": "signed_twos_complement",
        "gradient_hex_digits": hex_digit_count(full_img.gradient_width),
        "expected_gx_gy_format": "interleaved_2_lines_per_pixel_gx_then_gy",
        "expected_gx_gy_line_count": 2 * full_img.width * full_img.height,
        "output_magnitude_width_bits": full_img.magnitude_width,
        "output_magnitude_signedness": "unsigned",
        "output_magnitude_hex_digits": hex_digit_count(full_img.magnitude_width),
        "output_magnitude_is_raw": True,
        "selected_architecture": full_img.method,
        "parameter_m": full_img.parameter_m,
        "grayscale_sha256": full_img.gray_sha256,
    }
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=2)
    return doc
