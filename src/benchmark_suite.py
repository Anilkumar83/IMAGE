"""
Module: benchmark_suite.py
==========================
Repeatable benchmark runner across sample images in `sample_images/`.
"""

from __future__ import annotations
import os
import time
import numpy as np
import pandas as pd

from image_input import process_input_image_with_metadata
from sobel_gradient import compute_sobel_gradients
from edge_magnitude import compute_all_edge_images, compute_edge_magnitude
from evaluation import evaluate_all_methods
from proposed_improvement import sweep_m_values, select_best_ctcn
from statistical_analysis import summarize_benchmark_metrics


DEFAULT_BENCHMARK_IMAGES = [
    "benchmark_house.png",
    "circuit_pcb.png",
    "reference_workflow.jpg",
    "synthetic_test.png",
    "texture_benchmark.png",
]


def run_benchmark_suite(
    sample_dir: str,
    output_csv_dir: str,
    image_names: list[str] | None = None,
    max_dim: int = 512,
    m_tcn: int = 2,
    m_ctcn: int = 2,
    n_bits: int = 11,
    norm_mode: str = "normalize",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Execute all four negation architectures under identical settings on every
    benchmark image and export `benchmark_summary.csv`.
    """
    os.makedirs(output_csv_dir, exist_ok=True)
    if image_names is None:
        image_names = [
            f for f in DEFAULT_BENCHMARK_IMAGES
            if os.path.isfile(os.path.join(sample_dir, f))
        ]
    if not image_names:
        raise FileNotFoundError(f"No benchmark images found in '{sample_dir}'")

    records = []
    for fname in image_names:
        img_path = os.path.join(sample_dir, fname)
        t0 = time.perf_counter()
        _, gray, meta = process_input_image_with_metadata(img_path, max_dim=max_dim, display=False)
        Gx, Gy = compute_sobel_gradients(gray, border_mode="reflect")
        edge_images = compute_all_edge_images(
            Gx, Gy, m_values={"tcn": m_tcn, "ctcn": m_ctcn}, n_bits=n_bits, norm_mode=norm_mode
        )
        arith_res, qual_res = evaluate_all_methods(
            Gx, Gy, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn, n_bits=n_bits
        )

        M_exact_raw = compute_edge_magnitude(Gx, Gy, "exact", 0, n_bits)
        gmax = int(M_exact_raw.max()) if M_exact_raw.max() > 0 else 1
        sweep_df = sweep_m_values(
            Gx, Gy, edge_exact=edge_images["exact"],
            methods=["ones_cpl", "tcn", "ctcn"],
            n_bits=n_bits, norm_mode=norm_mode, global_max=gmax,
        )
        best_cfg = select_best_ctcn(sweep_df)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        for a, q in zip(arith_res, qual_res):
            records.append({
                "image": fname,
                "height": meta.processed_height,
                "width": meta.processed_width,
                "image_sha256": meta.sha256[:12],
                "method": a["method"],
                "m": a["m"],
                "mae_arith": a["mean_abs_error"],
                "mse_arith": a["mse_arith"],
                "mre": a["mre"],
                "mred": a["mred"],
                "error_rate": a["error_rate"],
                "mse_img": q["mse_img"],
                "psnr": q["psnr"],
                "ssim": q["ssim"],
                "edge_f1": q["edge_f1"],
                "max_pixel_diff": q["max_pixel_diff"],
                "best_ctcn_m": int(best_cfg["m"]),
                "runtime_ms": round(elapsed_ms, 2),
            })

    df = pd.DataFrame(records)
    summary_df = summarize_benchmark_metrics(df)
    out_path = os.path.join(output_csv_dir, "benchmark_summary.csv")
    df.to_csv(out_path, index=False, float_format="%.6f")
    print(f"[benchmark_suite] Saved benchmark summary ({len(df)} rows) → '{out_path}'")
    return df, summary_df
