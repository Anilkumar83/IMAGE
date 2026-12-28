"""Evaluation metrics separating arithmetic approximation error from image quality.

Strict RFC 8259 JSON handling:
    When MSE == 0 (lossless), PSNR is mathematically infinite.
    We return: psnr_db = None, is_lossless = True, psnr_display = "∞ (Lossless)"
    instead of fabricating a numeric substitute like 999.0.
"""

from __future__ import annotations

import numpy as np

from backend.config import DEFAULT_WORD_WIDTH
from backend.src.negation_methods import apply_negation, exact_negation, get_method_label

try:
    from skimage.metrics import structural_similarity as _sk_ssim
    _HAS_SKIMAGE = True
except ImportError:
    _HAS_SKIMAGE = False


def evaluate_arithmetic_error(
    values: np.ndarray,
    method: str,
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
    negative_only: bool = True,
) -> dict:
    """Evaluate negation error relative to exact W-bit two's-complement negation."""
    flat = np.asarray(values, dtype=np.int32).ravel()
    pool = flat[flat < 0] if negative_only else flat
    if pool.size == 0:
        return {
            "method": method,
            "method_label": get_method_label(method),
            "m": int(m) if method in ("tcn", "ctcn") else 0,
            "bit_width": int(bit_width),
            "n_samples": 0,
            "mae": 0.0,
            "mse": 0.0,
            "max_abs_error": 0,
            "min_error": 0,
            "max_error": 0,
            "mismatch_count": 0,
            "error_rate": 0.0,
            "mre": 0.0,
            "mred": 0.0,
            "mred_zero_excluded_count": 0,
        }

    exact = exact_negation(pool, bit_width=bit_width)
    approx = apply_negation(pool, method=method, bit_width=bit_width, parameters={"m": m})
    err = approx.astype(np.int64) - exact.astype(np.int64)

    n = int(pool.size)
    mismatch_count = int((err != 0).sum())
    nonzero = exact != 0
    zero_excluded = int((~nonzero).sum())
    if nonzero.any():
        denom = np.abs(exact[nonzero].astype(np.float64))
        mre = float((err[nonzero].astype(np.float64) / denom).mean())
        mred = float((np.abs(err[nonzero].astype(np.float64)) / denom).mean())
    else:
        mre = 0.0
        mred = 0.0

    return {
        "method": method,
        "method_label": get_method_label(method),
        "m": int(m) if method in ("tcn", "ctcn") else 0,
        "bit_width": int(bit_width),
        "n_samples": n,
        "mae": round(float(np.abs(err).mean()), 6),
        "mse": round(float((err.astype(np.float64) ** 2).mean()), 6),
        "max_abs_error": int(np.abs(err).max()),
        "min_error": int(err.min()),
        "max_error": int(err.max()),
        "mismatch_count": mismatch_count,
        "error_rate": round(float(mismatch_count / n), 6),
        "mre": round(mre, 6),
        "mred": round(mred, 6),
        "mred_zero_excluded_count": zero_excluded,
    }


def compute_ssim_safe(ref: np.ndarray, approx: np.ndarray) -> float:
    """Compute SSIM safely for small or constant uint8 images."""
    if ref.shape != approx.shape:
        raise ValueError(f"SSIM shape mismatch: {ref.shape} vs {approx.shape}.")
    if np.array_equal(ref, approx):
        return 1.0
    min_side = min(ref.shape[:2])
    if min_side < 3:
        return 0.0
    win = min(11, min_side if min_side % 2 == 1 else min_side - 1)
    win = max(3, win)
    if _HAS_SKIMAGE:
        return float(_sk_ssim(ref, approx, data_range=255, win_size=win))
    # Pure NumPy fallback
    a = ref.astype(np.float64)
    b = approx.astype(np.float64)
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    mu_a, mu_b = a.mean(), b.mean()
    sig_a2, sig_b2 = a.var(), b.var()
    sig_ab = ((a - mu_a) * (b - mu_b)).mean()
    return float(((2 * mu_a * mu_b + c1) * (2 * sig_ab + c2)) / ((mu_a**2 + mu_b**2 + c1) * (sig_a2 + sig_b2 + c2)))


def compute_edge_f1(ref: np.ndarray, approx: np.ndarray, threshold: int = 30) -> dict:
    ref_b = ref >= threshold
    app_b = approx >= threshold
    tp = int(np.logical_and(ref_b, app_b).sum())
    fp = int(np.logical_and(~ref_b, app_b).sum())
    fn = int(np.logical_and(ref_b, ~app_b).sum())
    prec = float(tp / (tp + fp)) if (tp + fp) > 0 else 1.0
    rec = float(tp / (tp + fn)) if (tp + fn) > 0 else 1.0
    f1 = float(2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return {"precision": round(prec, 6), "recall": round(rec, 6), "f1": round(f1, 6)}


def evaluate_image_pair(
    ref_img: np.ndarray,
    approx_img: np.ndarray,
    method: str,
    raw_ref_mag: np.ndarray | None = None,
    raw_approx_mag: np.ndarray | None = None,
) -> dict:
    """Compare display-normalized edge image (and optional raw magnitudes) vs Exact."""
    diff = ref_img.astype(np.float64) - approx_img.astype(np.float64)
    mse = float(np.mean(diff ** 2))
    mae = float(np.mean(np.abs(diff)))
    is_lossless = (mse == 0.0)
    psnr_db = None if is_lossless else round(float(10.0 * np.log10((255.0 ** 2) / mse)), 4)
    ssim_val = round(compute_ssim_safe(ref_img, approx_img), 6)
    max_diff = int(np.abs(ref_img.astype(np.int32) - approx_img.astype(np.int32)).max())
    f1 = compute_edge_f1(ref_img, approx_img)

    raw_max_diff = None
    raw_mae = None
    if raw_ref_mag is not None and raw_approx_mag is not None:
        r_diff = np.abs(raw_ref_mag.astype(np.int64) - raw_approx_mag.astype(np.int64))
        raw_max_diff = int(r_diff.max())
        raw_mae = round(float(r_diff.mean()), 6)

    return {
        "method": method,
        "method_label": get_method_label(method),
        "mae_img": round(mae, 6),
        "mse_img": round(mse, 6),
        "psnr_db": psnr_db,
        "is_lossless": is_lossless,
        "psnr_display": "∞ (Lossless)" if is_lossless else f"{psnr_db:.2f} dB",
        "ssim": ssim_val,
        "max_pixel_diff": max_diff,
        "edge_precision": f1["precision"],
        "edge_recall": f1["recall"],
        "edge_f1": f1["f1"],
        "raw_mag_mae": raw_mae,
        "raw_mag_max_diff": raw_max_diff,
    }
