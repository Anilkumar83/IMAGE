"""
Module: visualization.py
========================
Saves and displays output edge images, comparison grids, and performance plots.

All matplotlib figures are saved to the output/images and output/graphs
directories.  Matplotlib's non-interactive Agg backend is used when a
display is unavailable, so the script can run in headless environments.
"""

from __future__ import annotations
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from PIL import Image

# Use non-interactive backend by default to avoid blocking in scripts
import matplotlib
if "MPLBACKEND" in os.environ:
    matplotlib.use(os.environ["MPLBACKEND"])
else:
    matplotlib.use("Agg")

from negation_methods import METHOD_NAMES


# ---------------------------------------------------------------------------
# Method display configuration
# ---------------------------------------------------------------------------
METHOD_DISPLAY = {
    "exact":    {"label": "Exact (Ref.)",          "color": "#2ecc71"},
    "ones_cpl": {"label": "One's Complement",       "color": "#e74c3c"},
    "tcn":      {"label": "Truncated-Carry (TCN)",  "color": "#e67e22"},
    "ctcn":     {"label": "Corrected TCN (CTCN)",   "color": "#3498db"},
    "best":     {"label": "Proposed (Best m)",      "color": "#9b59b6"},
}


# ===========================================================================
# Save individual edge images
# ===========================================================================

def save_edge_images(
    edge_images: dict[str, np.ndarray],
    output_dir: str,
    m_tcn: int = 2,
    m_ctcn: int = 2,
    suffix: str = "",
) -> dict[str, str]:
    """
    Save each edge image as a PNG file.

    Parameters
    ----------
    edge_images : dict[str → uint8 ndarray]
    output_dir  : str
    m_tcn, m_ctcn : int   parameter values for filename labels
    suffix      : str   optional suffix added to filenames

    Returns
    -------
    dict[str → saved file path]
    """
    name_map = {
        "exact":    "edge_exact_negation",
        "ones_cpl": "edge_ones_complement",
        "tcn":      f"edge_tcn_m{m_tcn}",
        "ctcn":     f"edge_ctcn_m{m_ctcn}",
        "best":     "edge_proposed_best",
    }

    saved_paths = {}
    for key, edge_img in edge_images.items():
        fname = name_map.get(key, f"edge_{key}") + suffix + ".png"
        path  = os.path.join(output_dir, fname)
        pil   = Image.fromarray(edge_img.astype(np.uint8), mode="L")
        pil.save(path)
        saved_paths[key] = path
        print(f"[visualization] Saved edge image → '{path}'")

    return saved_paths


# ===========================================================================
# Comparison grid – all four methods
# ===========================================================================

def plot_comparison_grid(
    original_gray: np.ndarray,
    edge_images: dict[str, np.ndarray],
    m_tcn: int = 2,
    m_ctcn: int = 2,
    save_path: str | None = None,
    title: str = "Edge Detection – All Negation Methods",
) -> None:
    """
    Display a 2×3 grid: original + 5 edge images (exact, ones, tcn, ctcn, best).

    Parameters
    ----------
    original_gray : np.ndarray, dtype=uint8
    edge_images   : dict (may or may not contain 'best')
    m_tcn, m_ctcn : int
    save_path     : str or None
    title         : str
    """
    keys_ordered = ["exact", "ones_cpl", "tcn", "ctcn"]
    if "best" in edge_images:
        keys_ordered.append("best")

    n_panels = 1 + len(keys_ordered)         # original + edge images
    ncols = 3
    nrows = (n_panels + ncols - 1) // ncols  # ceil division

    fig = plt.figure(figsize=(5 * ncols, 4 * nrows))
    gs  = gridspec.GridSpec(nrows, ncols, figure=fig, hspace=0.35, wspace=0.15)

    # Panel 0 – original grayscale
    ax = fig.add_subplot(gs[0])
    ax.imshow(original_gray, cmap="gray", vmin=0, vmax=255)
    ax.set_title("Original\nGrayscale", fontsize=11, fontweight="bold")
    ax.axis("off")

    titles = {
        "exact":    "Exact Sobel\n(Reference)",
        "ones_cpl": "One's Complement",
        "tcn":      f"Truncated-Carry\n(m={m_tcn})",
        "ctcn":     f"Corrected TCN\n(m={m_ctcn})",
        "best":     f"Proposed Best\n(CTCN, best m)",
    }

    for idx, key in enumerate(keys_ordered, start=1):
        row, col = divmod(idx, ncols)
        ax = fig.add_subplot(gs[row, col])
        ax.imshow(edge_images[key], cmap="gray", vmin=0, vmax=255)
        ax.set_title(titles.get(key, key), fontsize=11, fontweight="bold")
        ax.axis("off")

    fig.suptitle(title, fontsize=14, fontweight="bold", y=1.01)

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[visualization] Saved comparison grid → '{save_path}'")

    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


# ===========================================================================
# Difference images
# ===========================================================================

def plot_difference_images(
    edge_exact: np.ndarray,
    edge_images: dict[str, np.ndarray],
    save_path: str | None = None,
) -> None:
    """
    Plot signed difference maps |approx − exact| for each approximate method.

    Parameters
    ----------
    edge_exact  : uint8 reference image
    edge_images : dict (excludes 'exact')
    save_path   : str or None
    """
    methods = [k for k in ("ones_cpl", "tcn", "ctcn") if k in edge_images]
    n = len(methods)
    if n == 0:
        return

    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4))
    if n == 1:
        axes = [axes]

    for ax, key in zip(axes, methods):
        diff = np.abs(
            edge_images[key].astype(np.int32) - edge_exact.astype(np.int32)
        ).astype(np.uint8)
        im = ax.imshow(diff, cmap="hot", vmin=0, vmax=50)
        label = METHOD_DISPLAY.get(key, {}).get("label", key)
        ax.set_title(f"| {label} − Exact |", fontsize=11, fontweight="bold")
        ax.axis("off")
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.suptitle("Pixel-wise Absolute Difference vs. Exact Reference",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[visualization] Saved difference grid → '{save_path}'")

    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


# ===========================================================================
# Bar charts for metrics
# ===========================================================================

def plot_metrics_bar(
    arith_results: list[dict],
    quality_results: list[dict],
    output_dir: str,
) -> None:
    """
    Generate bar charts for arithmetic error metrics and image quality metrics.

    Parameters
    ----------
    arith_results   : list[dict] from evaluation.evaluate_all_methods
    quality_results : list[dict]
    output_dir      : str
    """
    # --- Arithmetic errors ---
    methods  = [r["method"] for r in arith_results]
    labels   = [METHOD_NAMES.get(m, m) for m in methods]
    mae_vals = [r["mean_abs_error"] for r in arith_results]
    mred_vals = [r["mred"] for r in arith_results]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    _bar_chart(axes[0], labels, mae_vals,
               "Mean Absolute Error (Arithmetic)", "MAE",
               colors=["#e74c3c", "#e67e22", "#3498db"])
    _bar_chart(axes[1], labels, mred_vals,
               "Mean Relative Error Displacement (MRED)", "MRED",
               colors=["#e74c3c", "#e67e22", "#3498db"])

    fig.suptitle("Step 6 – Arithmetic Negation Errors", fontsize=13)
    plt.tight_layout()
    out = os.path.join(output_dir, "arithmetic_errors_bar.png")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print(f"[visualization] Saved → '{out}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)

    # --- Image quality ---
    q_labels = [r["method"] for r in quality_results]
    psnr_vals = [
        r["psnr"] if r["psnr"] != float("inf") else 60.0
        for r in quality_results
    ]
    ssim_vals = [r["ssim"] for r in quality_results]
    mse_img   = [r["mse_img"] for r in quality_results]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    _bar_chart(axes[0], q_labels, psnr_vals, "PSNR (dB)", "PSNR (dB)",
               colors=["#e74c3c", "#e67e22", "#3498db"])
    _bar_chart(axes[1], q_labels, ssim_vals, "SSIM", "SSIM",
               colors=["#e74c3c", "#e67e22", "#3498db"])
    _bar_chart(axes[2], q_labels, mse_img, "Image MSE", "MSE",
               colors=["#e74c3c", "#e67e22", "#3498db"])

    fig.suptitle("Step 6 – Image Quality Metrics", fontsize=13)
    plt.tight_layout()
    out = os.path.join(output_dir, "image_quality_bar.png")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print(f"[visualization] Saved → '{out}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def _bar_chart(ax, labels, values, title, ylabel, colors=None):
    if colors is None:
        colors = ["steelblue"] * len(labels)
    bars = ax.bar(labels, values, color=colors, edgecolor="black", linewidth=0.8)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_ylabel(ylabel, fontsize=10)
    ax.tick_params(axis="x", labelsize=8, rotation=10)
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() * 1.01,
            f"{val:.3f}",
            ha="center", va="bottom", fontsize=8,
        )

