"""
Module: results_export.py
=========================
Exports all evaluation results to CSV files and prints summary tables.
"""

from __future__ import annotations
import os
import pandas as pd
import numpy as np

from negation_methods import METHOD_NAMES


def export_arithmetic_errors(
    arith_results: list[dict],
    output_dir: str,
) -> str:
    """Save arithmetic error metrics to CSV."""
    df = pd.DataFrame(arith_results)
    path = os.path.join(output_dir, "arithmetic_error_metrics.csv")
    df.to_csv(path, index=False, float_format="%.6f")
    print(f"[results_export] Saved → '{path}'")
    return path


def export_image_quality(
    quality_results: list[dict],
    output_dir: str,
) -> str:
    """Save image quality metrics to CSV."""
    df = pd.DataFrame(quality_results)
    path = os.path.join(output_dir, "image_quality_metrics.csv")
    df.to_csv(path, index=False, float_format="%.6f")
    print(f"[results_export] Saved → '{path}'")
    return path


def export_summary_table(
    arith_results: list[dict],
    quality_results: list[dict],
    output_dir: str,
) -> str:
    """
    Merge arithmetic + quality metrics into one consolidated summary CSV
    and also print a formatted table to stdout.
    """
    arith_df   = pd.DataFrame(arith_results).rename(columns={"method": "method_key"})
    quality_df = pd.DataFrame(quality_results)

    # Build a merged display-friendly table
    rows = []
    for a, q in zip(arith_results, quality_results):
        method_key = a["method"]
        rows.append({
            "Method":           METHOD_NAMES.get(method_key, method_key),
            "m":                a.get("m", "—"),
            "MAE (arith)":      f"{a['mean_abs_error']:.4f}",
            "MRED":             f"{a['mred']:.4f}",
            "Error Rate":       f"{a['error_rate']:.4f}",
            "MSE (image)":      f"{q['mse_img']:.4f}",
            "PSNR (dB)":        f"{q['psnr']:.2f}" if q['psnr'] != float('inf') else "∞",
            "SSIM":             f"{q['ssim']:.4f}",
            "Max Pixel Diff":   q["max_pixel_diff"],
        })

    summary_df = pd.DataFrame(rows)
    path = os.path.join(output_dir, "summary_results.csv")
    summary_df.to_csv(path, index=False)
    print(f"[results_export] Saved summary → '{path}'")

    # Pretty-print to console
    print("\n" + "=" * 90)
    print("PERFORMANCE EVALUATION SUMMARY")
    print("=" * 90)
    print(summary_df.to_string(index=False))
    print("=" * 90 + "\n")

    return path


def export_gradient_stats(stats: dict, output_dir: str) -> str:
    """Save gradient statistics to CSV."""
    df = pd.DataFrame([stats])
    path = os.path.join(output_dir, "gradient_statistics.csv")
    df.to_csv(path, index=False, float_format="%.4f")
    print(f"[results_export] Saved gradient stats → '{path}'")
    return path


def print_negation_verification_table(
    n_bits: int = 11,
    test_values: list[int] | None = None,
) -> None:
    """
    Print a table showing all four negation methods on representative values.
    Used for quick verification during development.

    Parameters
    ----------
    n_bits      : int
    test_values : list[int]  values to test (must fit in n_bits signed)
    """
    from negation_methods import (
        exact_negation, ones_complement_negation,
        truncated_carry_negation, corrected_truncated_carry_negation,
    )

    if test_values is None:
        # Cover key boundary cases
        half = 1 << (n_bits - 1)
        test_values = [0, 1, -1, 2, -2, 15, -15, 127, -127, 255, -255,
                       512, -512, half - 1, -half]

    test_arr = np.array(test_values, dtype=np.int32)
    m = 2    # representative m value

    print("\n" + "=" * 100)
    print(f"NEGATION METHOD VERIFICATION  (n_bits={n_bits}, m={m})")
    print("=" * 100)
    hdr = f"{'x':>8}  {'Exact(-x)':>12}  {'Ones(~x)':>12}  {'TCN':>12}  {'CTCN':>12}  {'Err_1s':>8}  {'Err_TCN':>8}  {'Err_CTCN':>8}"
    print(hdr)
    print("-" * 100)

    exact  = exact_negation(test_arr)
    ones   = ones_complement_negation(test_arr, n_bits)
    tcn    = truncated_carry_negation(test_arr, m, n_bits)
    ctcn   = corrected_truncated_carry_negation(test_arr, m, n_bits)

    for i, x in enumerate(test_values):
        e  = int(exact[i])
        o  = int(ones[i])
        t  = int(tcn[i])
        c  = int(ctcn[i])
        print(
            f"{x:>8}  {e:>12}  {o:>12}  {t:>12}  {c:>12}"
            f"  {o-e:>8}  {t-e:>8}  {c-e:>8}"
        )

    print("=" * 100 + "\n")

