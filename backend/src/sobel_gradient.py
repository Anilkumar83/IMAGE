"""Standard 3x3 Sobel gradient computation (2D correlation convention).

Kernel definitions (unflipped 2D correlation — matches standard sliding-window order):

    Gx = [[-1,  0,  1],       Gy = [[-1, -2, -1],
          [-2,  0,  2],             [ 0,  0,  0],
          [-1,  0,  1]]             [ 1,  2,  1]]

    Gx(r,c) = (p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)
    Gy(r,c) = (p20 + 2*p21 + p22) - (p00 + 2*p01 + p02)

For 8-bit unsigned pixels [0, 255]:
    Theoretical range: [-1020, +1020]
    Minimum signed two's-complement width: 11 bits ([-1024, +1023])
"""

from __future__ import annotations

import numpy as np

try:
    from scipy.ndimage import correlate as _sp_correlate
    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False


GX_KERNEL = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.int32)
GY_KERNEL = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.int32)

THEORETICAL_GRADIENT_MIN = -1020
THEORETICAL_GRADIENT_MAX = 1020
SOBEL_GRADIENT_WIDTH = 11
SUPPORTED_BORDER_MODES = ("reflect", "constant")


def _manual_correlate_3x3(img: np.ndarray, kernel: np.ndarray, border_mode: str) -> np.ndarray:
    pad_mode = "constant" if border_mode == "constant" else "reflect"
    padded = np.pad(img.astype(np.int64), ((1, 1), (1, 1)), mode=pad_mode)
    h, w = img.shape
    out = np.zeros((h, w), dtype=np.int64)
    for r in range(3):
        for c in range(3):
            coeff = int(kernel[r, c])
            if coeff != 0:
                out += coeff * padded[r : r + h, c : c + w]
    return out.astype(np.int32)


def compute_sobel_gradients(
    gray: np.ndarray,
    border_mode: str = "reflect",
    use_correlation: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute signed 3x3 Sobel gradients (Gx, Gy) as int32 arrays."""
    if gray.ndim != 2:
        raise ValueError(f"Expected 2-D grayscale image, got shape {gray.shape}.")
    if gray.dtype != np.uint8:
        raise ValueError(f"Expected uint8 grayscale image, got dtype {gray.dtype}.")
    if border_mode not in SUPPORTED_BORDER_MODES:
        raise ValueError(f"Unsupported border_mode '{border_mode}'. Choose from {SUPPORTED_BORDER_MODES}.")

    img_i = gray.astype(np.int32)
    kx = GX_KERNEL if use_correlation else np.flip(GX_KERNEL)
    ky = GY_KERNEL if use_correlation else np.flip(GY_KERNEL)

    if _HAS_SCIPY:
        gx = _sp_correlate(img_i, kx, mode=border_mode).astype(np.int32)
        gy = _sp_correlate(img_i, ky, mode=border_mode).astype(np.int32)
    else:
        gx = _manual_correlate_3x3(img_i, kx, border_mode)
        gy = _manual_correlate_3x3(img_i, ky, border_mode)

    return gx, gy


def verify_sobel_range(gx: np.ndarray, gy: np.ndarray, bit_width: int = SOBEL_GRADIENT_WIDTH) -> dict:
    """Verify Gx and Gy fit within theoretical Sobel range and signed bit width."""
    s_min = -(1 << (bit_width - 1))
    s_max = (1 << (bit_width - 1)) - 1
    gx_min, gx_max = int(gx.min()), int(gx.max())
    gy_min, gy_max = int(gy.min()), int(gy.max())
    return {
        "bit_width": bit_width,
        "signed_min": s_min,
        "signed_max": s_max,
        "gx_min": gx_min,
        "gx_max": gx_max,
        "gy_min": gy_min,
        "gy_max": gy_max,
        "within_theoretical_sobel_range": (
            gx_min >= THEORETICAL_GRADIENT_MIN and gx_max <= THEORETICAL_GRADIENT_MAX
            and gy_min >= THEORETICAL_GRADIENT_MIN and gy_max <= THEORETICAL_GRADIENT_MAX
        ),
        "within_signed_width": (
            gx_min >= s_min and gx_max <= s_max and gy_min >= s_min and gy_max <= s_max
        ),
    }


def gradient_statistics(gx: np.ndarray, gy: np.ndarray) -> dict:
    return {
        "gx_min": int(gx.min()),
        "gx_max": int(gx.max()),
        "gx_mean": round(float(gx.mean()), 4),
        "gx_std": round(float(gx.std()), 4),
        "gy_min": int(gy.min()),
        "gy_max": int(gy.max()),
        "gy_mean": round(float(gy.mean()), 4),
        "gy_std": round(float(gy.std()), 4),
        "negative_gx_count": int((gx < 0).sum()),
        "negative_gy_count": int((gy < 0).sum()),
        "zero_gx_count": int((gx == 0).sum()),
        "zero_gy_count": int((gy == 0).sum()),
        "positive_gx_count": int((gx > 0).sum()),
        "positive_gy_count": int((gy > 0).sum()),
        "required_signed_bits": SOBEL_GRADIENT_WIDTH,
        "kernel_convention": "2d_correlation_unflipped",
    }
