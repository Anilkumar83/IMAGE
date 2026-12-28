"""
main.py – Image Edge Detection Using Approximate Negation Methods
=================================================================
Phase 1 – Python Research Engine, Mathematical Verification & Hardware-Ready Reference

Usage
-----
  python main.py                          # uses default sample image
  python main.py --image path/to/img.png  # specify image
  python main.py --benchmark              # run full benchmark suite across sample_images/
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time

if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.join(_THIS_DIR, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from image_input import process_input_image_with_metadata, get_image_stats
from sobel_gradient import (
    compute_sobel_gradients,
    gradient_stats,
    display_gradients,
    verify_gradient_range,
)
from negation_methods import METHOD_NAMES
from edge_magnitude import (
    compute_all_edge_images,
    compute_edge_magnitude,
    get_magnitude_stats,
    normalize_magnitude,
    validate_magnitude_overflow,
)
from evaluation import evaluate_all_methods, measure_execution_performance
from proposed_improvement import (
    get_valid_m_values,
    sweep_m_values,
    select_best_ctcn,
    plot_error_vs_m,
    plot_psnr_vs_m,
    plot_ssim_vs_m,
    plot_quality_vs_complexity,
    plot_pareto_frontier,
    save_sweep_results,
    save_best_config,
)
from visualization import (
    save_edge_images,
    plot_comparison_grid,
    plot_difference_images,
    plot_metrics_bar,
)
from results_export import (
    export_arithmetic_errors,
    export_image_quality,
    export_summary_table,
    export_gradient_stats,
    print_negation_verification_table,
)
from hardware_export import export_hardware_reference
from hardware_validation import (
    validate_hardware_reference_package,
    format_hardware_verification_report,
)
from experiment_manager import save_experiment_record
from benchmark_suite import run_benchmark_suite


_OUTPUT_IMAGES = os.path.join(_THIS_DIR, "output", "images")
_OUTPUT_CSV = os.path.join(_THIS_DIR, "output", "csv")
_OUTPUT_GRAPHS = os.path.join(_THIS_DIR, "output", "graphs")
_OUTPUT_EXPERIMENTS = os.path.join(_THIS_DIR, "output", "experiments")
_OUTPUT_HW_REF = os.path.join(_THIS_DIR, "output", "hardware_reference")
_SAMPLE_DIR = os.path.join(_THIS_DIR, "sample_images")


def _ensure_dirs() -> None:
    for d in (_OUTPUT_IMAGES, _OUTPUT_CSV, _OUTPUT_GRAPHS, _OUTPUT_EXPERIMENTS, _OUTPUT_HW_REF):
        os.makedirs(d, exist_ok=True)


def _get_or_create_sample_image(image_path: str | None) -> str:
    if image_path and os.path.isfile(image_path):
        return image_path
    os.makedirs(_SAMPLE_DIR, exist_ok=True)
    preferred = os.path.join(_SAMPLE_DIR, "benchmark_house.png")
    if os.path.isfile(preferred):
        return preferred
    for fname in sorted(os.listdir(_SAMPLE_DIR)):
        if fname.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tiff")):
            return os.path.join(_SAMPLE_DIR, fname)

    H, W = 256, 256
    img = np.zeros((H, W), dtype=np.uint8)
    img[20:60, :] = np.linspace(0, 255, W, dtype=np.uint8)[np.newaxis, :]
    img[80:160, 80:180] = 200
    path = os.path.join(_SAMPLE_DIR, "synthetic_test.png")
    from PIL import Image as PILImage
    PILImage.fromarray(img, mode="L").save(path)
    return path


def run_pipeline(
    image_path: str | None = None,
    max_dim: int = 512,
    m_tcn: int = 2,
    m_ctcn: int = 2,
    n_bits: int = 11,
    norm_mode: str = "normalize",
    display: bool = False,
    verify_negation: bool = True,
    run_benchmarks: bool = False,
    seed: int = 42,
) -> dict:
    """Execute the complete Phase 1 research, evaluation, and hardware-export pipeline."""
    t0 = time.perf_counter()
    _ensure_dirs()

    print("\n" + "=" * 70)
    print("APPROXIMATE NEGATION BASED IMAGE EDGE DETECTION")
    print("Phase 1 – Python Research Engine & Hardware Reference Generation")
    print("=" * 70 + "\n")

    if verify_negation:
        print_negation_verification_table(n_bits=n_bits)

    # Step 1 – Input image
    print("[STEP 1] Input Image Processing …")
    image_path = _get_or_create_sample_image(image_path)
    orig_rgb, gray, img_meta = process_input_image_with_metadata(
        image_path,
        max_dim=max_dim,
        display=display,
        save_path=os.path.join(_OUTPUT_IMAGES, "step1_input.png"),
    )
    img_stats = get_image_stats(gray)

    # Step 2 – Sobel gradients (2D correlation matching RTL orientation)
    print("\n[STEP 2] Sobel Gradient Calculation …")
    Gx, Gy = compute_sobel_gradients(gray, border_mode="reflect", use_correlation=True)
    g_stats = gradient_stats(Gx, Gy)
    g_range = verify_gradient_range(Gx, Gy, n_bits=n_bits)
    print(f"         Gx range = [{g_stats['Gx_min']}, {g_stats['Gx_max']}]"
          f"   Gy range = [{g_stats['Gy_min']}, {g_stats['Gy_max']}]"
          f"   within {n_bits}-bit signed = {g_range['within_nbits_signed_range']}")
    display_gradients(Gx, Gy, save_path=os.path.join(_OUTPUT_IMAGES, "step2_gradients.png"))
    export_gradient_stats(g_stats, _OUTPUT_CSV)

    # Step 3–4 – Negation, absolute value, edge magnitude
    print("\n[STEP 3–4] Negation / Absolute Value / Edge Magnitude …")
    edge_images, raw_mags = compute_all_edge_images(
        Gx, Gy,
        m_values={"tcn": m_tcn, "ctcn": m_ctcn},
        n_bits=n_bits,
        norm_mode=norm_mode,
        return_raw=True,
    )
    for key, edge in edge_images.items():
        ov = validate_magnitude_overflow(raw_mags[key])
        stats = get_magnitude_stats(edge, label=key)
        print(f"         [{key:8s}] edge min={stats['min']:3d} max={stats['max']:3d}"
              f" mean={stats['mean']:.1f} 12bit_valid={ov['valid']}")

    # Step 5 – Output edge images
    print("\n[STEP 5] Saving Output Edge Images …")
    save_edge_images(edge_images, _OUTPUT_IMAGES, m_tcn=m_tcn, m_ctcn=m_ctcn)
    plot_comparison_grid(
        gray, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn,
        save_path=os.path.join(_OUTPUT_IMAGES, "step5_comparison_grid.png"),
    )

    # Step 6 – Performance evaluation
    print("\n[STEP 6] Performance Evaluation …")
    arith_results, quality_results = evaluate_all_methods(
        Gx, Gy, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn, n_bits=n_bits
    )
    perf_results = [
        measure_execution_performance(Gx, Gy, meth, m=(m_tcn if meth == "tcn" else m_ctcn if meth == "ctcn" else 0), n_bits=n_bits)
        for meth in ("exact", "ones_cpl", "tcn", "ctcn")
    ]
    export_arithmetic_errors(arith_results, _OUTPUT_CSV)
    export_image_quality(quality_results, _OUTPUT_CSV)
    export_summary_table(arith_results, quality_results, _OUTPUT_CSV)
    plot_metrics_bar(arith_results, quality_results, _OUTPUT_GRAPHS)
    plot_difference_images(
        edge_images["exact"], edge_images,
        save_path=os.path.join(_OUTPUT_IMAGES, "step6_difference_images.png"),
    )

    # Step 7 – Full Parameter Sweep & Pareto Optimization
    print("\n[STEP 7] Parameter Optimization Sweep …")
    m_sweep_values = get_valid_m_values(n_bits=n_bits, include_endpoints=True)
    M_exact_raw = raw_mags["exact"]
    global_max = int(M_exact_raw.max()) if M_exact_raw.max() > 0 else 1

    sweep_df = sweep_m_values(
        Gx, Gy,
        edge_exact=edge_images["exact"],
        methods=["ones_cpl", "tcn", "ctcn"],
        m_values=m_sweep_values,
        n_bits=n_bits,
        norm_mode=norm_mode,
        global_max=global_max,
    )
    best_config = select_best_ctcn(sweep_df, psnr_threshold=30.0, ssim_threshold=0.95)
    print(f"         Best configuration: {best_config['method']} m={int(best_config['m'])}"
          f"  PSNR={best_config['psnr']}  SSIM={best_config['ssim']:.4f}")

    M_best = compute_edge_magnitude(Gx, Gy, best_config["method"], int(best_config["m"]), n_bits)
    edge_images["best"] = normalize_magnitude(M_best, norm_mode, global_max)
    plot_comparison_grid(
        gray, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn,
        save_path=os.path.join(_OUTPUT_IMAGES, "step7_comparison_with_best.png"),
        title="Edge Detection – All Methods + Proposed Best",
    )

    plot_error_vs_m(sweep_df, _OUTPUT_GRAPHS, metric="mean_abs_error", title="Mean Absolute Error vs. m")
    plot_error_vs_m(sweep_df, _OUTPUT_GRAPHS, metric="mred", title="MRED vs. m")
    plot_psnr_vs_m(sweep_df, _OUTPUT_GRAPHS)
    plot_ssim_vs_m(sweep_df, _OUTPUT_GRAPHS)
    plot_quality_vs_complexity(sweep_df, _OUTPUT_GRAPHS, best_config=best_config)
    plot_pareto_frontier(sweep_df, _OUTPUT_GRAPHS, best_config=best_config)
    save_sweep_results(sweep_df, _OUTPUT_CSV)
    save_best_config(best_config, _OUTPUT_CSV)

    # Step 8 – Hardware-Ready Reference Package
    print("\n[STEP 8] Exporting Software-to-Hardware Reference Package …")
    hw_manifest = export_hardware_reference(
        gray=gray,
        Gx=Gx,
        Gy=Gy,
        output_dir=_OUTPUT_HW_REF,
        selected_arch=best_config["method"],
        tcn_m=m_tcn,
        ctcn_m=m_ctcn,
        n_bits=n_bits,
        norm_mode=norm_mode,
        border_policy="reflect",
        seed=seed,
    )
    hw_validation = validate_hardware_reference_package(_OUTPUT_HW_REF)
    print("\n" + format_hardware_verification_report(hw_validation))

    # Step 9 – Optional Cross-Image Benchmark Suite
    benchmark_df, benchmark_agg = (None, None)
    if run_benchmarks:
        print("[STEP 9] Running Cross-Image Benchmark Suite …")
        benchmark_df, benchmark_agg = run_benchmark_suite(
            sample_dir=_SAMPLE_DIR,
            output_csv_dir=_OUTPUT_CSV,
            max_dim=max_dim,
            m_tcn=m_tcn,
            m_ctcn=m_ctcn,
            n_bits=n_bits,
            norm_mode=norm_mode,
        )

    elapsed = time.perf_counter() - t0

    # Step 10 – Experiment Reproducibility Record
    exp_meta = save_experiment_record(
        output_experiments_dir=_OUTPUT_EXPERIMENTS,
        image_metadata=img_meta.to_dict(),
        config={
            "max_dim": max_dim,
            "m_tcn": m_tcn,
            "m_ctcn": m_ctcn,
            "n_bits": n_bits,
            "norm_mode": norm_mode,
            "border_policy": "reflect",
            "use_correlation": True,
        },
        metrics={
            "arith_results": arith_results,
            "quality_results": quality_results,
            "best_config": best_config,
            "software_runtime": perf_results,
            "hardware_validation": hw_validation,
        },
        execution_time_s=elapsed,
        repo_dir=_THIS_DIR,
        seed=seed,
    )

    print(f"\n{'='*70}")
    print(f"Pipeline completed in {elapsed:.2f} s | Experiment ID: {exp_meta['experiment_id']}")
    print(f"{'='*70}\n")

    return {
        "arith_results": arith_results,
        "quality_results": quality_results,
        "best_config": best_config,
        "sweep_df": sweep_df,
        "edge_images": edge_images,
        "hw_manifest": hw_manifest,
        "hw_validation": hw_validation,
        "experiment_metadata": exp_meta,
        "benchmark_df": benchmark_df,
        "benchmark_agg": benchmark_agg,
    }


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Approximate Negation Based Image Edge Detection – Phase 1",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--image", type=str, default=None, help="Path to input PNG/JPG/BMP/TIFF image.")
    p.add_argument("--max_dim", type=int, default=512, help="Resize image if max dimension exceeds this.")
    p.add_argument("--m_tcn", type=int, default=2, help="Carry-truncation parameter m for TCN.")
    p.add_argument("--m_ctcn", type=int, default=2, help="Carry-truncation parameter m for CTCN.")
    p.add_argument("--n_bits", type=int, default=11, help="Word width for negation arithmetic.")
    p.add_argument("--norm", type=str, default="normalize", choices=["normalize", "clip", "shift8"],
                   help="Magnitude normalisation mode.")
    p.add_argument("--benchmark", action="store_true", help="Run benchmark suite across all sample_images/.")
    p.add_argument("--no_display", action="store_true", help="Suppress interactive matplotlib figures.")
    p.add_argument("--no_verify", action="store_true", help="Skip negation verification table.")
    return p


if __name__ == "__main__":
    args = _build_parser().parse_args()
    run_pipeline(
        image_path=args.image,
        max_dim=args.max_dim,
        m_tcn=args.m_tcn,
        m_ctcn=args.m_ctcn,
        n_bits=args.n_bits,
        norm_mode=args.norm,
        display=not args.no_display,
        verify_negation=not args.no_verify,
        run_benchmarks=args.benchmark,
    )
