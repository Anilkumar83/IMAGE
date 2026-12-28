"""
Module: proposed_improvement.py
================================
Parameter-sweep optimization and Pareto-front analysis (Step 8).

Sweeps all valid intermediate m values (m = 1..n_bits-1, i.e. 1..10 for 11-bit)
plus endpoints (m = 0, m = n_bits) when requested.
Explicitly separates algorithmic complexity proxy from actual synthesized
hardware area (which can only come from Vivado / ASIC synthesis).
"""

from __future__ import annotations
import os
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

from negation_methods import METHOD_NAMES
from edge_magnitude import compute_edge_magnitude, normalize_magnitude
from evaluation import evaluate_image_quality, evaluate_negation_error


DEFAULT_M_VALUES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


def get_valid_m_values(n_bits: int = 11, include_endpoints: bool = True) -> list[int]:
    """Return valid m values for *n_bits* (1..n_bits-1, optionally with 0 and n_bits)."""
    mids = list(range(1, n_bits))
    if include_endpoints:
        return [0] + mids + [n_bits]
    return mids


def compute_logic_cost(
    m: int,
    n_bits: int = 11,
    method: str = "ctcn",
) -> tuple[float, float]:
    """
    Relative algorithmic complexity proxy (NOT actual ASIC/FPGA area):
      - exact    : full n_bits ripple-carry  -> float(n_bits)
      - ones_cpl : inverter-only, 0 carry    -> 0.5
      - tcn(m)   : m-bit carry chain         -> 0.5 if m == 0 else float(m)
      - ctcn(m)  : m-bit carry + correction  -> float(m + 1) (or float(n_bits) when m == n_bits)
    """
    m_key = method.lower()
    if m_key == "exact":
        cost_abs = float(n_bits)
    elif m_key == "ones_cpl":
        cost_abs = 0.5
    elif m_key == "tcn":
        cost_abs = 0.5 if m == 0 else float(m)
    else:
        if m == 0:
            cost_abs = 0.5
        elif m >= n_bits:
            cost_abs = float(n_bits)
        else:
            cost_abs = float(m + 1)
    cost_norm = cost_abs / (n_bits + 1)
    return cost_abs, cost_norm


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
    """Sweep over *m_values* for specified methods and collect all metrics."""
    if methods is None:
        methods = ["ones_cpl", "tcn", "ctcn"]
    if m_values is None:
        m_values = get_valid_m_values(n_bits=n_bits, include_endpoints=True)

    grad_pool = np.concatenate([Gx.ravel(), Gy.ravel()])
    if global_max is None:
        M_exact = compute_edge_magnitude(Gx, Gy, "exact", 0, n_bits)
        global_max = int(M_exact.max()) if M_exact.max() > 0 else 1

    rows = []
    for method in methods:
        m_list = [0] if method in ("ones_cpl", "exact") else m_values
        for m in m_list:
            arith = evaluate_negation_error(grad_pool, method, m, n_bits, negative_only=True)
            M = compute_edge_magnitude(Gx, Gy, method, m, n_bits)
            edge_approx = normalize_magnitude(M, norm_mode, global_max)
            qual = evaluate_image_quality(
                edge_exact, edge_approx, method_label=f"{method}(m={m})"
            )
            logic_cost_abs, logic_cost_norm = compute_logic_cost(m, n_bits, method=method)

            rows.append({
                "method": method,
                "method_label": METHOD_NAMES.get(method, method),
                "m": m,
                "mean_abs_error": arith["mean_abs_error"],
                "mse_arith": arith["mse_arith"],
                "max_abs_error": arith["max_abs_error"],
                "error_rate": arith["error_rate"],
                "mre": arith["mre"],
                "mred": arith["mred"],
                "mse_img": qual["mse_img"],
                "mae_img": qual["mae_img"],
                "psnr": qual["psnr"],
                "ssim": qual["ssim"],
                "edge_f1": qual["edge_f1"],
                "max_pixel_diff": qual["max_pixel_diff"],
                "logic_cost_abs": logic_cost_abs,
                "logic_cost_norm": logic_cost_norm,
            })

    df = pd.DataFrame(rows)
    return mark_pareto_frontier(df)


def mark_pareto_frontier(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify Pareto-optimal configurations (minimize logic_cost_abs, maximize PSNR & SSIM).
    Adds boolean column `is_pareto_optimal`.
    """
    out = df.copy()
    psnr_num = out["psnr"].replace(float("inf"), 999.0).to_numpy()
    ssim_num = out["ssim"].to_numpy()
    cost_num = out["logic_cost_abs"].to_numpy()

    n = len(out)
    pareto = np.ones(n, dtype=bool)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            dominates = (
                cost_num[j] <= cost_num[i]
                and psnr_num[j] >= psnr_num[i]
                and ssim_num[j] >= ssim_num[i]
                and (
                    cost_num[j] < cost_num[i]
                    or psnr_num[j] > psnr_num[i]
                    or ssim_num[j] > ssim_num[i]
                )
            )
            if dominates:
                pareto[i] = False
                break
    out["is_pareto_optimal"] = pareto
    return out


def select_best_ctcn(
    df: pd.DataFrame,
    psnr_threshold: float = 30.0,
    ssim_threshold: float = 0.95,
    prefer_method: str | None = "ctcn",
) -> dict:
    """
    Multi-objective selection of best configuration:
      1. Filter by PSNR >= psnr_threshold and SSIM >= ssim_threshold (when satisfied).
      2. Rank by highest quality-per-cost (psnr_finite * ssim / logic_cost_abs).
      3. Prefer Pareto-optimal candidates when available.
    """
    sub = df[df["method"] == prefer_method].copy() if prefer_method else df.copy()
    if sub.empty:
        sub = df.copy()

    sub["psnr_finite"] = sub["psnr"].replace(float("inf"), 999.0)
    sub["quality_per_cost"] = (
        (sub["psnr_finite"] * sub["ssim"]) / sub["logic_cost_abs"].clip(lower=1e-6)
    )

    qualified = sub[(sub["psnr_finite"] >= psnr_threshold) & (sub["ssim"] >= ssim_threshold)]
    if qualified.empty:
        qualified = sub[sub["psnr_finite"] >= psnr_threshold]

    if not qualified.empty:
        if "is_pareto_optimal" in qualified.columns and qualified["is_pareto_optimal"].any():
            pool = qualified[qualified["is_pareto_optimal"]]
        else:
            pool = qualified
        best_row = pool.loc[pool["quality_per_cost"].idxmax()]
        reason = (
            f"Highest quality/cost score ({best_row['quality_per_cost']:.2f}) "
            f"with PSNR >= {psnr_threshold:.1f} dB and SSIM >= {ssim_threshold:.2f}"
        )
    else:
        best_row = sub.loc[sub["psnr_finite"].idxmax()]
        reason = (
            f"No configuration met thresholds; selected highest PSNR ({best_row['psnr']:.2f} dB)"
        )

    result = best_row.to_dict()
    result["selection_reason"] = reason
    return result


# ===========================================================================
# Plotting (Real Values Only)
# ===========================================================================

def plot_error_vs_m(
    df: pd.DataFrame,
    output_dir: str,
    metric: str = "mean_abs_error",
    title: str = "Arithmetic Error vs. m",
) -> None:
    """Plot real arithmetic error metric vs m for each method."""
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}
    markers = {"ones_cpl": "s", "tcn": "^", "ctcn": "o"}

    m_vals_all = sorted(df["m"].unique())
    x_min = min(m_vals_all) if m_vals_all else 0
    x_max = max(m_vals_all) if m_vals_all else 10

    for method in df["method"].unique():
        if method == "exact":
            continue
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
    colors = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}
    markers = {"ones_cpl": "s", "tcn": "^", "ctcn": "o"}

    m_vals_all = sorted(df["m"].unique())
    x_min = min(m_vals_all) if m_vals_all else 0
    x_max = max(m_vals_all) if m_vals_all else 10

    finite_vals = df["psnr"][np.isfinite(df["psnr"])]
    has_inf = bool((~np.isfinite(df["psnr"])).any())
    lossless_cap = (float(finite_vals.max()) + 4.0) if len(finite_vals) > 0 else 65.0

    if has_inf:
        ax.axhline(
            lossless_cap, color="#10b981", linestyle=":", linewidth=1.5,
            label="Lossless Ceiling (MSE = 0, PSNR = ∞)",
        )

    for method in df["method"].unique():
        if method == "exact":
            continue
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


def plot_ssim_vs_m(df: pd.DataFrame, output_dir: str) -> None:
    """Plot SSIM vs m for each method."""
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = {"ones_cpl": "#e74c3c", "tcn": "#e67e22", "ctcn": "#3498db"}
    markers = {"ones_cpl": "s", "tcn": "^", "ctcn": "o"}

    m_vals_all = sorted(df["m"].unique())
    x_min = min(m_vals_all) if m_vals_all else 0
    x_max = max(m_vals_all) if m_vals_all else 10

    for method in df["method"].unique():
        if method == "exact":
            continue
        sub = df[df["method"] == method].sort_values("m")
        label = METHOD_NAMES.get(method, method)
        if method == "ones_cpl" and len(sub) == 1:
            val = float(sub["ssim"].iloc[0])
            ax.hlines(
                val, x_min, x_max,
                colors=colors["ones_cpl"], linestyles="--", linewidth=2,
                label=f"{label} ({val:.4f})",
            )
            ax.scatter([0], [val], color=colors["ones_cpl"], marker="s", s=60, zorder=5)
        else:
            ax.plot(
                sub["m"], sub["ssim"],
                marker=markers.get(method, "x"),
                color=colors.get(method, "gray"),
                label=label,
                linewidth=2, markersize=7,
            )

    ax.set_xlabel("m (truncated bits)", fontsize=12)
    ax.set_ylabel("SSIM", fontsize=12)
    ax.set_title("SSIM vs. m", fontsize=13, fontweight="bold")
    ax.set_xticks(m_vals_all)
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(output_dir, "ssim_vs_m.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"[proposed_improvement] Saved → '{out_path}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def plot_quality_vs_complexity(
    df: pd.DataFrame,
    output_dir: str,
    best_config: dict | None = None,
    filename: str = "quality_vs_complexity.png",
    show_pareto: bool = True,
) -> None:
    """
    Scatter plot of real PSNR (dB) vs estimated logic cost, optionally overlaying
    the Pareto frontier.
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
        if method == "exact":
            continue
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
                (row["logic_cost_abs"] + 0.08, p + 0.25),
                fontsize=8, color=colors.get(method, "gray"),
            )

    if show_pareto and "is_pareto_optimal" in df.columns:
        p_df = df[df["is_pareto_optimal"]].sort_values("logic_cost_abs")
        if not p_df.empty:
            p_y = p_df["psnr"].apply(lambda v: lossless_cap if not np.isfinite(v) else float(v))
            ax.plot(
                p_df["logic_cost_abs"], p_y,
                color="#8b5cf6", linestyle="--", linewidth=2,
                label="Pareto Frontier", zorder=6,
            )

    if best_config:
        p_best = lossless_cap if not np.isfinite(best_config["psnr"]) else float(best_config["psnr"])
        ax.scatter(
            best_config["logic_cost_abs"], p_best,
            color="gold", edgecolor="black", s=220, marker="*", zorder=10,
            label=f'Best: {best_config["method"]}(m={int(best_config["m"])})',
        )

    ax.set_xlabel("Estimated Logic Cost (proxy – not actual ASIC area)", fontsize=11)
    ax.set_ylabel("PSNR (dB)", fontsize=12)
    ax.set_title(
        "Image Quality vs. Estimated Hardware Cost\n(real PSNR values; proxy cost – not actual ASIC data)",
        fontsize=12, fontweight="bold",
    )
    if has_inf:
        ax.set_ylim(top=lossless_cap + 3.0)
    ax.legend(fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(output_dir, filename)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"[proposed_improvement] Saved → '{out_path}'")
    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def plot_pareto_frontier(
    df: pd.DataFrame,
    output_dir: str,
    best_config: dict | None = None,
) -> None:
    """Save dedicated Pareto-frontier visualization."""
    plot_quality_vs_complexity(
        df, output_dir, best_config=best_config,
        filename="pareto_front.png", show_pareto=True,
    )


def save_sweep_results(df: pd.DataFrame, output_dir: str) -> str:
    path = os.path.join(output_dir, "m_sweep_results.csv")
    df.to_csv(path, index=False, float_format="%.6f")
    print(f"[proposed_improvement] Saved sweep CSV → '{path}'")
    return path


def save_best_config(best: dict, output_dir: str) -> str:
    path = os.path.join(output_dir, "best_configuration.csv")
    pd.DataFrame([best]).to_csv(path, index=False, float_format="%.6f")
    print(f"[proposed_improvement] Saved best config CSV → '{path}'")
    return path


def _metric_ylabel(metric: str) -> str:
    labels = {
        "mean_abs_error": "Mean Absolute Error",
        "mse_arith":      "Arithmetic MSE",
        "error_rate":     "Error Rate",
        "mre":            "Mean Relative Error (MRE)",
        "mred":           "MRED",
    }
    return labels.get(metric, metric)
