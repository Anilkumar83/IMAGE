"""
Module: edge_magnitude.py
=========================
Absolute-value computation and edge-magnitude calculation.

Pipeline
--------
Given signed gradient arrays Gx and Gy (int32, range ≈ [−1020, +1020]):

  1. Absolute value  :  |G| = negate_if_negative(G)
       • For G ≥ 0  → pass through unchanged.
       • For G < 0  → apply the chosen negation method.

  2. Edge magnitude  :  M = |Gx| + |Gy|
       • Range: [0, 2040] for 8-bit input.
       • Stored as int32 (12-bit range is sufficient; int32 provides headroom).

  3. Normalise / clip to [0, 255] for display:
       • The SAME normalisation procedure is applied for all methods so that
         comparisons are fair.
       • Two modes are available (selected by `norm_mode`):
           'clip'      – clip raw magnitudes to [0, 255] directly.
           'normalize' – scale linearly:  out = M / M.max() × 255
                         Uses the global max across ALL methods computed in one
                         pass so that brightness is comparable.
"""

from __future__ import annotations
import numpy as np
from negation_methods import apply_negation


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_absolute_value(
    G: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
) -> np.ndarray:
    """
    Compute |G| using the specified negation method for negative entries.

    For G[i,j] ≥ 0 : |G[i,j]| = G[i,j]   (pass through)
    For G[i,j] < 0 : |G[i,j]| = negate(G[i,j])  using *method*

    Parameters
    ----------
    G      : np.ndarray, dtype=int32  (signed gradient, any shape)
    method : str  {'exact', 'ones_cpl', 'tcn', 'ctcn'}
    m      : int  carry-truncation parameter
    n_bits : int  word width for negation arithmetic

    Returns
    -------
    np.ndarray, dtype=int32  element-wise |G|
    """
    G = G.astype(np.int32)

    # Boolean mask of negative entries
    neg_mask = G < 0

    if not np.any(neg_mask):
        return G.copy()

    # Negate all entries with the chosen method (vectorised)
    # Then select: negated value where G<0, original where G≥0
    negated = apply_negation(G, method, m, n_bits)
    abs_G   = np.where(neg_mask, negated, G).astype(np.int32)

    return abs_G


def compute_edge_magnitude(
    Gx: np.ndarray,
    Gy: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
) -> np.ndarray:
    """
    Compute the approximate edge magnitude M = |Gx| + |Gy|.

    Parameters
    ----------
    Gx, Gy : np.ndarray, dtype=int32  (signed Sobel gradients)
    method  : str   negation method for absolute-value computation
    m       : int   TCN/CTCN parameter
    n_bits  : int   word width

    Returns
    -------
    np.ndarray, dtype=int32  edge magnitude in range [0, ~2040]
    """
    abs_Gx = compute_absolute_value(Gx, method, m, n_bits)
    abs_Gy = compute_absolute_value(Gy, method, m, n_bits)
    magnitude = (abs_Gx + abs_Gy).astype(np.int32)
    return magnitude


def normalize_magnitude(
    M: np.ndarray,
    norm_mode: str = "normalize",
    global_max: int | None = None,
) -> np.ndarray:
    """
    Convert an integer magnitude map to an 8-bit display image.

    Parameters
    ----------
    M          : np.ndarray, dtype=int32  magnitude in [0, ~2040]
    norm_mode  : str
        'normalize' – scale to [0, 255] using M.max() (or global_max).
        'clip'      – directly clip values to [0, 255].
    global_max : int or None
        When not None, use this denominator for 'normalize' mode so that
        multiple methods are scaled identically.

    Returns
    -------
    np.ndarray, dtype=uint8  ready for display / saving
    """
    M_float = M.astype(np.float64)

    if norm_mode == "normalize":
        denom = float(global_max) if global_max is not None else float(M.max())
        if denom == 0:
            return np.zeros_like(M, dtype=np.uint8)
        scaled = np.clip(M_float / denom * 255.0, 0, 255)
    elif norm_mode == "clip":
        scaled = np.clip(M_float, 0, 255)
    else:
        raise ValueError(f"Unknown norm_mode '{norm_mode}'. Use 'normalize' or 'clip'.")

    return scaled.astype(np.uint8)


def compute_all_edge_images(
    Gx: np.ndarray,
    Gy: np.ndarray,
    m_values: dict[str, int] | None = None,
    n_bits: int = 11,
    norm_mode: str = "normalize",
) -> dict[str, np.ndarray]:
    """
    Compute edge magnitude images for all four negation methods.

    Parameters
    ----------
    Gx, Gy   : np.ndarray, dtype=int32
    m_values : dict mapping method key → m parameter
               e.g. {'tcn': 2, 'ctcn': 2}
               Defaults to m=2 for both TCN and CTCN.
    n_bits   : int   word width
    norm_mode: str   'normalize' or 'clip'

    Returns
    -------
    dict[str, np.ndarray]  keys: 'exact', 'ones_cpl', 'tcn', 'ctcn'
        values: uint8 edge images, all normalised with the SAME global_max
    """
    if m_values is None:
        m_values = {"tcn": 2, "ctcn": 2}

    methods = {
        "exact":    {"method": "exact",    "m": 0},
        "ones_cpl": {"method": "ones_cpl", "m": 0},
        "tcn":      {"method": "tcn",      "m": m_values.get("tcn", 2)},
        "ctcn":     {"method": "ctcn",     "m": m_values.get("ctcn", 2)},
    }

    # --- First pass: compute raw magnitudes ---
    raw_magnitudes: dict[str, np.ndarray] = {}
    for key, cfg in methods.items():
        raw_magnitudes[key] = compute_edge_magnitude(
            Gx, Gy,
            method=cfg["method"],
            m=cfg["m"],
            n_bits=n_bits,
        )

    # --- Determine shared global_max for fair normalisation ---
    global_max = int(max(M.max() for M in raw_magnitudes.values()))
    if global_max == 0:
        global_max = 1

    # --- Second pass: normalise ---
    edge_images: dict[str, np.ndarray] = {}
    for key, M in raw_magnitudes.items():
        edge_images[key] = normalize_magnitude(M, norm_mode, global_max)

    return edge_images


def get_magnitude_stats(M: np.ndarray, label: str = "") -> dict:
    """Return summary statistics for a magnitude map."""
    return {
        "label":  label,
        "min":    int(M.min()),
        "max":    int(M.max()),
        "mean":   float(M.mean()),
        "std":    float(M.std()),
        "nonzero_pct": float(100.0 * np.count_nonzero(M) / M.size),
    }

