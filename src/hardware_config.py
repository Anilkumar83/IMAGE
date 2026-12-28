"""
Module: hardware_config.py
==========================
Validated configuration dataclass for Software-to-Hardware Reference Export.
"""

from __future__ import annotations
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class HardwareConfig:
    """Configuration contract for Phase 1 hardware-ready reference exports."""
    word_width: int = 11
    pixel_width: int = 8
    magnitude_width: int = 12
    output_width: int = 8
    signed_format: str = "twos_complement"
    selected_architecture: str = "ctcn"
    tcn_m: int = 2
    ctcn_m: int = 2
    image_height: int = 0
    image_width: int = 0
    pixel_ordering: str = "row_major_top_left_to_bottom_right"
    border_policy: str = "reflect"
    norm_mode: str = "normalize"
    encoding_format: str = "fixed_width_hex_readmemh"
    dataset_a_vector_count: int = 0
    dataset_b_vector_count: int = 0

    def validate(self) -> None:
        if self.word_width < 2 or self.word_width > 32:
            raise ValueError(f"Invalid word_width: {self.word_width}")
        if self.pixel_width != 8:
            raise ValueError(f"Expected 8-bit pixels, got {self.pixel_width}")
        if not (0 <= self.tcn_m <= self.word_width):
            raise ValueError(f"tcn_m={self.tcn_m} out of [0, {self.word_width}]")
        if not (0 <= self.ctcn_m <= self.word_width):
            raise ValueError(f"ctcn_m={self.ctcn_m} out of [0, {self.word_width}]")
        if self.image_height <= 0 or self.image_width <= 0:
            raise ValueError(f"Invalid image dimensions: {self.image_height}x{self.image_width}")

    def to_dict(self) -> dict:
        return asdict(self)
