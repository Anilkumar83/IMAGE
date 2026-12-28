"""
Module: statistical_analysis.py
===============================
Cross-image statistical aggregation for benchmark results.
"""

from __future__ import annotations
import numpy as np
import pandas as pd


def summarize_benchmark_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate numeric metrics per negation method across all benchmark images.
    Handles infinite PSNR values without fabricating numeric substitutes.
    """
    if df.empty:
        return pd.DataFrame()

    rows = []
    for method, grp in df.groupby("method", sort=False):
        psnr_vals = grp["psnr"].to_numpy(dtype=np.float64)
        finite_psnr = psnr_vals[np.isfinite(psnr_vals)]
        inf_count = int((~np.isfinite(psnr_vals)).sum())

        rows.append({
            "method": method,
            "n_images": int(len(grp)),
            "mae_arith_mean": float(grp["mae_arith"].mean()),
            "mae_arith_std": float(grp["mae_arith"].std(ddof=0)),
            "mred_mean": float(grp["mred"].mean()),
            "ssim_mean": float(grp["ssim"].mean()),
            "ssim_min": float(grp["ssim"].min()),
            "psnr_finite_mean": float(finite_psnr.mean()) if len(finite_psnr) > 0 else float("inf"),
            "psnr_lossless_count": inf_count,
            "mean_runtime_ms": float(grp["runtime_ms"].mean()),
        })
    return pd.DataFrame(rows)
