"""
Module: sobel_gradient.py
=========================
Sobel horizontal (Gx) and vertical (Gy) gradient computation.

Kernel definitions (standard 3×3 Sobel)
----------------------------------------
        [-1  0  1]              [-1 -2 -1]
  Gx =  [-2  0  2]      Gy =   [ 0  0  0]
        [-1  0  1]              [ 1  2  1]

For 8-bit input pixels (range 0–255) the Sobel gradient can reach:
  |Gx_max| = 4 × 255 = 1020  →  signed range ≈ [−1020, +1020]
  |Gy_max| = 4 × 255 = 1020

An 11-bit signed representation covers [−1024, +1023] which is sufficient.
We store gradients as int32 to avoid overflow during intermediate arithmetic.

No OpenCV is used here – pure NumPy convolution via scipy or manual sliding
window, depending on what is available.  The manual implementation is always
present as a fallback so the module works without scipy.
"""

import numpy as np

try:
    from scipy.ndimage import convolve as _sp_convolve
    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False


# ---------------------------------------------------------------------------
# Kernel definitions – exactly as in the standard Sobel operator
# ---------------------------------------------------------------------------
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

# Gradient value limits for 8-bit input
GRADIENT_MIN = -1020
GRADIENT_MAX = +1020
BITS_REQUIRED = 11      # 2^10 = 1024 > 1020  → 11-bit signed covers the range


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_sobel_gradients(
    gray: np.ndarray,
    border_mode: str = "reflect",
) -> tuple[np.ndarray, np.ndarray]:
    """
    Compute signed Sobel gradients Gx and Gy for an 8-bit grayscale image.

    The image is padded with 'reflect' (mirror) boundary conditions before
    convolution so edge pixels are handled correctly.

    Parameters
    ----------
    gray : np.ndarray, shape (H, W), dtype=uint8
        Input 8-bit grayscale image.  Pixel values in [0, 255].
    border_mode : str
        Padding mode.  'reflect' (default) or 'constant' (zero-pad).

    Returns
    -------
    Gx : np.ndarray, shape (H, W), dtype=int32
        Horizontal gradient.  Range ≈ [−1020, +1020].
    Gy : np.ndarray, shape (H, W), dtype=int32
        Vertical gradient.    Range ≈ [−1020, +1020].

    Notes
    -----
    * Input is first cast to int32 to prevent uint8 overflow during
      kernel arithmetic.
    * The manual fallback uses explicit padding + einsum to replicate
      the same result as scipy's convolve.
    """
    if gray.ndim != 2:
        raise ValueError(
            f"Expected 2-D grayscale array, got shape {gray.shape}."
        )
    if gray.dtype != np.uint8:
        gray = gray.astype(np.uint8)

    img_int = gray.astype(np.int32)   # cast once, reuse for both kernels

    if _HAS_SCIPY:
        Gx = _sp_convolve(img_int, GX_KERNEL, mode=border_mode)
        Gy = _sp_convolve(img_int, GY_KERNEL, mode=border_mode)
    else:
        Gx = _manual_convolve(img_int, GX_KERNEL, border_mode)
        Gy = _manual_convolve(img_int, GY_KERNEL, border_mode)

    return Gx.astype(np.int32), Gy.astype(np.int32)


def gradient_stats(Gx: np.ndarray, Gy: np.ndarray) -> dict:
    """
    Return basic statistics about the computed gradients.

    Parameters
    ----------
    Gx, Gy : np.ndarray, dtype=int32

    Returns
    -------
    dict with keys for Gx and Gy statistics.
    """
    return {
        "Gx_min": int(Gx.min()), "Gx_max": int(Gx.max()),
        "Gx_mean": float(Gx.mean()), "Gx_std": float(Gx.std()),
        "Gy_min": int(Gy.min()), "Gy_max": int(Gy.max()),
        "Gy_mean": float(Gy.mean()), "Gy_std": float(Gy.std()),
        "negative_Gx_count": int((Gx < 0).sum()),
        "negative_Gy_count": int((Gy < 0).sum()),
    }


def clip_to_n_bits_signed(arr: np.ndarray, n_bits: int = 11) -> np.ndarray:
    """
    Clip an int32 array to the range representable by an n-bit signed integer.

    For n=11: range is [−1024, +1023].

    This emulates what a hardware datapath of width *n_bits* would do if
    overflow occurred (saturating clip, not wrapping).

    Parameters
    ----------
    arr : np.ndarray, dtype=int32
    n_bits : int

    Returns
    -------
    np.ndarray, dtype=int32  clipped to [−2^(n-1), 2^(n-1)−1]
    """
    low  = -(1 << (n_bits - 1))
    high =  (1 << (n_bits - 1)) - 1
    return np.clip(arr, low, high).astype(np.int32)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _manual_convolve(
    img: np.ndarray,
    kernel: np.ndarray,
    border_mode: str = "reflect",
) -> np.ndarray:
    """
    Pure-NumPy 2-D convolution (correlation) of *img* with *kernel*.

    Implements the same reflect padding as scipy.ndimage.convolve so that
    results are identical.  Kernel is flipped (true convolution, not
    correlation) to match scipy's convention.
    """
    kh, kw = kernel.shape
    ph, pw = kh // 2, kw // 2

    if border_mode == "reflect":
        pad_mode = "reflect"
    elif border_mode == "constant":
        pad_mode = "constant"
    else:
        pad_mode = "reflect"

    # scipy.ndimage.convolve does *convolution* (flips kernel); replicate that
    k_flipped = np.flip(kernel)

    padded = np.pad(img, ((ph, ph), (pw, pw)), mode=pad_mode)
    H, W = img.shape
    out = np.zeros_like(img, dtype=np.int64)

    for i in range(H):
        for j in range(W):
            patch = padded[i: i + kh, j: j + kw]
            out[i, j] = np.sum(patch * k_flipped)

    return out.astype(np.int32)


# ---------------------------------------------------------------------------
# Convenience – display gradients
# ---------------------------------------------------------------------------

def display_gradients(
    Gx: np.ndarray,
    Gy: np.ndarray,
    save_path: str | None = None,
) -> None:
    """
    Visualise Gx and Gy as heat-maps (signed, centred at zero).

    Parameters
    ----------
    Gx, Gy : np.ndarray, dtype=int32
    save_path : str or None
    """
    import matplotlib
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    for ax, G, title in zip(axes, [Gx, Gy], ["Gx (Horizontal)", "Gy (Vertical)"]):
        vabs = max(abs(G.min()), abs(G.max()), 1)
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

