"""Deterministic 8-bit grayscale conversion and statistics."""

from __future__ import annotations

import hashlib
import numpy as np
from PIL import Image


def rgb_to_grayscale(rgb: np.ndarray) -> np.ndarray:
    """Convert an HxWx3 uint8 RGB array to HxW uint8 grayscale (ITU-R BT.601 via PIL 'L')."""
    if rgb.ndim == 2:
        if rgb.dtype != np.uint8:
            raise ValueError(f"Expected uint8 grayscale array, got {rgb.dtype}.")
        return rgb.copy()
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError(f"Expected HxWx3 uint8 RGB array, got shape={rgb.shape}, dtype={rgb.dtype}.")
    gray_img = Image.fromarray(rgb, mode="RGB").convert("L")
    return np.array(gray_img, dtype=np.uint8)


def compute_array_sha256(arr: np.ndarray) -> str:
    h = hashlib.sha256()
    h.update(str(arr.shape).encode("utf-8"))
    h.update(str(arr.dtype).encode("utf-8"))
    h.update(np.ascontiguousarray(arr).tobytes())
    return h.hexdigest()


def grayscale_stats(gray: np.ndarray) -> dict:
    """Return summary statistics for an 8-bit grayscale image."""
    if gray.ndim != 2 or gray.dtype != np.uint8:
        raise ValueError("grayscale_stats expects a 2-D uint8 array.")
    return {
        "height": int(gray.shape[0]),
        "width": int(gray.shape[1]),
        "pixel_count": int(gray.size),
        "min_pixel": int(gray.min()),
        "max_pixel": int(gray.max()),
        "mean_pixel": round(float(gray.mean()), 4),
        "std_pixel": round(float(gray.std()), 4),
        "dtype": "uint8",
        "bit_depth": 8,
        "sha256": compute_array_sha256(gray),
    }
