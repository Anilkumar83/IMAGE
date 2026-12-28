"""Parameter sweep optimization with explicit constraints, Pareto frontier,
and deterministic tie-breaking (strictly algorithmic proxy — NOT FPGA/ASIC area).
"""

from __future__ import annotations

import numpy as np

from backend.config import DEFAULT_WORD_WIDTH
from backend.src.edge_magnitude import compute_raw_edge_magnitude
from backend.src.evaluation import evaluate_arithmetic_error, evaluate_image_pair
from backend.src.negation_methods import get_method_label
from backend.src.normalization import normalize_for_display


def compute_complexity_proxy(method: str, m: int, bit_width: int = DEFAULT_WORD_WIDTH) -> dict:
    """Return relative algorithmic complexity proxy (NOT synthesized hardware area)."""
    key = method.lower()
    if key == "exact":
        cost = float(bit_width)
    elif key == "ones_cpl":
        cost = 0.5
    elif key == "tcn":
        cost = 0.5 if m == 0 else float(m)
    else:  # ctcn
        if m == 0:
            cost = 0.5
        elif m >= bit_width:
            cost = float(bit_width)
        else:
            cost = float(m + 1)
    return {
        "complexity_proxy": round(cost, 4),
        "complexity_normalized": round(cost / float(bit_width + 1), 6),
        "note": "Algorithmic carry/correction count proxy only; NOT actual FPGA/ASIC area.",
    }


def _mark_pareto(records: list[dict]) -> list[dict]:
    n = len(records)
    for i in range(n):
        ci = records[i]["complexity_proxy"]
        pi = float("inf") if records[i]["is_lossless"] else float(records[i]["psnr_db"] or 0.0)
        si = float(records[i]["ssim"])
        dominated = False
        for j in range(n):
            if i == j:
                continue
            cj = records[j]["complexity_proxy"]
            pj = float("inf") if records[j]["is_lossless"] else float(records[j]["psnr_db"] or 0.0)
            sj = float(records[j]["ssim"])
            if cj <= ci and pj >= pi and sj >= si and (cj < ci or pj > pi or sj > si):
                dominated = True
                break
        records[i]["is_pareto_optimal"] = not dominated
    return records


def run_parameter_sweep(
    gx: np.ndarray,
    gy: np.ndarray,
    methods: list[str] | None = None,
    m_min: int = 0,
    m_max: int = DEFAULT_WORD_WIDTH,
    bit_width: int = DEFAULT_WORD_WIDTH,
    norm_mode: str = "normalize",
    psnr_threshold: float = 30.0,
    ssim_threshold: float = 0.95,
) -> dict:
    """Sweep parameter m across methods and deterministically select optimal config.

    Deterministic selection rule:
        1. Filter candidates meeting PSNR >= psnr_threshold (or lossless) AND SSIM >= ssim_threshold.
        2. Among qualified Pareto-optimal candidates (or all qualified if none marked),
           choose minimum `complexity_proxy`.
        3. Tie-break deterministically by:
             a) highest SSIM
             b) lossless first, else highest PSNR
             c) lowest arithmetic MAE
             d) smallest parameter m
             e) lexicographical method key
        4. If no candidate meets constraints, select highest PSNR (lossless first),
           then highest SSIM, lowest complexity_proxy, smallest m.
    """
    if methods is None:
        methods = ["ones_cpl", "tcn", "ctcn"]
    m_min = max(0, int(m_min))
    m_max = min(int(bit_width), int(m_max))
    if m_min > m_max:
        raise ValueError(f"Invalid sweep range: m_min={m_min} > m_max={m_max}.")

    _, _, exact_mag = compute_raw_edge_magnitude(gx, gy, "exact", 0, bit_width)
    global_max = int(exact_mag.max())
    exact_edge = normalize_for_display(exact_mag, norm_mode=norm_mode, global_max=global_max)
    grad_pool = np.concatenate([gx.ravel(), gy.ravel()])

    records: list[dict] = []
    for meth in methods:
        m_values = [0] if meth in ("exact", "ones_cpl") else list(range(m_min, m_max + 1))
        for m in m_values:
            arith = evaluate_arithmetic_error(grad_pool, meth, m=m, bit_width=bit_width, negative_only=True)
            _, _, mag = compute_raw_edge_magnitude(gx, gy, meth, m=m, bit_width=bit_width)
            edge_img = normalize_for_display(mag, norm_mode=norm_mode, global_max=global_max)
            qual = evaluate_image_pair(exact_edge, edge_img, meth, raw_ref_mag=exact_mag, raw_approx_mag=mag)
            comp = compute_complexity_proxy(meth, m, bit_width)

            records.append({
                "method": meth,
                "method_label": get_method_label(meth),
                "m": int(m),
                "arith_mae": arith["mae"],
                "arith_mse": arith["mse"],
                "arith_mred": arith["mred"],
                "arith_error_rate": arith["error_rate"],
                "arith_max_error": arith["max_abs_error"],
                "mae_img": qual["mae_img"],
                "mse_img": qual["mse_img"],
                "psnr_db": qual["psnr_db"],
                "is_lossless": qual["is_lossless"],
                "psnr_display": qual["psnr_display"],
                "ssim": qual["ssim"],
                "edge_f1": qual["edge_f1"],
                "max_pixel_diff": qual["max_pixel_diff"],
                "raw_mag_mae": qual["raw_mag_mae"],
                "raw_mag_max_diff": qual["raw_mag_max_diff"],
                "complexity_proxy": comp["complexity_proxy"],
                "complexity_normalized": comp["complexity_normalized"],
                "meets_constraints": (
                    (qual["is_lossless"] or (qual["psnr_db"] is not None and qual["psnr_db"] >= psnr_threshold))
                    and qual["ssim"] >= ssim_threshold
                ),
            })

    records = _mark_pareto(records)
    qualified = [r for r in records if r["meets_constraints"]]

    if qualified:
        pool = [r for r in qualified if r["is_pareto_optimal"]] or qualified
        best = min(
            pool,
            key=lambda r: (
                r["complexity_proxy"],
                -r["ssim"],
                0 if r["is_lossless"] else 1,
                -(r["psnr_db"] or 0.0),
                r["arith_mae"],
                r["m"],
                r["method"],
            ),
        )
        selection_reason = (
            f"Lowest algorithmic complexity proxy ({best['complexity_proxy']}) among Pareto-optimal "
            f"configurations meeting PSNR >= {psnr_threshold:.1f} dB (or lossless) and SSIM >= {ssim_threshold:.2f}."
        )
    else:
        best = min(
            records,
            key=lambda r: (
                0 if r["is_lossless"] else 1,
                -(r["psnr_db"] or 0.0),
                -r["ssim"],
                r["complexity_proxy"],
                r["m"],
                r["method"],
            ),
        )
        selection_reason = (
            f"No configuration met both thresholds (PSNR >= {psnr_threshold:.1f} dB, SSIM >= {ssim_threshold:.2f}); "
            f"selected highest PSNR ({best['psnr_display']}) with deterministic tie-breaking."
        )

    return {
        "records": records,
        "best_configuration": {**best, "selection_reason": selection_reason},
        "constraints": {
            "psnr_threshold_db": float(psnr_threshold),
            "ssim_threshold": float(ssim_threshold),
            "m_min": m_min,
            "m_max": m_max,
            "bit_width": int(bit_width),
            "norm_mode": norm_mode,
        },
        "tie_break_rule": (
            "Minimum complexity_proxy -> highest SSIM -> lossless/highest PSNR -> "
            "lowest arith MAE -> smallest m -> lexicographical method name."
        ),
        "cost_disclaimer": "complexity_proxy is an algorithmic count proxy, NOT measured FPGA/ASIC area.",
    }
