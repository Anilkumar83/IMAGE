"""Exporter 1: hardware_config.json."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from backend.config import (
    ARCHITECTURE_NAMES,
    EXPORT_SCHEMA_VERSION,
    PROJECT_NAME,
    SOFTWARE_VERSION,
)
from backend.exporters.hex_utils import hex_digit_count


def export_hardware_config(
    output_path: str,
    method: str,
    parameter_m: int,
    bit_width: int,
    pixel_width: int = 8,
    magnitude_width: int = 12,
    border_policy: str = "reflect",
    norm_mode_for_display: str = "normalize",
    random_seed: int = 42,
    export_id: str = "",
) -> dict:
    eff_m = int(parameter_m) if method in ("tcn", "ctcn") else 0
    doc = {
        "project_name": PROJECT_NAME,
        "schema_version": EXPORT_SCHEMA_VERSION,
        "software_version": SOFTWARE_VERSION,
        "export_id": export_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "architecture": {
            "key": method,
            "name": ARCHITECTURE_NAMES.get(method, method),
            "parameter_m": eff_m,
            "parameter_m_meaning": "Carry-chain width in LSBs (0 <= m <= word_width) for TCN/CTCN; 0 otherwise.",
        },
        "arithmetic": {
            "word_width_bits": int(bit_width),
            "hex_digits_per_word": hex_digit_count(bit_width),
            "signedness": "signed",
            "encoding": "twos_complement",
            "overflow_policy": "modular_wrap_2_pow_W",
            "rounding_policy": "none_integer_exact",
            "signed_min": -(1 << (bit_width - 1)),
            "signed_max": (1 << (bit_width - 1)) - 1,
        },
        "image_pipeline_conventions": {
            "pixel_width_bits": int(pixel_width),
            "pixel_signedness": "unsigned",
            "pixel_ordering": "row_major_top_left_to_bottom_right",
            "border_policy": border_policy,
            "gradient_convention": "sobel_3x3_2d_correlation_unflipped",
            "gradient_width_bits": 11,
            "theoretical_gradient_range": [-1020, 1020],
            "magnitude_convention": "L1_sum_abs_gx_plus_abs_gy",
            "magnitude_width_bits": int(magnitude_width),
            "theoretical_magnitude_range": [0, 2040],
            "exported_magnitude_is_raw": True,
            "display_normalization_mode_separate": norm_mode_for_display,
        },
        "provenance": {
            "random_seed": int(random_seed),
            "equation_note": (
                "CTCN uses carry_out = 1 iff (x & (2^m - 1)) == 0 for 1 <= m < W, "
                "derived from exact two's-complement carry propagation. Base IEEE paper PDF "
                "was not included in repository; confirm equation against source paper before ASIC/FPGA sign-off."
            ),
            "hardware_claims_disclaimer": (
                "Software-generated reference configuration only. Contains no FPGA/ASIC area, timing, or power measurements."
            ),
        },
    }
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=2)
    return doc
