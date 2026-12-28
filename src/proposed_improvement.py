"""
Module: proposed_improvement.py
================================
Implements the "Proposed Improvement Study" – Step 7 of the pipeline.

This module sweeps the parameter m over a range of valid values for the
Corrected Truncated-Carry Negation (CTCN) method and identifies the best
configuration based on a transparent trade-off between image quality and
estimated hardware complexity.

──────────────────────────────────────────────────────────────────────────────
Hardware Complexity Proxy
──────────────────────────────────────────────────────────────────────────────
We do NOT claim that the following proxy equals actual ASIC area, power or
critical-path delay.  It is a *relative software-level operation count*
intended only to give an ordering between configurations.

For an n-bit CTCN with parameter m:
  • The low m bits require a full carry chain  → cost ∝ m  (adder bits)
  • The high (n−m) bits require only bit-flip  → cost ∝ 0 (XOR gate each)
  • Correction logic: 1 OR-reduction + 1 adder bit  → constant cost ≈ 1

  Relative logic cost = m + 1          (m=0 → 1, m=1 → 2, …, m=n → n+1)
  Normalised to [0, 1] by dividing by (n_bits + 1).

This proxy is documented explicitly in the report.  Hardware teams must
perform proper synthesis and STA with actual technology libraries.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import os

from negation_methods import METHOD_NAMES
from edge_magnitude import compute_edge_magnitude, normalize_magnitude
from evaluation import evaluate_image_quality, evaluate_negation_error


# ---------------------------------------------------------------------------
# Valid m values to test
# ---------------------------------------------------------------------------
DEFAULT_M_VALUES = [0, 1, 2, 3, 4, 5]


# ===========================================================================
# Core sweep function
# ===========================================================================

def sweep_m_values(
    Gx: np.ndarray,
    Gy: np.ndarray,
    edge_exact: np.ndarray,
    methods: list[str] | None = None,
    m_values: list[int] | None = None,
    n_bits: int = 11,
    norm_mode: str = "normalize",
    global_max: int | None = None,
) -> pd.DataFrame:
    """
    Sweep over *m_values* for specified approximate methods and collect metrics.

    Parameters
    ----------
    Gx, Gy     : np.ndarray, dtype=int32  (Sobel gradients)
    edge_exact : np.ndarray, dtype=uint8  (exact-negation edge image, reference)
    methods    : list of method strings to sweep
                 Default: ['ones_cpl', 'tcn', 'ctcn']
    m_values   : list of int m values to test (default [0,1,2,3,4,5])
    n_bits     : int   word width
    norm_mode  : str   normalisation mode for edge images
    global_max : int or None  shared normalisation denominator

    Returns
    -------
    pd.DataFrame with one row per (method, m) combination and columns:
        method, m, mean_abs_error, mse_arith, error_rate, mred,
        mse_img, psnr, ssim, max_pixel_diff, logic_cost_abs, logic_cost_norm
    """
    if methods is None:
        methods = ["ones_cpl", "tcn", "ctcn"]
    if m_values is None:
        m_values = DEFAULT_M_VALUES

    # Combined gradient pool for arithmetic evaluation
    grad_pool = np.concatenate([Gx.ravel(), Gy.ravel()])

    # Determine global_max once if not provided
    if global_max is None:
        # Use the exact magnitude max for consistent normalisation
        M_exact = compute_edge_magnitude(Gx, Gy, "exact", 0, n_bits)
        global_max = int(M_exact.max()) if M_exact.max() > 0 else 1

    rows = []
    for method in methods:
        # One's complement has no parameter m; evaluate once at m=0
        m_list = [0] if method == "ones_cpl" else m_values
        for m in m_list:
            # --- Arithmetic error ---
            arith = evaluate_negation_error(
                grad_pool, method, m, n_bits, negative_only=True
            )

            # --- Edge image quality ---
            M = compute_edge_magnitude(Gx, Gy, method, m, n_bits)
            edge_approx = normalize_magnitude(M, norm_mode, global_max)
            qual = evaluate_image_quality(edge_exact, edge_approx,
                                          method_label=f"{method}(m={m})")

            # --- Hardware complexity proxy ---
            logic_cost_abs, logic_cost_norm = compute_logic_cost(m, n_bits, method=method)

            rows.append({
                "method":          method,
                "method_label":    METHOD_NAMES.get(method, method),
                "m":               m,
                "mean_abs_error":  arith["mean_abs_error"],
                "mse_arith":       arith["mse_arith"],
                "error_rate":      arith["error_rate"],
                "mred":            arith["mred"],
                "mse_img":         qual["mse_img"],
                "psnr":            qual["psnr"],
                "ssim":            qual["ssim"],
                "max_pixel_diff":  qual["max_pixel_diff"],
                "logic_cost_abs":  logic_cost_abs,
                "logic_cost_norm": logic_cost_norm,
            })

    df = pd.DataFrame(rows)
    return df


# ===========================================================================
# Complexity proxy
# ===========================================================================

def compute_logic_cost(
    m: int,
    n_bits: int = 11,
    method: str = "ctcn",
) -> tuple[float, float]:
    """
    Compute the relative logic cost proxy for each negation architecture.

    - ones_cpl : inverter-only, 0 carry bits        -> 0.5
    - tcn(m)   : m-bit carry chain, no correction   -> max(0.5, float(m))
    - ctcn(m)  : m-bit carry chain + correction     -> float(m + 1)

    Returns
    -------
    (logic_cost_abs, logic_cost_norm)
    """
    m_key = method.lower()
    if m_key == "ones_cpl":
        cost_abs = 0.5
    elif m_key == "tcn":
        cost_abs = 0.5 if m == 0 else float(m)
    else:
        cost_abs = float(m + 1)
    cost_norm = cost_abs / (n_bits + 1)
    return cost_abs, cost_norm


# ===========================================================================
# Best-configuration selection
# ===========================================================================

def select_best_ctcn(
    df: pd.DataFrame,
    psnr_threshold: float = 30.0,
    prefer_method: str = "ctcn",
) -> dict:
    """
    Select the best CTCN configuration based on:
        • PSNR ≥ psnr_threshold  (image quality gate)
        • Among qualifying rows: maximise PSNR / logic_cost_abs ratio
          (highest quality per unit hardware cost)

    If no row meets the psnr_threshold, the row with the highest PSNR is
    selected regardless.

    Parameters
    ----------
    df              : pd.DataFrame from sweep_m_values()
    psnr_threshold  : float  minimum acceptable PSNR (dB)
    prefer_method   : str    method to filter ('ctcn')

    Returns
    -------
    dict  best row as dict plus 'selection_reason' key
    """
    sub = df[df["method"] == prefer_method].copy()

    if sub.empty:
        sub = df.copy()

    # Replace inf PSNR with a large finite number for comparison
    sub = sub.copy()
    sub["psnr_finite"] = sub["psnr"].replace(float("inf"), 999.0)
    sub["quality_per_cost"] = sub["psnr_finite"] / sub["logic_cost_abs"].clip(lower=1e-6)

    qualified = sub[sub["psnr_finite"] >= psnr_threshold]

    if not qualified.empty:
        best_row = qualified.loc[qualified["quality_per_cost"].idxmax()]
        reason = (
            f"Highest PSNR/cost ratio ({best_row['quality_per_cost']:.2f}) "
            f"among rows with PSNR ≥ {psnr_threshold} dB"
        )
    else:
        best_row = sub.loc[sub["psnr_finite"].idxmax()]
        reason = (
            f"No row met PSNR ≥ {psnr_threshold} dB; "
            f"selected row with highest PSNR ({best_row['psnr']:.2f} dB)"
        )

    result = best_row.to_dict()
    result["selection_reason"] = reason
    return result


# ===========================================================================
# Plotting
# ===========================================================================

def plot_error_vs_m(
    df: pd.DataFrame,
    output_dir: str,
    metric: str = "mean_abs_error",
    title: str = "Arithmetic Error vs. m",
) -> None:
    """
    Plot real arithmetic error metric vs m for each method.
    One's complement (independent of m) is drawn as a horizontal reference line.
    """
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}
    markers = {"ones_cpl": "s", "tcn": "^", "ctcn": "o"}

    m_vals_all = sorted(df["m"].unique())
    x_min = min(m_vals_all) if m_vals_all else 0
    x_max = max(m_vals_all) if m_vals_all else 5

    for method in df["method"].unique():
        sub = df[df["method"] == method].sort_values("m")
        label = METHOD_NAMES.get(method, method)
        if method == "ones_cpl" and len(sub) == 1:
            val = float(sub[metric].iloc[0])
            ax.hlines(
                val, x_min, x_max,
                colors=colors["ones_cpl"], linestyles="--", linewidth=2,
                label=f"{label} ({val:.4f})",
            )
            ax.scatter([0], [val], color=colors["ones_cpl"], marker="s", s=60, zorder=5)
        else:
            ax.plot(
                sub["m"], sub[metric],
                marker=markers.get(method, "x"),
                color=colors.get(method, "gray"),
                label=label,
                linewidth=2, markersize=7,
            )

    ax.set_xlabel("m (truncated bits)", fontsize=12)
    ax.set_ylabel(_metric_ylabel(metric), fontsize=12)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xticks(m_vals_all)
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(output_dir, f"{metric}_vs_m.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"[proposed_improvement] Saved → '{out_path}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def plot_psnr_vs_m(df: pd.DataFrame, output_dir: str) -> None:
    """Plot real PSNR (dB) vs m, marking lossless (MSE=0, PSNR=∞) explicitly."""
    fig, ax = plt.subplots(figsize=(8, 5))
    colors  = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}
    markers = {"ones_cpl": "s", "tcn": "^", "ctcn": "o"}

    m_vals_all = sorted(df["m"].unique())
    x_min = min(m_vals_all) if m_vals_all else 0
    x_max = max(m_vals_all) if m_vals_all else 5

    finite_vals = df["psnr"][np.isfinite(df["psnr"])]
    has_inf = bool((~np.isfinite(df["psnr"])).any())
    lossless_cap = (float(finite_vals.max()) + 4.0) if len(finite_vals) > 0 else 65.0

    if has_inf:
        ax.axhline(
            lossless_cap, color="#10b981", linestyle=":", linewidth=1.5,
            label="Lossless Ceiling (MSE = 0, PSNR = ∞)",
        )

    for method in df["method"].unique():
        sub = df[df["method"] == method].sort_values("m")
        label = METHOD_NAMES.get(method, method)
        psnr_plot = sub["psnr"].apply(lambda v: lossless_cap if not np.isfinite(v) else float(v))

        if method == "ones_cpl" and len(sub) == 1:
            val = float(psnr_plot.iloc[0])
            val_txt = "∞" if not np.isfinite(sub["psnr"].iloc[0]) else f"{val:.2f} dB"
            ax.hlines(
                val, x_min, x_max,
                colors=colors["ones_cpl"], linestyles="--", linewidth=2,
                label=f"{label} ({val_txt})",
            )
            ax.scatter([0], [val], color=colors["ones_cpl"], marker="s", s=60, zorder=5)
        else:
            ax.plot(
                sub["m"], psnr_plot,
                marker=markers.get(method, "x"),
                color=colors.get(method, "gray"),
                label=label,
                linewidth=2, markersize=7,
            )
            for _, row in sub.iterrows():
                if not np.isfinite(row["psnr"]):
                    ax.annotate("∞", (row["m"], lossless_cap + 0.3),
                                ha="center", fontsize=9, fontweight="bold",
                                color=colors.get(method, "gray"))

    ax.set_xlabel("m (truncated bits)", fontsize=12)
    ax.set_ylabel("PSNR (dB)", fontsize=12)
    ax.set_title("PSNR vs. m (Real Values; ∞ = Lossless)", fontsize=13, fontweight="bold")
    ax.set_xticks(m_vals_all)
    if has_inf:
        ax.set_ylim(top=lossless_cap + 3.0)
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(output_dir, "psnr_vs_m.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"[proposed_improvement] Saved → '{out_path}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def plot_quality_vs_complexity(
    df: pd.DataFrame,
    output_dir: str,
    best_config: dict | None = None,
) -> None:
    """
    Scatter plot of real PSNR (dB) vs estimated logic cost.
    Lossless points (MSE=0, PSNR=∞) are plotted on a clearly labeled ∞ ceiling.
    """
    fig, ax = plt.subplots(figsize=(8, 6))
    colors = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}

    finite_vals = df["psnr"][np.isfinite(df["psnr"])]
    has_inf = bool((~np.isfinite(df["psnr"])).any())
    lossless_cap = (float(finite_vals.max()) + 4.0) if len(finite_vals) > 0 else 65.0

    if has_inf:
        ax.axhline(
            lossless_cap, color="#10b981", linestyle=":", linewidth=1.5,
            label="Lossless (MSE = 0, PSNR = ∞)",
        )

    for method in df["method"].unique():
        sub = df[df["method"] == method]
        psnr_vals = sub["psnr"].apply(lambda v: lossless_cap if not np.isfinite(v) else float(v))
        label = METHOD_NAMES.get(method, method)
        ax.scatter(
            sub["logic_cost_abs"], psnr_vals,
            color=colors.get(method, "gray"),
            label=label, s=90, zorder=5,
        )
        for _, row in sub.iterrows():
            is_inf = not np.isfinite(row["psnr"])
            p = lossless_cap if is_inf else float(row["psnr"])
            tag = f"m={row['m']} (∞)" if (is_inf and method != "ones_cpl") else (
                "ones" if method == "ones_cpl" else f"m={row['m']}"
            )
            ax.annotate(
                tag,
                (row["logic_cost_abs"] + 0.06, p + 0.25),
                fontsize=8, color=colors.get(method, "gray"),
            )

    if best_config:
        p_best = lossless_cap if not np.isfinite(best_config["psnr"]) else float(best_config["psnr"])
        ax.scatter(
            best_config["logic_cost_abs"], p_best,
            color="gold", edgecolor="black", s=220, marker="*", zorder=10,
            label=f'Best: {best_config["method"]}(m={int(best_config["m"])})',
        )

    ax.set_xlabel("Estimated Logic Cost (carry bits / correction proxy)", fontsize=12)
    ax.set_ylabel("PSNR (dB)", fontsize=12)
    ax.set_title("Image Quality vs. Estimated Hardware Cost\n(real PSNR values; proxy cost – not actual ASIC data)",
                 fontsize=12, fontweight="bold")
    if has_inf:
        ax.set_ylim(top=lossless_cap + 3.0)
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(output_dir, "quality_vs_complexity.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"[proposed_improvement] Saved → '{out_path}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


# ===========================================================================
# CSV export
# ===========================================================================

def save_sweep_results(df: pd.DataFrame, output_dir: str) -> str:
    """Save the sweep DataFrame to a CSV file and return the path."""
    path = os.path.join(output_dir, "m_sweep_results.csv")
    df.to_csv(path, index=False, float_format="%.6f")
    print(f"[proposed_improvement] Saved sweep CSV → '{path}'")
    return path


def save_best_config(best: dict, output_dir: str) -> str:
    """Save the best-configuration summary to a CSV file."""
    path = os.path.join(output_dir, "best_configuration.csv")
    pd.DataFrame([best]).to_csv(path, index=False, float_format="%.6f")
    print(f"[proposed_improvement] Saved best config CSV → '{path}'")
    return path


# ===========================================================================
# Private helpers
# ===========================================================================

def _metric_ylabel(metric: str) -> str:
    labels = {
        "mean_abs_error": "Mean Absolute Error",
        "mse_arith":      "Arithmetic MSE",
        "error_rate":     "Error Rate",
        "mred":           "MRED",
    }
    return labels.get(metric, metric)

