"""
Module: evaluation.py
=====================
Performance evaluation of approximate negation methods.

Two levels of evaluation are implemented:

Level A – Arithmetic negation error
    Measures the signed error between the approximate negation result and the
    exact two's-complement result, computed directly on the gradient values.
    This isolates the negation circuit's accuracy from any image-processing
    effects.

Level B – Image quality metrics
    Measures the perceptual and statistical difference between the final edge
    image produced by an approximate method and the reference edge image
    produced by exact negation.  PSNR and SSIM are standard image quality
    metrics.

Metrics computed
----------------
  Arithmetic errors (applied to gradient arrays of negative values only):
    • Mean Absolute Error     (MAE)
    • Mean Squared Error      (MSE)
    • Min / Max error
    • Error rate              (fraction of pixels with non-zero error)
    • Mean Relative Error Displacement (MRED):
        MRED = mean( |error[i]| / |exact[i]| )   for exact[i] ≠ 0
        (zero-reference pixels are excluded; this is documented clearly)

  Image quality (comparing uint8 edge images):
    • MSE    between approx edge image and exact edge image
    • PSNR   = 10 log10(255² / MSE)
    • SSIM   (structural similarity index, via scikit-image if available,
              or manual 11×11 Gaussian-window implementation as fallback)
    • Maximum absolute pixel difference
"""

from __future__ import annotations
import numpy as np
from negation_methods import exact_negation, apply_negation, compute_negation_error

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

    Parameters
    ----------
    gradient_array : np.ndarray, dtype=int32
        Signed Sobel gradient values (Gx or Gy, or combined).
    method : str   approximate negation method name
    m      : int   TCN/CTCN parameter
    n_bits : int   word width
    negative_only : bool
        If True, only evaluate on negative gradient values (the ones that
        are actually passed through the negation circuit in the edge-
        detection pipeline).  Positive values are passed unchanged, so
        their error is always 0.

    Returns
    -------
    dict with keys:
        method, m, n_bits,
        n_samples,              # number of values evaluated
        mean_abs_error,         # MAE
        mse_arith,              # arithmetic MSE (over negation values)
        min_error, max_error,
        error_rate,             # fraction with error ≠ 0
        mred,                   # Mean Relative Error Displacement
        mred_zero_excluded_count # number of zero-reference pixels excluded
    """
    grad = gradient_array.astype(np.int32).ravel()

    if negative_only:
        test_vals = grad[grad < 0]
    else:
        test_vals = grad

    if test_vals.size == 0:
        return _empty_arith_metrics(method, m, n_bits)

    exact_neg = exact_negation(test_vals)       # reference: −x
    approx_result = apply_negation(test_vals, method, m, n_bits)
    errors = approx_result - exact_neg          # signed error

    n = test_vals.size
    mae   = float(np.abs(errors).mean())
    mse_a = float((errors.astype(np.float64) ** 2).mean())
    err_min = int(errors.min())
    err_max = int(errors.max())
    error_rate = float((errors != 0).sum() / n)

    # MRED – exclude zero-reference values (exact_neg == 0 → x was 0)
    nonzero_mask = exact_neg != 0
    zero_excluded = int((~nonzero_mask).sum())
    if nonzero_mask.any():
        rel_errors = np.abs(errors[nonzero_mask].astype(np.float64)) / \
                     np.abs(exact_neg[nonzero_mask].astype(np.float64))
        mred = float(rel_errors.mean())
    else:
        mred = 0.0

    return {
        "method": method,
        "m": m,
        "n_bits": n_bits,
        "n_samples": n,
        "mean_abs_error": mae,
        "mse_arith": mse_a,
        "min_error": err_min,
        "max_error": err_max,
        "error_rate": error_rate,
        "mred": mred,
        "mred_zero_excluded_count": zero_excluded,
    }


def _empty_arith_metrics(method, m, n_bits):
    return {
        "method": method, "m": m, "n_bits": n_bits,
        "n_samples": 0, "mean_abs_error": 0.0, "mse_arith": 0.0,
        "min_error": 0, "max_error": 0, "error_rate": 0.0,
        "mred": 0.0, "mred_zero_excluded_count": 0,
    }


# ===========================================================================
# Level B – Image Quality Metrics
# ===========================================================================

def evaluate_image_quality(
    edge_ref: np.ndarray,
    edge_approx: np.ndarray,
    method_label: str = "",
) -> dict:
    """
    Compare *edge_approx* (uint8) against *edge_ref* (uint8 exact edge image).

    Parameters
    ----------
    edge_ref    : np.ndarray, dtype=uint8  (reference / exact edge image)
    edge_approx : np.ndarray, dtype=uint8  (approximate method edge image)
    method_label: str  (for display in returned dict)

    Returns
    -------
    dict with keys: method, mse_img, psnr, ssim, max_pixel_diff
    """
    ref   = edge_ref.astype(np.float64)
    approx = edge_approx.astype(np.float64)

    mse_img = float(np.mean((ref - approx) ** 2))

    if mse_img == 0:
        psnr = float("inf")
    else:
        psnr = float(10 * np.log10(255.0 ** 2 / mse_img))

    ssim_val = compute_ssim(edge_ref, edge_approx)

    max_diff = int(np.abs(edge_ref.astype(np.int32) - edge_approx.astype(np.int32)).max())

    return {
        "method": method_label,
        "mse_img": mse_img,
        "psnr": psnr,
        "ssim": ssim_val,
        "max_pixel_diff": max_diff,
    }


def evaluate_all_methods(
    Gx: np.ndarray,
    Gy: np.ndarray,
    edge_images: dict[str, np.ndarray],
    m_tcn: int = 2,
    m_ctcn: int = 2,
    n_bits: int = 11,
) -> tuple[list[dict], list[dict]]:
    """
    Run both levels of evaluation for all approximate methods.

    Parameters
    ----------
    Gx, Gy       : signed gradient arrays
    edge_images  : dict returned by edge_magnitude.compute_all_edge_images()
    m_tcn, m_ctcn: m parameters
    n_bits       : word width

    Returns
    -------
    arith_results : list[dict]  arithmetic error metrics per method
    quality_results: list[dict] image quality metrics per method
    """
    # Combined gradient pool for arithmetic evaluation
    grad_pool = np.concatenate([Gx.ravel(), Gy.ravel()])

    arith_configs = [
        ("ones_cpl", 0),
        ("tcn",      m_tcn),
        ("ctcn",     m_ctcn),
    ]

    arith_results = []
    for method, m in arith_configs:
        arith_results.append(
            evaluate_negation_error(grad_pool, method, m, n_bits, negative_only=True)
        )

    # Image quality vs exact reference
    edge_ref = edge_images["exact"]
    quality_results = []
    for method_key in ("ones_cpl", "tcn", "ctcn"):
        from negation_methods import METHOD_NAMES
        label = METHOD_NAMES.get(method_key, method_key)
        quality_results.append(
            evaluate_image_quality(edge_ref, edge_images[method_key], label)
        )

    return arith_results, quality_results


# ===========================================================================
# SSIM implementation
# ===========================================================================

def compute_ssim(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """
    Compute SSIM between two uint8 images.

    Uses scikit-image if available; otherwise falls back to a manual
    11×11 Gaussian window implementation.

    Parameters
    ----------
    img_a, img_b : np.ndarray, dtype=uint8, same shape

    Returns
    -------
    float in [−1, 1]  (1 = identical)
    """
    if _HAS_SKIMAGE:
        return float(_ssim_sk(img_a, img_b, data_range=255))
    else:
        return _manual_ssim(img_a.astype(np.float64), img_b.astype(np.float64))


def _manual_ssim(
    A: np.ndarray,
    B: np.ndarray,
    win_size: int = 11,
    sigma: float = 1.5,
    C1: float = (0.01 * 255) ** 2,
    C2: float = (0.03 * 255) ** 2,
) -> float:
    """
    Manual SSIM with Gaussian window (fallback for environments without skimage).
    """
    kernel = _gaussian_kernel(win_size, sigma)

    def _convolve_gaussian(img):
        from scipy.ndimage import convolve as sp_conv
        try:
            return sp_conv(img, kernel, mode="reflect")
        except Exception:
            return _simple_box_blur(img, win_size)

    mu_a  = _convolve_gaussian(A)
    mu_b  = _convolve_gaussian(B)
    mu_aa = _convolve_gaussian(A * A)
    mu_bb = _convolve_gaussian(B * B)
    mu_ab = _convolve_gaussian(A * B)

    sigma_a2 = mu_aa - mu_a ** 2
    sigma_b2 = mu_bb - mu_b ** 2
    sigma_ab = mu_ab - mu_a * mu_b

    numerator   = (2 * mu_a * mu_b + C1) * (2 * sigma_ab + C2)
    denominator = (mu_a ** 2 + mu_b ** 2 + C1) * (sigma_a2 + sigma_b2 + C2)

    ssim_map = numerator / (denominator + 1e-10)
    return float(ssim_map.mean())


def _gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    """Create a 2-D Gaussian kernel of given size and sigma, normalised to sum 1."""
    ax = np.arange(size) - size // 2
    gx, gy = np.meshgrid(ax, ax)
    kernel = np.exp(-(gx ** 2 + gy ** 2) / (2.0 * sigma ** 2))
    return kernel / kernel.sum()


def _simple_box_blur(img: np.ndarray, size: int) -> np.ndarray:
    """Fallback box blur when scipy is unavailable."""
    pad = size // 2
    padded = np.pad(img, pad, mode="reflect")
    H, W = img.shape
    out = np.zeros_like(img)
    for i in range(H):
        for j in range(W):
            out[i, j] = padded[i:i+size, j:j+size].mean()
    return out

