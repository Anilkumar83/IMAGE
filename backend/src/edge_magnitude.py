"""Absolute gradient and raw L1 edge magnitude computation (|Gx| + |Gy|).

Strictly separates raw mathematical edge magnitudes (12-bit unsigned [0, 2040])
from display normalization (`normalization.py`).
"""

from __future__ import annotations

import numpy as np

from backend.config import DEFAULT_MAG_WIDTH, DEFAULT_WORD_WIDTH
from backend.src.negation_methods import apply_negation


def compute_absolute_gradient(
    grad: np.ndarray,
    method: str,
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
) -> np.ndarray:
    """Compute unsigned |G| using the selected negation method ONLY where G < 0.

    Special corner case note:
        For bit_width = 11, the most-negative signed value is -1024.
        Its wrapped 11-bit exact negation is 0x400, which interpreted as an
        11-bit UNSIGNED magnitude equals +1024. Standard 8-bit Sobel gradients
        stay strictly in [-1020, +1020], so -1024 never arises from 8-bit images.
    """
    g = np.asarray(grad, dtype=np.int32)
    neg_mask = g < 0
    if not np.any(neg_mask):
        return g.copy()

    neg_signed = apply_negation(g, method=method, bit_width=bit_width, parameters={"m": m})
    # For -2^(W-1), wrapped signed value equals -2^(W-1); reinterpret unsigned bits as +2^(W-1)
    mask = np.int64((1 << bit_width) - 1)
    neg_unsigned = (neg_signed.astype(np.int64) & mask).astype(np.int32)
    return np.where(neg_mask, neg_unsigned, g).astype(np.int32)


def compute_raw_edge_magnitude(
    gx: np.ndarray,
    gy: np.ndarray,
    method: str,
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (abs_gx, abs_gy, raw_magnitude = |Gx| + |Gy|) as int32."""
    abs_gx = compute_absolute_gradient(gx, method=method, m=m, bit_width=bit_width)
    abs_gy = compute_absolute_gradient(gy, method=method, m=m, bit_width=bit_width)
    mag = (abs_gx.astype(np.int64) + abs_gy.astype(np.int64)).astype(np.int32)
    return abs_gx, abs_gy, mag


def check_magnitude_range(mag: np.ndarray, mag_width: int = DEFAULT_MAG_WIDTH) -> dict:
    """Validate raw magnitude array fits inside unsigned mag_width bits."""
    max_allowed = (1 << mag_width) - 1
    m_min, m_max = int(mag.min()), int(mag.max())
    return {
        "mag_width": mag_width,
        "min_value": m_min,
        "max_value": m_max,
        "max_allowed": max_allowed,
        "theoretical_sobel_max": 2040,
        "has_negative": m_min < 0,
        "has_overflow": m_max > max_allowed,
        "valid": (m_min >= 0) and (m_max <= max_allowed),
    }
