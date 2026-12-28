"""
main.py – Image Edge Detection Using Approximate Negation Methods
=================================================================
Phase 1 – Complete Software Implementation

Entry point for the full pipeline:
  1. Load and preprocess input image
  2. Compute Sobel gradients (Gx, Gy)
  3. Apply four negation methods to compute |Gx|, |Gy|
  4. Compute edge magnitudes and normalise to 8-bit
  5. Save and display output edge images
  6. Evaluate arithmetic errors and image quality
  7. Proposed improvement study: sweep m values, select best config
  8. Export all results to CSV files and plots

Usage
-----
  python main.py                          # uses default sample image
  python main.py --image path/to/img.png  # specify image
  python main.py --image path/to/img.png --max_dim 256 --m_tcn 2 --m_ctcn 2

Requirements
------------
  pip install numpy pillow matplotlib pandas opencv-python scikit-image scipy
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time

# Ensure writable matplotlib config directory
if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "matplotlib_cache")

import matplotlib
matplotlib.use("Agg")  # Default to Agg for reliable scripted execution
import numpy as np

# ---------------------------------------------------------------------------
# Make src/ importable when running from project root
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR  = os.path.join(_THIS_DIR, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

# ---------------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------------
from image_input       import process_input_image, get_image_stats
from sobel_gradient    import compute_sobel_gradients, gradient_stats, display_gradients
from negation_methods  import METHOD_NAMES
from edge_magnitude    import compute_all_edge_images, get_magnitude_stats
from evaluation        import evaluate_all_methods
from proposed_improvement import (
    sweep_m_values, select_best_ctcn,
    plot_error_vs_m, plot_psnr_vs_m, plot_quality_vs_complexity,
    save_sweep_results, save_best_config,
    compute_logic_cost,
)
from visualization     import (
    save_edge_images, plot_comparison_grid,
    plot_difference_images, plot_metrics_bar,
)
from results_export    import (
    export_arithmetic_errors, export_image_quality,
    export_summary_table, export_gradient_stats,
    print_negation_verification_table,
)


# ---------------------------------------------------------------------------
# Output directory structure
# ---------------------------------------------------------------------------
_OUTPUT_IMAGES = os.path.join(_THIS_DIR, "output", "images")
_OUTPUT_CSV    = os.path.join(_THIS_DIR, "output", "csv")
_OUTPUT_GRAPHS = os.path.join(_THIS_DIR, "output", "graphs")


def _ensure_dirs():
    for d in (_OUTPUT_IMAGES, _OUTPUT_CSV, _OUTPUT_GRAPHS):
        os.makedirs(d, exist_ok=True)


# ===========================================================================
# Generate or find a sample image
# ===========================================================================

def _get_or_create_sample_image(image_path: str | None) -> str:
    """
    Return the path to an input image.

    If *image_path* is provided and exists, use it.
    Otherwise, create a synthetic test image with clear edges and gradients
    and save it to sample_images/synthetic_test.png.
    """
    if image_path and os.path.isfile(image_path):
        return image_path

    sample_dir = os.path.join(_THIS_DIR, "sample_images")
    os.makedirs(sample_dir, exist_ok=True)

    # Try to find any image in sample_images/
    for fname in os.listdir(sample_dir):
        if fname.lower().endswith((".png", ".jpg", ".jpeg")):
            full = os.path.join(sample_dir, fname)
            print(f"[main] Found sample image: '{full}'")
            return full

    # Create a synthetic grayscale test image with clear edge features
    print("[main] No input image found – generating a synthetic test image …")
    H, W = 256, 256
    img = np.zeros((H, W), dtype=np.uint8)

    # Horizontal gradient band
    img[20:60, :] = np.linspace(0, 255, W, dtype=np.uint8)[np.newaxis, :]
    # Vertical gradient band
    img[:, 20:60] = np.linspace(0, 200, H, dtype=np.uint8)[:, np.newaxis]
    # Bright rectangle (sharp edges)
    img[80:160, 80:180] = 200
    # Diagonal gradient
    for i in range(50):
        img[180 + i, 180 + i] = min(255, i * 5)
    # Circular blob
    cx, cy, r = 200, 50, 30
    yy, xx = np.ogrid[:H, :W]
    circle = (xx - cx) ** 2 + (yy - cy) ** 2 <= r ** 2
    img[circle] = 180
    # Add slight noise for realism
    rng  = np.random.default_rng(42)
    noise = rng.integers(-10, 11, (H, W), dtype=np.int16)
    img   = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    path = os.path.join(sample_dir, "synthetic_test.png")
    from PIL import Image as PILImage
    PILImage.fromarray(img, mode="L").save(path)
    print(f"[main] Synthetic test image saved → '{path}'")
    return path


# ===========================================================================
# Main pipeline
# ===========================================================================

def run_pipeline(
    image_path: str | None = None,
    max_dim: int = 512,
    m_tcn: int = 2,
    m_ctcn: int = 2,
    n_bits: int = 11,
    norm_mode: str = "normalize",
    display: bool = True,
    verify_negation: bool = True,
) -> dict:
    """
    Execute the complete Phase 1 edge-detection pipeline.

    Parameters
    ----------
    image_path  : str or None  path to input image
    max_dim     : int          resize limit
    m_tcn       : int          TCN carry-truncation parameter
    m_ctcn      : int          CTCN carry-truncation parameter
    n_bits      : int          word width for negation arithmetic
    norm_mode   : str          'normalize' or 'clip'
    display     : bool         show interactive matplotlib figures
    verify_negation : bool     print verification table for negation methods

    Returns
    -------
    dict  with keys: 'arith_results', 'quality_results', 'best_config', 'sweep_df'
    """
    t0 = time.time()
    _ensure_dirs()

    print("\n" + "=" * 70)
    print("IMAGE EDGE DETECTION – APPROXIMATE NEGATION METHODS")
    print("Phase 1 Software Implementation")
    print("=" * 70 + "\n")

    # -------------------------------------------------------------------
    # Optional: print negation verification table
    # -------------------------------------------------------------------
    if verify_negation:
        print_negation_verification_table(n_bits=n_bits)

    # -------------------------------------------------------------------
    # Step 1 – Input image
    # -------------------------------------------------------------------
    print("\n[STEP 1] Input Image Processing …")
    image_path = _get_or_create_sample_image(image_path)

    orig_rgb, gray = process_input_image(
        image_path,
        max_dim=max_dim,
        display=display,
        save_path=os.path.join(_OUTPUT_IMAGES, "step1_input.png"),
    )
    img_stats = get_image_stats(gray)
    print(f"         Image stats: {img_stats}")

    # -------------------------------------------------------------------
    # Step 2 – Sobel gradient calculation
    # -------------------------------------------------------------------
    print("\n[STEP 2] Sobel Gradient Calculation …")
    Gx, Gy = compute_sobel_gradients(gray, border_mode="reflect")
    g_stats = gradient_stats(Gx, Gy)
    print(f"         Gx range = [{g_stats['Gx_min']}, {g_stats['Gx_max']}]"
          f"   Gy range = [{g_stats['Gy_min']}, {g_stats['Gy_max']}]")
    print(f"         Negative Gx pixels: {g_stats['negative_Gx_count']}"
          f"   Negative Gy pixels: {g_stats['negative_Gy_count']}")

    if display:
        display_gradients(
            Gx, Gy,
            save_path=os.path.join(_OUTPUT_IMAGES, "step2_gradients.png"),
        )

    export_gradient_stats(g_stats, _OUTPUT_CSV)

    # -------------------------------------------------------------------
    # Step 3–4 – Negation, absolute value, edge magnitude
    # -------------------------------------------------------------------
    print("\n[STEP 3–4] Negation / Absolute Value / Edge Magnitude …")
    m_values_cfg = {"tcn": m_tcn, "ctcn": m_ctcn}

    edge_images = compute_all_edge_images(
        Gx, Gy,
        m_values=m_values_cfg,
        n_bits=n_bits,
        norm_mode=norm_mode,
    )

    for key, edge in edge_images.items():
        stats = get_magnitude_stats(edge, label=key)
        print(f"         [{key:8s}] edge min={stats['min']:3d} max={stats['max']:3d}"
              f" mean={stats['mean']:.1f} nonzero={stats['nonzero_pct']:.1f}%")

    # -------------------------------------------------------------------
    # Step 5 – Output edge images
    # -------------------------------------------------------------------
    print("\n[STEP 5] Saving Output Edge Images …")
    saved_paths = save_edge_images(
        edge_images, _OUTPUT_IMAGES, m_tcn=m_tcn, m_ctcn=m_ctcn
    )

    if display:
        plot_comparison_grid(
            gray, edge_images,
            m_tcn=m_tcn, m_ctcn=m_ctcn,
            save_path=os.path.join(_OUTPUT_IMAGES, "step5_comparison_grid.png"),
        )

    # -------------------------------------------------------------------
    # Step 6 – Performance evaluation
    # -------------------------------------------------------------------
    print("\n[STEP 6] Performance Evaluation …")
    arith_results, quality_results = evaluate_all_methods(
        Gx, Gy, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn, n_bits=n_bits
    )

    # Save CSV results
    export_arithmetic_errors(arith_results, _OUTPUT_CSV)
    export_image_quality(quality_results, _OUTPUT_CSV)
    export_summary_table(arith_results, quality_results, _OUTPUT_CSV)

    # Save plots
    if display:
        plot_metrics_bar(arith_results, quality_results, _OUTPUT_GRAPHS)
        plot_difference_images(
            edge_images["exact"], edge_images,
            save_path=os.path.join(_OUTPUT_IMAGES, "step6_difference_images.png"),
        )

    # -------------------------------------------------------------------
    # Step 7 – Proposed Improvement Study
    # -------------------------------------------------------------------
    print("\n[STEP 7] Proposed Improvement Study – Sweeping m values …")
    m_sweep_values = [0, 1, 2, 3, 4, 5]

    # Determine shared global_max from exact edge image
    from edge_magnitude import compute_edge_magnitude, normalize_magnitude
    M_exact_raw = compute_edge_magnitude(Gx, Gy, "exact", 0, n_bits)
    global_max  = int(M_exact_raw.max()) if M_exact_raw.max() > 0 else 1

    sweep_df = sweep_m_values(
        Gx, Gy,
        edge_exact=edge_images["exact"],
        methods=["ones_cpl", "tcn", "ctcn"],
        m_values=m_sweep_values,
        n_bits=n_bits,
        norm_mode=norm_mode,
        global_max=global_max,
    )

    best_config = select_best_ctcn(sweep_df, psnr_threshold=30.0)
    print(f"\n  Best configuration: method={best_config['method']}"
          f"  m={int(best_config['m'])}"
          f"  PSNR={best_config['psnr']:.2f} dB"
          f"  SSIM={best_config['ssim']:.4f}"
          f"  Logic cost={best_config['logic_cost_abs']:.0f}")
    print(f"  Reason: {best_config['selection_reason']}")

    # Compute and add best edge image
    from edge_magnitude import compute_edge_magnitude as _ceg
    M_best = _ceg(Gx, Gy, best_config["method"], int(best_config["m"]), n_bits)
    edge_images["best"] = normalize_magnitude(M_best, norm_mode, global_max)

    # Redisplay with 'best'
    if display:
        plot_comparison_grid(
            gray, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn,
            save_path=os.path.join(_OUTPUT_IMAGES, "step7_comparison_with_best.png"),
            title="Edge Detection – All Methods + Proposed Best",
        )

    # Sweep plots
    plot_error_vs_m(sweep_df, _OUTPUT_GRAPHS, metric="mean_abs_error",
                    title="Mean Absolute Error vs. m")
    plot_error_vs_m(sweep_df, _OUTPUT_GRAPHS, metric="mred",
                    title="MRED vs. m")
    plot_psnr_vs_m(sweep_df, _OUTPUT_GRAPHS)
    plot_quality_vs_complexity(sweep_df, _OUTPUT_GRAPHS, best_config=best_config)

    # Save CSVs
    save_sweep_results(sweep_df, _OUTPUT_CSV)
    save_best_config(best_config, _OUTPUT_CSV)

    elapsed = time.time() - t0
    print(f"\n{'='*70}")
    print(f"Pipeline completed in {elapsed:.1f} s")
    print(f"Output images → '{_OUTPUT_IMAGES}'")
    print(f"Output CSVs   → '{_OUTPUT_CSV}'")
    print(f"Output graphs → '{_OUTPUT_GRAPHS}'")
    print("=" * 70 + "\n")

    return {
        "arith_results":   arith_results,
        "quality_results": quality_results,
        "best_config":     best_config,
        "sweep_df":        sweep_df,
        "edge_images":     edge_images,
    }


# ===========================================================================
# CLI
# ===========================================================================

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Image Edge Detection Using Approximate Negation Methods – Phase 1",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--image",    type=str, default=None,
                   help="Path to input PNG/JPG image.")
    p.add_argument("--max_dim",  type=int, default=512,
                   help="Resize image if max dimension exceeds this.")
    p.add_argument("--m_tcn",    type=int, default=2,
                   help="Carry-truncation parameter m for TCN.")
    p.add_argument("--m_ctcn",   type=int, default=2,
                   help="Carry-truncation parameter m for CTCN.")
    p.add_argument("--n_bits",   type=int, default=11,
                   help="Word width for negation arithmetic.")
    p.add_argument("--norm",     type=str, default="normalize",
                   choices=["normalize", "clip"],
                   help="Magnitude normalisation mode.")
    p.add_argument("--no_display", action="store_true",
                   help="Suppress interactive matplotlib figures (save only).")
    p.add_argument("--no_verify",  action="store_true",
                   help="Skip negation verification table.")
    return p


if __name__ == "__main__":
    args = _build_parser().parse_args()
    run_pipeline(
        image_path   = args.image,
        max_dim      = args.max_dim,
        m_tcn        = args.m_tcn,
        m_ctcn       = args.m_ctcn,
        n_bits       = args.n_bits,
        norm_mode    = args.norm,
        display      = not args.no_display,
        verify_negation = not args.no_verify,
    )

