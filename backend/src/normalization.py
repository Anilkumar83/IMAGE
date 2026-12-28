"""Display normalization for edge magnitude maps (strictly separated from raw hardware data)."""

from __future__ import annotations

import numpy as np


SUPPORTED_NORM_MODES = ("normalize", "clip", "shift8")


def normalize_for_display(
    raw_magnitude: np.ndarray,
    norm_mode: str = "normalize",
    global_max: int | None = None,
) -> np.ndarray:
    """Convert raw integer magnitude map into an 8-bit uint8 display image.

    Modes:
        normalize : linear scaling using shared `global_max` across all architectures
        clip      : saturate values > 255 to 255
        shift8    : divide by 8 (>> 3), saturated to [0, 255] (maps 2040 -> 255)
    """
    if norm_mode not in SUPPORTED_NORM_MODES:
        raise ValueError(f"Unsupported norm_mode '{norm_mode}'. Choose from {SUPPORTED_NORM_MODES}.")

    mag = np.asarray(raw_magnitude, dtype=np.int32)
    if norm_mode == "normalize":
        denom = float(global_max) if global_max is not None else float(mag.max())
        if denom <= 0.0:
            return np.zeros_like(mag, dtype=np.uint8)
        scaled = np.clip(mag.astype(np.float64) / denom * 255.0, 0.0, 255.0)
        return np.round(scaled).astype(np.uint8)
    if norm_mode == "clip":
        return np.clip(mag, 0, 255).astype(np.uint8)
    shifted = np.right_shift(np.maximum(mag, 0), 3)
    return np.clip(shifted, 0, 255).astype(np.uint8)


def normalize_all_shared(
    raw_magnitudes: dict[str, np.ndarray],
    norm_mode: str = "normalize",
) -> tuple[dict[str, np.ndarray], int]:
    """Normalize all architecture magnitude maps using ONE shared global_max."""
    global_max = int(max(int(m.max()) for m in raw_magnitudes.values())) if raw_magnitudes else 0
    safe_denom = global_max if global_max > 0 else 0
    images = {
        key: normalize_for_display(mag, norm_mode=norm_mode, global_max=safe_denom)
        for key, mag in raw_magnitudes.items()
    }
    return images, global_max
