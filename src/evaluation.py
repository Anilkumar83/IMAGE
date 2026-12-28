"""
Module: evaluation.py
=====================
Performance evaluation of approximate negation methods:
  Level A – Arithmetic negation error (MAE, MSE, min/max, MRE, MRED, error rate, mismatch count)
  Level B – Image quality metrics (MSE, MAE, PSNR, SSIM, max diff, edge preservation)
  Level C – Python computational runtime / throughput benchmarking (distinct from RTL latency)
"""

from __future__ import annotations
import platform
import time
import numpy as np
from negation_methods import METHOD_NAMES, exact_negation, apply_negation

try:
    from skimage.metrics import structural_similarity as _ssim_sk
    _HAS_SKIMAGE = True
except ImportError:
    _HAS_SKIMAGE = False


# ===========================================================================
# Level A – Arithmetic Negation Error
# ===========================================================================

def evaluate_negation_error(
    gradient_array: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
    negative_only: bool = True,
) -> dict:
    """
    Evaluate arithmetic negation error of *method* vs exact negation.
    Explicitly reports zero-reference samples excluded from MRE/MRED.
    """
    grad = np.asarray(gradient_array, dtype=np.int32).ravel()
    test_vals = grad[grad < 0] if negative_only else grad

    if test_vals.size == 0:
        return _empty_arith_metrics(method, m, n_bits)

    exact_neg = exact_negation(test_vals, n_bits=n_bits)
    approx_result = apply_negation(test_vals, method, m, n_bits)
    errors = approx_result.astype(np.int64) - exact_neg.astype(np.int64)

    n = int(test_vals.size)
    mae = float(np.abs(errors).mean())
    mse_a = float((errors.astype(np.float64) ** 2).mean())
    err_min = int(errors.min())
    err_max = int(errors.max())
    max_abs_err = int(np.abs(errors).max())
    mismatch_count = int((errors != 0).sum())
    error_rate = float(mismatch_count / n)

    # Relative metrics exclude exact_neg == 0 to avoid division by zero
    nonzero_mask = exact_neg != 0
    zero_excluded = int((~nonzero_mask).sum())
    if nonzero_mask.any():
        denom = np.abs(exact_neg[nonzero_mask].astype(np.float64))
        mre = float((errors[nonzero_mask].astype(np.float64) / denom).mean())
        mred = float((np.abs(errors[nonzero_mask].astype(np.float64)) / denom).mean())
    else:
        mre = 0.0
        mred = 0.0

    return {
        "method": method,
        "m": m,
        "n_bits": n_bits,
        "n_samples": n,
        "mean_abs_error": mae,
        "mse_arith": mse_a,
        "max_abs_error": max_abs_err,
        "min_error": err_min,
        "max_error": err_max,
        "exact_mismatch_count": mismatch_count,
        "error_rate": error_rate,
        "mre": mre,
        "mred": mred,
        "mred_zero_excluded_count": zero_excluded,
    }


def _empty_arith_metrics(method: str, m: int, n_bits: int) -> dict:
    return {
        "method": method, "m": m, "n_bits": n_bits,
        "n_samples": 0, "mean_abs_error": 0.0, "mse_arith": 0.0,
        "max_abs_error": 0, "min_error": 0, "max_error": 0,
        "exact_mismatch_count": 0, "error_rate": 0.0,
        "mre": 0.0, "mred": 0.0, "mred_zero_excluded_count": 0,
    }


# ===========================================================================
# Level B – Image Quality Metrics
# ===========================================================================

def compute_edge_preservation(
    edge_ref: np.ndarray,
    edge_approx: np.ndarray,
    threshold: int = 30,
) -> dict:
    """
    Measure edge-pixel preservation (precision, recall, F1) at a fixed threshold.
    """
    ref_bin = edge_ref >= threshold
    app_bin = edge_approx >= threshold
    tp = int(np.logical_and(ref_bin, app_bin).sum())
    fp = int(np.logical_and(~ref_bin, app_bin).sum())
    fn = int(np.logical_and(ref_bin, ~app_bin).sum())
    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 1.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 1.0
    f1 = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "edge_precision": precision,
        "edge_recall": recall,
        "edge_f1": f1,
    }


def evaluate_image_quality(
    edge_ref: np.ndarray,
    edge_approx: np.ndarray,
    method_label: str = "",
) -> dict:
    """Compare *edge_approx* (uint8) against *edge_ref* (uint8 exact edge image)."""
    ref = edge_ref.astype(np.float64)
    approx = edge_approx.astype(np.float64)

    diff = ref - approx
    mse_img = float(np.mean(diff ** 2))
    mae_img = float(np.mean(np.abs(diff)))

    if mse_img == 0.0:
        psnr = float("inf")
    else:
        psnr = float(10.0 * np.log10((255.0 ** 2) / mse_img))

    ssim_val = compute_ssim(edge_ref, edge_approx)
    max_diff = int(np.abs(edge_ref.astype(np.int32) - edge_approx.astype(np.int32)).max())
    ep = compute_edge_preservation(edge_ref, edge_approx)

    return {
        "method": method_label,
        "mse_img": mse_img,
        "mae_img": mae_img,
        "psnr": psnr,
        "ssim": ssim_val,
        "max_pixel_diff": max_diff,
        "edge_f1": ep["edge_f1"],
        "edge_precision": ep["edge_precision"],
        "edge_recall": ep["edge_recall"],
    }


def evaluate_all_methods(
    Gx: np.ndarray,
    Gy: np.ndarray,
    edge_images: dict[str, np.ndarray],
    m_tcn: int = 2,
    m_ctcn: int = 2,
    n_bits: int = 11,
) -> tuple[list[dict], list[dict]]:
    """Run arithmetic and image-quality evaluation for all approximate methods."""
    grad_pool = np.concatenate([Gx.ravel(), Gy.ravel()])
    arith_configs = [
        ("ones_cpl", 0),
        ("tcn",      m_tcn),
        ("ctcn",     m_ctcn),
    ]

    arith_results = [
        evaluate_negation_error(grad_pool, method, m, n_bits, negative_only=True)
        for method, m in arith_configs
    ]

    edge_ref = edge_images["exact"]
    quality_results = []
    for method_key in ("ones_cpl", "tcn", "ctcn"):
        label = METHOD_NAMES.get(method_key, method_key)
        quality_results.append(
            evaluate_image_quality(edge_ref, edge_images[method_key], label)
        )

    return arith_results, quality_results


# ===========================================================================
# Level C – Software Execution Performance (not hardware latency)
# ===========================================================================

def measure_execution_performance(
    Gx: np.ndarray,
    Gy: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = 11,
    repeats: int = 5,
    warmup: int = 1,
) -> dict:
    """
    Measure Python/NumPy software execution time and pixel throughput.
    Note: Software runtime is NOT hardware propagation delay or latency.
    """
    from edge_magnitude import compute_edge_magnitude

    for _ in range(warmup):
        _ = compute_edge_magnitude(Gx, Gy, method, m, n_bits)

    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        _ = compute_edge_magnitude(Gx, Gy, method, m, n_bits)
        times.append(time.perf_counter() - t0)

    mean_s = float(np.mean(times))
    n_pixels = int(Gx.size)
    mpix_per_s = float((n_pixels / 1e6) / mean_s) if mean_s > 0 else 0.0
    return {
        "method": method,
        "m": m,
        "repeats": repeats,
        "mean_time_ms": mean_s * 1000.0,
        "min_time_ms": float(np.min(times)) * 1000.0,
        "throughput_mpix_s": mpix_per_s,
        "python_version": platform.python_version(),
    }


# ===========================================================================
# SSIM implementation (safe for small and constant images)
# ===========================================================================

def compute_ssim(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """Compute SSIM between two uint8 images, safe for small or constant images."""
    if img_a.shape != img_b.shape:
        raise ValueError(f"SSIM shape mismatch: {img_a.shape} vs {img_b.shape}")
    if np.array_equal(img_a, img_b):
        return 1.0

    min_side = min(img_a.shape[:2])
    if min_side < 3:
        return 1.0 if np.array_equal(img_a, img_b) else 0.0

    win_size = min(11, min_side if min_side % 2 == 1 else min_side - 1)
    win_size = max(3, win_size)

    if _HAS_SKIMAGE:
        return float(_ssim_sk(img_a, img_b, data_range=255, win_size=win_size))
    return _manual_ssim(img_a.astype(np.float64), img_b.astype(np.float64), win_size=win_size)


def _manual_ssim(
    A: np.ndarray,
    B: np.ndarray,
    win_size: int = 11,
    sigma: float = 1.5,
    C1: float = (0.01 * 255) ** 2,
    C2: float = (0.03 * 255) ** 2,
) -> float:
    kernel = _gaussian_kernel(win_size, sigma)

    def _convolve_gaussian(img):
        try:
            from scipy.ndimage import convolve as sp_conv
            return sp_conv(img, kernel, mode="reflect")
        except Exception:
            return _simple_box_blur(img, win_size)

    mu_a = _convolve_gaussian(A)
    mu_b = _convolve_gaussian(B)
    mu_aa = _convolve_gaussian(A * A)
    mu_bb = _convolve_gaussian(B * B)
    mu_ab = _convolve_gaussian(A * B)

    sigma_a2 = np.maximum(mu_aa - mu_a ** 2, 0.0)
    sigma_b2 = np.maximum(mu_bb - mu_b ** 2, 0.0)
    sigma_ab = mu_ab - mu_a * mu_b

    numerator = (2 * mu_a * mu_b + C1) * (2 * sigma_ab + C2)
    denominator = (mu_a ** 2 + mu_b ** 2 + C1) * (sigma_a2 + sigma_b2 + C2)
    return float((numerator / (denominator + 1e-10)).mean())


def _gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    ax = np.arange(size) - size // 2
    gx, gy = np.meshgrid(ax, ax)
    kernel = np.exp(-(gx ** 2 + gy ** 2) / (2.0 * sigma ** 2))
    return kernel / kernel.sum()


def _simple_box_blur(img: np.ndarray, size: int) -> np.ndarray:
    pad = size // 2
    padded = np.pad(img, pad, mode="reflect")
    H, W = img.shape
    out = np.zeros_like(img)
    for i in range(H):
        for j in range(W):
            out[i, j] = padded[i:i + size, j:j + size].mean()
    return out
