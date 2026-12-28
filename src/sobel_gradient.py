"""
Module: sobel_gradient.py
=========================
Sobel horizontal (Gx) and vertical (Gy) gradient computation.

Kernel definitions (standard 3×3 Sobel, applied as 2D correlation to match RTL)
------------------------------------------------------------------------------
        [-1  0  1]              [-1 -2 -1]
  Gx =  [-2  0  2]      Gy =   [ 0  0  0]
        [-1  0  1]              [ 1  2  1]

In hardware (`sobel_gx.v` and `sobel_gy.v`):
  gx = (p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)
  gy = (p20 + 2*p21 + p22) - (p00 + 2*p01 + p02)

This is 2D correlation (unflipped kernel), which preserves the exact sign of
gradients relative to the RTL datapath.

For 8-bit input pixels (range 0–255), Sobel gradients lie strictly within
[-1020, +1020], which fits in an 11-bit signed two's-complement representation
[-1024, +1023]. Intermediate arrays use int32 in NumPy for convenience only;
hardware datapaths remain 11-bit signed.
"""

from __future__ import annotations
import numpy as np

try:
    from scipy.ndimage import correlate as _sp_correlate
    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False


GX_KERNEL = np.array(
    [[-1,  0,  1],
     [-2,  0,  2],
     [-1,  0,  1]],
    dtype=np.int32,
)

GY_KERNEL = np.array(
    [[-1, -2, -1],
     [ 0,  0,  0],
     [ 1,  2,  1]],
    dtype=np.int32,
)

GRADIENT_MIN = -1020
GRADIENT_MAX = +1020
BITS_REQUIRED = 11


def compute_sobel_gradients(
    gray: np.ndarray,
    border_mode: str = "reflect",
    use_correlation: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Compute signed Sobel gradients Gx and Gy for an 8-bit grayscale image.

    Parameters
    ----------
    gray : np.ndarray, shape (H, W), dtype=uint8
    border_mode : str
        'reflect' (default) or 'constant' (zero-padded).
    use_correlation : bool
        If True (default), applies unflipped kernels matching RTL `sobel_gx.v`
        and `sobel_gy.v`. If False, flips kernels (strict mathematical convolution).
    """
    if gray.ndim != 2:
        raise ValueError(f"Expected 2-D grayscale array, got shape {gray.shape}.")
    if gray.dtype != np.uint8:
        if gray.min() < 0 or gray.max() > 255:
            raise ValueError("Input grayscale pixels must be in [0, 255].")
        gray = gray.astype(np.uint8)

    img_int = gray.astype(np.int32)
    kx = GX_KERNEL if use_correlation else np.flip(GX_KERNEL)
    ky = GY_KERNEL if use_correlation else np.flip(GY_KERNEL)

    if _HAS_SCIPY:
        Gx = _sp_correlate(img_int, kx, mode=border_mode)
        Gy = _sp_correlate(img_int, ky, mode=border_mode)
    else:
        Gx = _manual_correlate(img_int, kx, border_mode)
        Gy = _manual_correlate(img_int, ky, border_mode)

    return Gx.astype(np.int32), Gy.astype(np.int32)


def verify_gradient_range(Gx: np.ndarray, Gy: np.ndarray, n_bits: int = BITS_REQUIRED) -> dict:
    """Verify Gx and Gy fit within [-1020, +1020] and n_bits signed range."""
    signed_min = -(1 << (n_bits - 1))
    signed_max = (1 << (n_bits - 1)) - 1
    gx_min, gx_max = int(Gx.min()), int(Gx.max())
    gy_min, gy_max = int(Gy.min()), int(Gy.max())
    within_sobel = (
        gx_min >= GRADIENT_MIN and gx_max <= GRADIENT_MAX
        and gy_min >= GRADIENT_MIN and gy_max <= GRADIENT_MAX
    )
    within_nbits = (
        gx_min >= signed_min and gx_max <= signed_max
        and gy_min >= signed_min and gy_max <= signed_max
    )
    return {
        "n_bits": n_bits,
        "signed_min": signed_min,
        "signed_max": signed_max,
        "gx_min": gx_min,
        "gx_max": gx_max,
        "gy_min": gy_min,
        "gy_max": gy_max,
        "within_theoretical_sobel_range": within_sobel,
        "within_nbits_signed_range": within_nbits,
    }


def compute_gradient_histograms(
    Gx: np.ndarray,
    Gy: np.ndarray,
    bins: int = 32,
) -> dict:
    """Compute histogram counts and bin edges for Gx and Gy."""
    hist_x, edges_x = np.histogram(Gx.ravel(), bins=bins, range=(GRADIENT_MIN, GRADIENT_MAX))
    hist_y, edges_y = np.histogram(Gy.ravel(), bins=bins, range=(GRADIENT_MIN, GRADIENT_MAX))
    return {
        "bins": bins,
        "gx_counts": hist_x.tolist(),
        "gx_edges": edges_x.tolist(),
        "gy_counts": hist_y.tolist(),
        "gy_edges": edges_y.tolist(),
    }


def gradient_stats(Gx: np.ndarray, Gy: np.ndarray) -> dict:
    """Return summary statistics about the computed gradients."""
    return {
        "Gx_min": int(Gx.min()), "Gx_max": int(Gx.max()),
        "Gx_mean": float(Gx.mean()), "Gx_std": float(Gx.std()),
        "Gy_min": int(Gy.min()), "Gy_max": int(Gy.max()),
        "Gy_mean": float(Gy.mean()), "Gy_std": float(Gy.std()),
        "negative_Gx_count": int((Gx < 0).sum()),
        "negative_Gy_count": int((Gy < 0).sum()),
        "zero_Gx_count": int((Gx == 0).sum()),
        "zero_Gy_count": int((Gy == 0).sum()),
        "bits_required": BITS_REQUIRED,
    }


def clip_to_n_bits_signed(arr: np.ndarray, n_bits: int = 11) -> np.ndarray:
    """Clip an int32 array to n-bit signed range [-2^(n-1), 2^(n-1)-1]."""
    low = -(1 << (n_bits - 1))
    high = (1 << (n_bits - 1)) - 1
    return np.clip(arr, low, high).astype(np.int32)


def _manual_correlate(
    img: np.ndarray,
    kernel: np.ndarray,
    border_mode: str = "reflect",
) -> np.ndarray:
    """Pure-NumPy vectorized 2-D correlation matching scipy.ndimage.correlate."""
    kh, kw = kernel.shape
    ph, pw = kh // 2, kw // 2
    pad_mode = "constant" if border_mode == "constant" else "reflect"
    padded = np.pad(img, ((ph, ph), (pw, pw)), mode=pad_mode)
    H, W = img.shape
    out = np.zeros((H, W), dtype=np.int64)
    for r in range(kh):
        for c in range(kw):
            w_val = int(kernel[r, c])
            if w_val != 0:
                out += w_val * padded[r:r + H, c:c + W]
    return out.astype(np.int32)


def display_gradients(
    Gx: np.ndarray,
    Gy: np.ndarray,
    save_path: str | None = None,
) -> None:
    """Visualise Gx and Gy as signed heat-maps centred at zero."""
    import matplotlib
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, G, title in zip(axes, [Gx, Gy], ["Gx (Horizontal)", "Gy (Vertical)"]):
        vabs = max(abs(int(G.min())), abs(int(G.max())), 1)
        norm = mcolors.TwoSlopeNorm(vmin=-vabs, vcenter=0, vmax=vabs)
        im = ax.imshow(G, cmap="RdBu_r", norm=norm)
        ax.set_title(
            f"{title}\nrange=[{G.min()}, {G.max()}]",
            fontsize=12,
            fontweight="bold",
        )
        ax.axis("off")
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.suptitle("Step 2 – Sobel Gradient Maps", fontsize=14)
    plt.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[sobel_gradient] Saved gradient figure → '{save_path}'")

    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)
