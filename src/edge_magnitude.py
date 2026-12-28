"""
Module: edge_magnitude.py
=========================
Absolute-value computation, edge-magnitude calculation, overflow validation,
and consistent normalization.

Pipeline (matching RTL `abs_val.v`, `edge_magnitude.v`, `norm_output.v`):
  1. |G| = G (when G >= 0), negate(G) (when G < 0)  -> 11-bit unsigned [0, 1020]
  2. M = |Gx| + |Gy|                                -> 12-bit unsigned [0, 2040]
  3. Normalize / clip / shift8 to 8-bit [0, 255] using identical scaling for all methods.
"""

from __future__ import annotations
import numpy as np
from negation_methods import apply_negation


ABS_BITS = 11
MAG_BITS = 12
MAG_MAX_12BIT = (1 << MAG_BITS) - 1  # 4095


def compute_absolute_value(
    G: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
) -> np.ndarray:
    """
    Compute |G| using the specified negation method only for negative entries.
    Non-negative entries pass through unchanged.
    """
    G_arr = np.asarray(G, dtype=np.int32)
    neg_mask = G_arr < 0
    if not np.any(neg_mask):
        return G_arr.copy()

    negated = apply_negation(G_arr, method, m, n_bits)
    return np.where(neg_mask, negated, G_arr).astype(np.int32)


def compute_edge_magnitude(
    Gx: np.ndarray,
    Gy: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
) -> np.ndarray:
    """Compute M = |Gx| + |Gy| as int32 (12-bit unsigned domain [0, 2040])."""
    abs_Gx = compute_absolute_value(Gx, method, m, n_bits)
    abs_Gy = compute_absolute_value(Gy, method, m, n_bits)
    return (abs_Gx.astype(np.int64) + abs_Gy.astype(np.int64)).astype(np.int32)


def validate_magnitude_overflow(M: np.ndarray, mag_bits: int = MAG_BITS) -> dict:
    """Check whether raw edge magnitude fits within unsigned *mag_bits*."""
    max_allowed = (1 << mag_bits) - 1
    m_min = int(M.min())
    m_max = int(M.max())
    return {
        "mag_bits": mag_bits,
        "min_val": m_min,
        "max_val": m_max,
        "max_allowed": max_allowed,
        "has_negative": m_min < 0,
        "has_overflow": m_max > max_allowed,
        "valid": (m_min >= 0) and (m_max <= max_allowed),
    }


def normalize_magnitude(
    M: np.ndarray,
    norm_mode: str = "normalize",
    global_max: int | None = None,
) -> np.ndarray:
    """
    Convert an integer magnitude map to an 8-bit display image [0, 255].

    Modes
    -----
    'normalize' : scale linearly using shared *global_max* (or M.max()).
    'clip'      : saturate values > 255 to 255 (matches RTL `norm_mode=0`).
    'shift8'    : divide by 8 via right-shift >> 3 clipped to 255 (matches RTL `norm_mode=1`).
    """
    M_arr = np.asarray(M, dtype=np.int32)
    if norm_mode == "normalize":
        denom = float(global_max) if global_max is not None else float(M_arr.max())
        if denom <= 0:
            return np.zeros_like(M_arr, dtype=np.uint8)
        scaled = np.clip(M_arr.astype(np.float64) / denom * 255.0, 0, 255)
        return np.round(scaled).astype(np.uint8)
    elif norm_mode == "clip":
        return np.clip(M_arr, 0, 255).astype(np.uint8)
    elif norm_mode == "shift8":
        shifted = np.right_shift(np.maximum(M_arr, 0), 3)
        return np.clip(shifted, 0, 255).astype(np.uint8)
    else:
        raise ValueError(
            f"Unknown norm_mode '{norm_mode}'. Use 'normalize', 'clip', or 'shift8'."
        )


def compute_all_edge_images(
    Gx: np.ndarray,
    Gy: np.ndarray,
    m_values: dict[str, int] | None = None,
    n_bits: int = 11,
    norm_mode: str = "normalize",
    return_raw: bool = False,
) -> dict[str, np.ndarray] | tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """
    Compute edge magnitude images for all four negation methods using identical
    shared normalization across all methods.
    """
    if m_values is None:
        m_values = {"tcn": 2, "ctcn": 2}

    methods = {
        "exact":    {"method": "exact",    "m": 0},
        "ones_cpl": {"method": "ones_cpl", "m": 0},
        "tcn":      {"method": "tcn",      "m": m_values.get("tcn", 2)},
        "ctcn":     {"method": "ctcn",     "m": m_values.get("ctcn", 2)},
    }

    raw_magnitudes: dict[str, np.ndarray] = {}
    for key, cfg in methods.items():
        raw_magnitudes[key] = compute_edge_magnitude(
            Gx, Gy, method=cfg["method"], m=cfg["m"], n_bits=n_bits
        )

    global_max = int(max(int(M.max()) for M in raw_magnitudes.values()))
    if global_max <= 0:
        global_max = 1

    edge_images: dict[str, np.ndarray] = {}
    for key, M in raw_magnitudes.items():
        edge_images[key] = normalize_magnitude(M, norm_mode, global_max)

    if return_raw:
        return edge_images, raw_magnitudes
    return edge_images


def get_magnitude_stats(M: np.ndarray, label: str = "") -> dict:
    """Return summary statistics for a magnitude map."""
    return {
        "label": label,
        "min": int(M.min()),
        "max": int(M.max()),
        "mean": float(M.mean()),
        "std": float(M.std()),
        "nonzero_pct": float(100.0 * np.count_nonzero(M) / M.size),
    }
