"""Experiment execution service uniting image pipeline, metrics, optimization, and caching."""

from __future__ import annotations

import base64
import io
import json
import os
import time
import uuid
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from backend.config import (
    DEFAULT_BORDER_POLICY,
    DEFAULT_M_CTCN,
    DEFAULT_M_TCN,
    DEFAULT_MAX_DIM,
    DEFAULT_NORM_MODE,
    DEFAULT_WORD_WIDTH,
    EXPERIMENTS_DIR,
    SOFTWARE_VERSION,
    ensure_runtime_dirs,
)
from backend.src.edge_magnitude import check_magnitude_range, compute_raw_edge_magnitude
from backend.src.evaluation import evaluate_arithmetic_error, evaluate_image_pair
from backend.src.grayscale import grayscale_stats, rgb_to_grayscale
from backend.src.negation_methods import get_method_label
from backend.src.normalization import normalize_all_shared, normalize_for_display
from backend.src.optimization import run_parameter_sweep
from backend.src.preprocessing import preprocess_image
from backend.src.sobel_gradient import compute_sobel_gradients, gradient_statistics, verify_sobel_range


def _png_data_url(arr: np.ndarray, mode: str = "L", cmap: str | None = None) -> str:
    buf = io.BytesIO()
    if cmap is not None:
        arr_f = arr.astype(np.float64)
        if cmap == "RdBu_r":
            vabs = max(abs(float(arr_f.min())), abs(float(arr_f.max())), 1.0)
            normed = np.clip((arr_f + vabs) / (2.0 * vabs), 0.0, 1.0)
        else:
            vmax = max(float(arr_f.max()), 1.0)
            normed = np.clip(arr_f / vmax, 0.0, 1.0)
        rgba = (plt.get_cmap(cmap)(normed) * 255.0).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").convert("RGB").save(buf, format="PNG")
    else:
        Image.fromarray(arr.astype(np.uint8), mode=mode).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def run_comparison_experiment(
    pil_img: Image.Image,
    image_meta: dict,
    m_tcn: int = DEFAULT_M_TCN,
    m_ctcn: int = DEFAULT_M_CTCN,
    max_dim: int | None = DEFAULT_MAX_DIM,
    border_policy: str = DEFAULT_BORDER_POLICY,
    norm_mode: str = DEFAULT_NORM_MODE,
    bit_width: int = DEFAULT_WORD_WIDTH,
    selected_method: str = "ctcn",
) -> dict:
    """Run all four negation architectures on identical input/gradients/normalization."""
    ensure_runtime_dirs()
    t0 = time.perf_counter()

    prep = preprocess_image(pil_img, max_dim=max_dim)
    gray = rgb_to_grayscale(prep.rgb)
    g_stats_img = grayscale_stats(gray)

    gx, gy = compute_sobel_gradients(gray, border_mode=border_policy, use_correlation=True)
    sobel_stats = gradient_statistics(gx, gy)
    sobel_range = verify_sobel_range(gx, gy, bit_width=bit_width)
    grad_pool = np.concatenate([gx.ravel(), gy.ravel()])

    configs = {
        "exact": 0,
        "ones_cpl": 0,
        "tcn": int(m_tcn),
        "ctcn": int(m_ctcn),
    }

    raw_mags: dict[str, np.ndarray] = {}
    mag_checks: dict[str, dict] = {}
    arith_metrics: dict[str, dict] = {}
    for meth, m_val in configs.items():
        _, _, mag = compute_raw_edge_magnitude(gx, gy, method=meth, m=m_val, bit_width=bit_width)
        raw_mags[meth] = mag
        mag_checks[meth] = check_magnitude_range(mag, 12)
        arith_metrics[meth] = evaluate_arithmetic_error(
            grad_pool, method=meth, m=m_val, bit_width=bit_width, negative_only=True
        )

    display_edges, global_max = normalize_all_shared(raw_mags, norm_mode=norm_mode)
    exact_edge = display_edges["exact"]

    quality_metrics: dict[str, dict] = {}
    diff_urls: dict[str, str] = {}
    raw_diff_urls: dict[str, str] = {}
    overlay_urls: dict[str, str] = {}
    comparison_table: list[dict] = []
    total_pixels = int(exact_edge.size)

    for meth in ("exact", "ones_cpl", "tcn", "ctcn"):
        qm = evaluate_image_pair(
            ref_img=exact_edge,
            approx_img=display_edges[meth],
            method=meth,
            raw_ref_mag=raw_mags["exact"],
            raw_approx_mag=raw_mags[meth],
        )
        quality_metrics[meth] = qm
        raw_diff_arr = np.abs(raw_mags[meth].astype(np.int32) - raw_mags["exact"].astype(np.int32))
        disp_diff_arr = np.abs(display_edges[meth].astype(np.int32) - exact_edge.astype(np.int32))
        raw_changed = int((raw_diff_arr > 0).sum())
        disp_changed = int((disp_diff_arr > 0).sum())

        if meth != "exact":
            diff_urls[meth] = _png_data_url(disp_diff_arr, cmap="inferno")
            raw_diff_urls[meth] = _png_data_url(raw_diff_arr, cmap="inferno")
            # Analytical RGB overlay: real exact edge map with changed raw pixels highlighted
            overlay_rgb = np.stack([exact_edge, exact_edge, exact_edge], axis=-1).astype(np.uint8)
            minor_mask = (raw_diff_arr > 0) & (raw_diff_arr < 4)
            major_mask = raw_diff_arr >= 4
            if np.any(minor_mask):
                overlay_rgb[minor_mask] = (
                    0.35 * overlay_rgb[minor_mask] + 0.65 * np.array([245, 158, 11])
                ).astype(np.uint8)
            if np.any(major_mask):
                overlay_rgb[major_mask] = (
                    0.2 * overlay_rgb[major_mask] + 0.8 * np.array([220, 38, 38])
                ).astype(np.uint8)
            overlay_urls[meth] = _png_data_url(overlay_rgb, mode="RGB")

        comparison_table.append({
            "method": meth,
            "method_label": get_method_label(meth),
            "parameter_m": configs[meth],
            "arith_mae": arith_metrics[meth]["mae"],
            "arith_mse": arith_metrics[meth]["mse"],
            "arith_mred": arith_metrics[meth]["mred"],
            "arith_error_rate": arith_metrics[meth]["error_rate"],
            "arith_max_error": arith_metrics[meth]["max_abs_error"],
            "mae_img": qm["mae_img"],
            "mse_img": qm["mse_img"],
            "psnr_db": qm["psnr_db"],
            "is_lossless": qm["is_lossless"],
            "psnr_display": qm["psnr_display"],
            "ssim": qm["ssim"],
            "max_pixel_diff": qm["max_pixel_diff"],
            "edge_f1": qm["edge_f1"],
            "raw_mag_mae": qm["raw_mag_mae"],
            "raw_mag_max_diff": qm["raw_mag_max_diff"],
            "raw_changed_pixels": raw_changed,
            "raw_changed_pct": round(100.0 * raw_changed / max(total_pixels, 1), 2),
            "display_changed_pixels": disp_changed,
            "display_changed_pct": round(100.0 * disp_changed / max(total_pixels, 1), 2),
        })

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    exp_id = f"exp_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"

    result = {
        "experiment_id": exp_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "software_version": SOFTWARE_VERSION,
        "processing_time_ms": elapsed_ms,
        "image_info": {
            "image_id": image_meta.get("image_id", "unknown"),
            "safe_name": image_meta.get("safe_name", "image"),
            "original_format": image_meta.get("original_format", ""),
            "original_mode": image_meta.get("original_mode", ""),
            "sha256": image_meta.get("sha256", ""),
            **prep.metadata_dict(),
            "grayscale_stats": g_stats_img,
        },
        "configuration": {
            "selected_method": selected_method,
            "m_tcn": int(m_tcn),
            "m_ctcn": int(m_ctcn),
            "max_dim": max_dim,
            "border_policy": border_policy,
            "norm_mode": norm_mode,
            "bit_width": int(bit_width),
            "pixel_width": 8,
            "magnitude_width": 12,
            "shared_global_max": int(global_max),
        },
        "sobel_info": {
            "statistics": sobel_stats,
            "range_verification": sobel_range,
        },
        "magnitude_checks": mag_checks,
        "comparison_table": comparison_table,
        "arithmetic_metrics": arith_metrics,
        "quality_metrics": quality_metrics,
        "images": {
            "original": _png_data_url(prep.rgb, mode="RGB"),
            "grayscale": _png_data_url(gray, mode="L"),
            "gx": _png_data_url(gx, cmap="RdBu_r"),
            "gy": _png_data_url(gy, cmap="RdBu_r"),
            "exact": _png_data_url(display_edges["exact"], mode="L"),
            "ones_cpl": _png_data_url(display_edges["ones_cpl"], mode="L"),
            "tcn": _png_data_url(display_edges["tcn"], mode="L"),
            "ctcn": _png_data_url(display_edges["ctcn"], mode="L"),
            "diff": diff_urls,
            "raw_diff": raw_diff_urls,
            "overlay": overlay_urls,
        },
    }

    # Persist lightweight summary record (without huge base64 blobs) for GET /api/experiment/results/<id>
    stored = {k: v for k, v in result.items() if k != "images"}
    with open(os.path.join(EXPERIMENTS_DIR, f"{exp_id}.json"), "w", encoding="utf-8") as f:
        json.dump(stored, f, indent=2)

    return result


def get_experiment_result(experiment_id: str) -> dict | None:
    clean_id = os.path.basename(experiment_id).strip()
    if not clean_id.startswith("exp_") or not clean_id.replace("_", "").isalnum():
        return None
    path = os.path.join(EXPERIMENTS_DIR, f"{clean_id}.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_optimization_experiment(
    pil_img: Image.Image,
    image_meta: dict,
    methods: list[str] | None = None,
    m_min: int = 0,
    m_max: int = DEFAULT_WORD_WIDTH,
    bit_width: int = DEFAULT_WORD_WIDTH,
    max_dim: int | None = DEFAULT_MAX_DIM,
    border_policy: str = DEFAULT_BORDER_POLICY,
    norm_mode: str = DEFAULT_NORM_MODE,
    psnr_threshold: float = 30.0,
    ssim_threshold: float = 0.95,
) -> dict:
    t0 = time.perf_counter()
    prep = preprocess_image(pil_img, max_dim=max_dim)
    gray = rgb_to_grayscale(prep.rgb)
    gx, gy = compute_sobel_gradients(gray, border_mode=border_policy, use_correlation=True)
    sweep = run_parameter_sweep(
        gx, gy,
        methods=methods or ["ones_cpl", "tcn", "ctcn"],
        m_min=m_min,
        m_max=m_max,
        bit_width=bit_width,
        norm_mode=norm_mode,
        psnr_threshold=psnr_threshold,
        ssim_threshold=ssim_threshold,
    )
    sweep["processing_time_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    sweep["image_info"] = {
        "image_id": image_meta.get("image_id", "unknown"),
        "safe_name": image_meta.get("safe_name", "image"),
        "processed_width": prep.processed_width,
        "processed_height": prep.processed_height,
    }
    return sweep
