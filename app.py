"""
app.py – Interactive Web Dashboard
==================================
Project: Analytical Error Evaluation and Hardware Implementation of Approximate Negation Circuits
         for Image Edge Detection (Phase 1 Software Implementation)

Features:
  - Universal Image Ingestion: Works on ANY image uploaded by user (PNG, JPG, WEBP, BMP, GIF, TIFF,
    RGBA with transparency, CMYK, grayscale, monochrome, high/low resolution).
  - Preloaded sample image library with instant switching.
  - Interactive parameter controls (m_tcn, m_ctcn, max_dim, norm_mode).
  - Side-by-side visual comparisons of all 4 negation methods + proposed best m.
  - Sobel Gx, Gy gradient heatmaps & difference maps.
  - Complete arithmetic error & image quality metric tables (MAE, MSE, MRED, PSNR, SSIM).
  - Full m-sweep proposed improvement analysis & hardware complexity trade-off.
  - Downloadable CSVs and images.
"""

from __future__ import annotations
import base64
import io
import os
import sys
import tempfile
import time
from typing import Any

# Ensure writable matplotlib cache
if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from flask import Flask, jsonify, render_template_string, request, send_file

# Add src to path
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.join(_THIS_DIR, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from image_input import get_image_stats, resize_image
from sobel_gradient import compute_sobel_gradients, gradient_stats
from negation_methods import apply_negation, exact_negation, METHOD_NAMES
from edge_magnitude import compute_all_edge_images, compute_edge_magnitude, normalize_magnitude
from evaluation import evaluate_all_methods, evaluate_negation_error, evaluate_image_quality
from proposed_improvement import sweep_m_values, select_best_ctcn, compute_logic_cost

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64MB upload limit

SAMPLE_DIR = os.path.join(_THIS_DIR, "sample_images")
os.makedirs(SAMPLE_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Ensure base sample images always exist on disk
# ---------------------------------------------------------------------------
def ensure_default_samples():
    """Create essential sample test images if missing."""
    synth_path = os.path.join(SAMPLE_DIR, "synthetic_test.png")
    if not os.path.isfile(synth_path):
        H, W = 380, 380
        arr = np.zeros((H, W), dtype=np.uint8)
        arr[30:80, :] = np.linspace(0, 255, W, dtype=np.uint8)[np.newaxis, :]
        arr[:, 30:80] = np.linspace(0, 200, H, dtype=np.uint8)[:, np.newaxis]
        arr[120:240, 120:260] = 220
        yy, xx = np.ogrid[:H, :W]
        arr[(xx - 280) ** 2 + (yy - 120) ** 2 <= 45 ** 2] = 190
        for i in range(70):
            arr[250 + i, 250 + i] = 255
            arr[250 + i, 320 - i] = 255
        for r in [20, 40, 60]:
            ring = np.abs(np.sqrt((xx - 120) ** 2 + (yy - 280) ** 2) - r) < 2
            arr[ring] = 240
        Image.fromarray(arr, mode="L").save(synth_path)

ensure_default_samples()


# ---------------------------------------------------------------------------
# Universal Image Ingestion Pipeline
# ---------------------------------------------------------------------------
def sanitize_input_image(pil_img: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """
    Guarantees error-free processing for ANY image format:
      - Applies EXIF orientation (e.g. mobile photo uploads)
      - Composites transparent PNG/RGBA/LA/P images onto clean white background
      - Converts CMYK, Palette, 16-bit, and 1-bit formats to standard RGB
      - Produces uint8 RGB (H, W, 3) and uint8 Grayscale (H, W)
    """
    try:
        pil_img = ImageOps.exif_transpose(pil_img)
    except Exception:
        pass

    # Handle transparency
    if pil_img.mode in ("RGBA", "LA") or (pil_img.mode == "P" and "transparency" in pil_img.info):
        pil_rgba = pil_img.convert("RGBA")
        bg = Image.new("RGBA", pil_rgba.size, (255, 255, 255, 255))
        composite = Image.alpha_composite(bg, pil_rgba)
        rgb_img = composite.convert("RGB")
    elif pil_img.mode != "RGB":
        rgb_img = pil_img.convert("RGB")
    else:
        rgb_img = pil_img

    gray_img = rgb_img.convert("L")
    return np.array(rgb_img, dtype=np.uint8), np.array(gray_img, dtype=np.uint8)


# ---------------------------------------------------------------------------
# Strict JSON Compliance Sanitizer (RFC 8259)
# ---------------------------------------------------------------------------
def make_json_safe(obj: Any) -> Any:
    """
    Recursively sanitize objects so that ALL floats are strictly JSON compliant
    (RFC 8259: no Infinity, -Infinity, or NaN).
    Replaces positive infinity with 999.0, negative infinity with -999.0, and NaN with 0.0.
    """
    if isinstance(obj, dict):
        return {str(k): make_json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [make_json_safe(x) for x in obj]
    elif isinstance(obj, (float, np.floating)):
        if np.isinf(obj):
            return 999.0 if obj > 0 else -999.0
        elif np.isnan(obj):
            return 0.0
        return float(obj)
    elif isinstance(obj, (int, np.integer)):
        return int(obj)
    elif isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return make_json_safe(obj.tolist())
    return obj


# ---------------------------------------------------------------------------
# Helper: array / figure to base64 PNG
# ---------------------------------------------------------------------------
def arr_to_base64_png(arr: np.ndarray, mode: str = "L", cmap: str | None = None) -> str:
    buf = io.BytesIO()
    if cmap is not None:
        fig, ax = plt.subplots(figsize=(5, 5), dpi=100)
        ax.imshow(arr, cmap=cmap)
        ax.axis("off")
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
        fig.savefig(buf, format="png", bbox_inches="tight", pad_inches=0)
        plt.close(fig)
    else:
        if mode == "RGB" and arr.ndim == 3:
            img = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        else:
            img = Image.fromarray(arr.astype(np.uint8), mode="L")
        img.save(buf, format="PNG")
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.read()).decode("utf-8")


def fig_to_base64_png(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=130)
    plt.close(fig)
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.read()).decode("utf-8")


# ---------------------------------------------------------------------------
# Processing Pipeline
# ---------------------------------------------------------------------------
def run_web_pipeline(
    pil_image: Image.Image,
    m_tcn: int = 2,
    m_ctcn: int = 2,
    max_dim: int = 400,
    norm_mode: str = "normalize",
    n_bits: int = 11,
) -> dict[str, Any]:
    t_start = time.time()

    # Step 1: Universal image normalization & resize
    orig_rgb_full, gray_full = sanitize_input_image(pil_image)
    gray = resize_image(gray_full, max_dim=max_dim)
    orig_rgb = np.array(
        Image.fromarray(orig_rgb_full).resize((gray.shape[1], gray.shape[0]), Image.LANCZOS),
        dtype=np.uint8,
    )
    img_stats = get_image_stats(gray)

    # Step 2: Sobel Gradients
    Gx, Gy = compute_sobel_gradients(gray, border_mode="reflect")
    g_stats = gradient_stats(Gx, Gy)

    # Step 3 & 4: Negation & Edge Magnitude
    m_cfg = {"tcn": m_tcn, "ctcn": m_ctcn}
    edge_images = compute_all_edge_images(
        Gx, Gy, m_values=m_cfg, n_bits=n_bits, norm_mode=norm_mode
    )

    # Step 6: Evaluation Metrics
    arith_results, quality_results = evaluate_all_methods(
        Gx, Gy, edge_images, m_tcn=m_tcn, m_ctcn=m_ctcn, n_bits=n_bits
    )

    # Step 7: Proposed Improvement Sweep
    m_sweep_values = [0, 1, 2, 3, 4, 5]
    M_exact_raw = compute_edge_magnitude(Gx, Gy, "exact", 0, n_bits)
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

    best_config = select_best_ctcn(sweep_df, psnr_threshold=30.0)

    # Compute Best edge image
    M_best = compute_edge_magnitude(Gx, Gy, best_config["method"], int(best_config["m"]), n_bits)
    edge_images["best"] = normalize_magnitude(M_best, norm_mode, global_max)

    # Difference maps (|approx - exact|)
    diff_images = {}
    for k in ("ones_cpl", "tcn", "ctcn", "best"):
        diff = np.abs(edge_images[k].astype(np.int32) - edge_images["exact"].astype(np.int32))
        diff_images[k] = arr_to_base64_png(diff, cmap="hot")

    # Generate Sweep Charts (base64) — using REAL values only
    m_all = sorted(sweep_df["m"].unique())
    x_min, x_max = (min(m_all), max(m_all)) if m_all else (0, 5)
    finite_psnrs = sweep_df["psnr"][np.isfinite(sweep_df["psnr"])]
    has_inf = bool((~np.isfinite(sweep_df["psnr"])).any())
    lossless_cap = (float(finite_psnrs.max()) + 4.0) if len(finite_psnrs) > 0 else 65.0

    # Chart 1: MAE vs m
    fig1, ax1 = plt.subplots(figsize=(6, 3.5), dpi=120)
    for meth, color, mark in [("ones_cpl", "#e74c3c", "s"), ("tcn", "#e67e22", "^"), ("ctcn", "#3498db", "o")]:
        sub = sweep_df[sweep_df["method"] == meth].sort_values("m")
        if meth == "ones_cpl" and len(sub) == 1:
            v = float(sub["mean_abs_error"].iloc[0])
            ax1.hlines(v, x_min, x_max, colors=color, linestyles="--", linewidth=2, label=f"{METHOD_NAMES.get(meth, meth)} ({v:.3f})")
            ax1.scatter([0], [v], color=color, marker=mark, s=45, zorder=5)
        else:
            ax1.plot(sub["m"], sub["mean_abs_error"], marker=mark, color=color, label=METHOD_NAMES.get(meth, meth), linewidth=2)
    ax1.set_xlabel("m (truncated bits)")
    ax1.set_ylabel("MAE")
    ax1.set_title("Mean Absolute Error vs. m")
    ax1.set_xticks(m_all)
    ax1.legend(fontsize=8)
    ax1.grid(True, linestyle="--", alpha=0.5)
    chart_mae = fig_to_base64_png(fig1)

    # Chart 2: PSNR vs m (real dB values; lossless marked at ceiling)
    fig2, ax2 = plt.subplots(figsize=(6, 3.5), dpi=120)
    if has_inf:
        ax2.axhline(lossless_cap, color="#10b981", linestyle=":", linewidth=1.4, label="Lossless (MSE=0, PSNR=∞)")
    for meth, color, mark in [("ones_cpl", "#e74c3c", "s"), ("tcn", "#e67e22", "^"), ("ctcn", "#3498db", "o")]:
        sub = sweep_df[sweep_df["method"] == meth].sort_values("m")
        psnr_v = sub["psnr"].apply(lambda v: lossless_cap if not np.isfinite(v) else float(v))
        if meth == "ones_cpl" and len(sub) == 1:
            v = float(psnr_v.iloc[0])
            v_txt = "∞" if not np.isfinite(sub["psnr"].iloc[0]) else f"{v:.2f} dB"
            ax2.hlines(v, x_min, x_max, colors=color, linestyles="--", linewidth=2, label=f"{METHOD_NAMES.get(meth, meth)} ({v_txt})")
            ax2.scatter([0], [v], color=color, marker=mark, s=45, zorder=5)
        else:
            ax2.plot(sub["m"], psnr_v, marker=mark, color=color, label=METHOD_NAMES.get(meth, meth), linewidth=2)
            for _, r in sub.iterrows():
                if not np.isfinite(r["psnr"]):
                    ax2.annotate("∞", (r["m"], lossless_cap + 0.3), ha="center", fontsize=8, fontweight="bold", color=color)
    ax2.set_xlabel("m (truncated bits)")
    ax2.set_ylabel("PSNR (dB)")
    ax2.set_title("Edge Image PSNR vs. m (Real Values)")
    ax2.set_xticks(m_all)
    if has_inf:
        ax2.set_ylim(top=lossless_cap + 3.0)
    ax2.legend(fontsize=8)
    ax2.grid(True, linestyle="--", alpha=0.5)
    chart_psnr = fig_to_base64_png(fig2)

    # Chart 3: Quality vs Complexity
    fig3, ax3 = plt.subplots(figsize=(6.5, 3.8), dpi=120)
    if has_inf:
        ax3.axhline(lossless_cap, color="#10b981", linestyle=":", linewidth=1.4, label="Lossless (PSNR=∞)")
    for meth, color in [("ones_cpl", "#e74c3c"), ("tcn", "#e67e22"), ("ctcn", "#3498db")]:
        sub = sweep_df[sweep_df["method"] == meth]
        psnr_v = sub["psnr"].apply(lambda v: lossless_cap if not np.isfinite(v) else float(v))
        ax3.scatter(sub["logic_cost_abs"], psnr_v, color=color, label=METHOD_NAMES.get(meth, meth), s=70, zorder=5)
        for _, r in sub.iterrows():
            is_inf = not np.isfinite(r["psnr"])
            pv = lossless_cap if is_inf else float(r["psnr"])
            tag = f"m={r['m']} (∞)" if (is_inf and meth != "ones_cpl") else ("ones" if meth == "ones_cpl" else f"m={r['m']}")
            ax3.annotate(tag, (r["logic_cost_abs"] + 0.08, pv + 0.2), fontsize=8, color=color)

    best_p = lossless_cap if not np.isfinite(best_config["psnr"]) else float(best_config["psnr"])
    ax3.scatter([best_config["logic_cost_abs"]], [best_p], color="gold", edgecolor="black", s=180, marker="*", zorder=10, label=f"Best: {best_config['method']}(m={best_config['m']})")
    ax3.set_xlabel("Estimated Logic Cost (carry bits / correction proxy)")
    ax3.set_ylabel("PSNR (dB)")
    ax3.set_title("Image Quality vs. Relative Hardware Cost (Real PSNR)")
    if has_inf:
        ax3.set_ylim(top=lossless_cap + 3.0)
    ax3.legend(fontsize=8, loc="lower right")
    ax3.grid(True, linestyle="--", alpha=0.5)
    chart_tradeoff = fig_to_base64_png(fig3)

    img_b64 = {
        "original": arr_to_base64_png(orig_rgb, mode="RGB"),
        "grayscale": arr_to_base64_png(gray, mode="L"),
        "gx": arr_to_base64_png(Gx, cmap="RdBu_r"),
        "gy": arr_to_base64_png(Gy, cmap="RdBu_r"),
        "exact": arr_to_base64_png(edge_images["exact"], mode="L"),
        "ones_cpl": arr_to_base64_png(edge_images["ones_cpl"], mode="L"),
        "tcn": arr_to_base64_png(edge_images["tcn"], mode="L"),
        "ctcn": arr_to_base64_png(edge_images["ctcn"], mode="L"),
        "best": arr_to_base64_png(edge_images["best"], mode="L"),
        "diff": diff_images,
    }

    summary_table = []
    for a, q in zip(arith_results, quality_results):
        summary_table.append({
            "method": METHOD_NAMES.get(a["method"], a["method"]),
            "m": a.get("m", 0),
            "mae": f"{a['mean_abs_error']:.4f}",
            "mred": f"{a['mred']:.4f}",
            "error_rate": f"{a['error_rate'] * 100:.2f}%",
            "mse_img": f"{q['mse_img']:.4f}",
            "psnr": f"{q['psnr']:.2f}" if q["psnr"] != float("inf") else "∞ (Lossless)",
            "ssim": f"{q['ssim']:.4f}",
            "max_diff": q["max_pixel_diff"],
        })

    sweep_records = sweep_df.to_dict(orient="records")
    for r in sweep_records:
        r["method_name"] = METHOD_NAMES.get(r["method"], r["method"])
        r["psnr_str"] = f"{r['psnr']:.2f}" if r["psnr"] != float("inf") else "∞"
        r["psnr"] = 999.0 if np.isinf(r["psnr"]) else float(r["psnr"])
        r["ssim_str"] = f"{r['ssim']:.4f}"
        r["mae_str"] = f"{r['mean_abs_error']:.4f}"
        r["mred_str"] = f"{r['mred']:.4f}"

    return {
        "status": "success",
        "time_ms": int((time.time() - t_start) * 1000),
        "img_stats": img_stats,
        "gradient_stats": g_stats,
        "images": img_b64,
        "summary_table": summary_table,
        "best_config": {
            "method": best_config["method"],
            "method_label": METHOD_NAMES.get(best_config["method"], best_config["method"]),
            "m": int(best_config["m"]),
            "psnr": f"{best_config['psnr']:.2f}" if best_config["psnr"] != float("inf") else "∞",
            "ssim": f"{best_config['ssim']:.4f}",
            "logic_cost": int(best_config["logic_cost_abs"]),
            "reason": best_config["selection_reason"],
        },
        "charts": {
            "mae": chart_mae,
            "psnr": chart_psnr,
            "tradeoff": chart_tradeoff,
        },
        "sweep_records": sweep_records,
    }


# ---------------------------------------------------------------------------
# HTML Web Dashboard
# ---------------------------------------------------------------------------
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Approximate Negation Circuits for Image Edge Detection</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0b0f19;
      --card-bg: #111827;
      --card-border: #1f2937;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --accent: #10b981;
      --accent-warn: #f59e0b;
      --accent-danger: #ef4444;
      --text: #f3f4f6;
      --text-muted: #9ca3af;
      --font-sans: 'Inter', -apple-system, sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      line-height: 1.5;
      padding-bottom: 60px;
    }

    header {
      background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
      border-bottom: 1px solid #312e81;
      padding: 24px 32px;
      margin-bottom: 24px;
    }
    .header-badge {
      display: inline-block;
      background: rgba(99, 102, 241, 0.2);
      border: 1px solid rgba(129, 140, 248, 0.4);
      color: #a5b4fc;
      padding: 4px 10px;
      font-size: 12px;
      font-weight: 600;
      border-radius: 9999px;
      margin-bottom: 8px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    h1 {
      font-size: 24px;
      font-weight: 700;
      color: #ffffff;
      margin-bottom: 6px;
    }
    .subtitle {
      color: var(--text-muted);
      font-size: 14px;
    }

    .container {
      max-width: 1440px;
      margin: 0 auto;
      padding: 0 24px;
    }

    .controls-grid {
      display: grid;
      grid-template-columns: 1fr 2fr;
      gap: 20px;
      margin-bottom: 24px;
    }

    .card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    }
    .card-title {
      font-size: 16px;
      font-weight: 600;
      color: #ffffff;
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 16px;
      padding-bottom: 10px;
      border-bottom: 1px solid #1f2937;
    }

    .dropzone {
      border: 2px dashed #374151;
      border-radius: 10px;
      padding: 26px 16px;
      text-align: center;
      cursor: pointer;
      transition: all 0.2s ease;
      background: rgba(17, 24, 39, 0.6);
    }
    .dropzone:hover, .dropzone.dragover {
      border-color: var(--primary);
      background: rgba(59, 130, 246, 0.05);
    }
    .dropzone-icon {
      font-size: 32px;
      color: var(--primary);
      margin-bottom: 8px;
    }
    .file-input { display: none; }

    .param-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 500;
      color: var(--text-muted);
      margin-bottom: 6px;
    }
    select, input[type="range"] {
      width: 100%;
      background: #1f2937;
      color: #fff;
      border: 1px solid #374151;
      border-radius: 6px;
      padding: 8px 12px;
      font-size: 14px;
    }
    .slider-val {
      font-family: var(--font-mono);
      font-size: 13px;
      color: var(--primary);
      font-weight: 600;
      float: right;
    }

    .btn {
      background: var(--primary);
      color: white;
      font-weight: 600;
      border: none;
      border-radius: 8px;
      padding: 12px 24px;
      font-size: 15px;
      cursor: pointer;
      transition: background 0.2s;
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }
    .btn:hover { background: var(--primary-hover); }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }

    .image-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .image-card {
      background: #161e2e;
      border: 1px solid #283548;
      border-radius: 10px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .image-card.highlight {
      border: 2px solid #8b5cf6;
      box-shadow: 0 0 15px rgba(139, 92, 246, 0.2);
    }
    .image-header {
      padding: 10px 14px;
      font-size: 13px;
      font-weight: 600;
      background: #1e293b;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .image-tag {
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 4px;
      font-weight: 600;
    }
    .tag-ref { background: #064e3b; color: #6ee7b7; }
    .tag-approx { background: #451a03; color: #fdba74; }
    .tag-best { background: #3b0764; color: #d8b4fe; }

    .image-view {
      position: relative;
      background: #000;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 220px;
      max-height: 320px;
      overflow: hidden;
    }
    .image-view img {
      width: 100%;
      height: auto;
      display: block;
      object-fit: contain;
    }

    .table-container {
      overflow-x: auto;
      margin-top: 12px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      text-align: left;
    }
    th {
      background: #1f2937;
      color: #9ca3af;
      padding: 10px 14px;
      font-weight: 600;
      border-bottom: 1px solid #374151;
    }
    td {
      padding: 10px 14px;
      border-bottom: 1px solid #1f2937;
      color: #e5e7eb;
      font-family: var(--font-mono);
    }
    tr:hover td { background: rgba(55, 65, 81, 0.4); }

    .best-pill {
      background: linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(59, 130, 246, 0.2) 100%);
      border: 1px solid #8b5cf6;
      border-radius: 8px;
      padding: 14px 18px;
      margin-bottom: 16px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .best-title {
      font-weight: 700;
      color: #c4b5fd;
      font-size: 15px;
    }
    .best-desc {
      font-size: 13px;
      color: #94a3b8;
    }

    .charts-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
      gap: 16px;
      margin-top: 16px;
    }
    .chart-box {
      background: #161e2e;
      border: 1px solid #283548;
      border-radius: 10px;
      padding: 12px;
      text-align: center;
    }
    .chart-box img {
      max-width: 100%;
      height: auto;
      border-radius: 6px;
    }

    .loader {
      display: none;
      text-align: center;
      padding: 40px;
    }
    .spinner {
      border: 4px solid rgba(255, 255, 255, 0.1);
      border-left-color: var(--primary);
      border-radius: 50%;
      width: 40px;
      height: 40px;
      animation: spin 1s linear infinite;
      margin: 0 auto 12px;
    }
    @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

    .tabs {
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
      border-bottom: 1px solid #1f2937;
      padding-bottom: 8px;
      flex-wrap: wrap;
    }
    .tab-btn {
      background: transparent;
      border: none;
      color: var(--text-muted);
      padding: 8px 16px;
      font-size: 14px;
      font-weight: 600;
      border-radius: 6px;
      cursor: pointer;
    }
    .tab-btn.active {
      background: #1f2937;
      color: #fff;
    }
    .error-banner {
      background: rgba(239, 68, 68, 0.2);
      border: 1px solid #ef4444;
      color: #fca5a5;
      padding: 12px 16px;
      border-radius: 8px;
      margin-bottom: 16px;
      display: none;
    }
  </style>
</head>
<body>

  <header>
    <div class="container">
      <span class="header-badge">Academic VLSI & Edge Detection Research</span>
      <h1>Approximate Negation Circuits for Image Edge Detection</h1>
      <p class="subtitle">Analytical Error Evaluation, Mathematical Equivalence & Image Quality Verification (Phase 1 Software Model)</p>
    </div>
  </header>

  <div class="container">
    <div class="error-banner" id="error-banner"></div>

    <!-- Controls Section -->
    <div class="controls-grid">
      <!-- Input Image Selection -->
      <div class="card">
        <div class="card-title">📷 1. Select or Upload ANY Image</div>
        <div class="dropzone" id="dropzone" onclick="document.getElementById('file-input').click()">
          <div class="dropzone-icon">📁</div>
          <div style="font-weight: 600; margin-bottom: 4px;">Click or Drag & Drop ANY Image File</div>
          <div style="font-size: 12px; color: var(--text-muted);">Supports PNG, JPG, JPEG, WEBP, BMP, GIF, TIFF (Any Resolution/Channels)</div>
          <div id="file-name" style="margin-top: 10px; font-size: 13px; color: var(--accent); font-weight: 600;"></div>
        </div>
        <input type="file" id="file-input" class="file-input" accept="image/*">

        <div style="margin-top: 16px;">
          <label>Or select a built-in benchmark sample:</label>
          <select id="sample-select">
            <option value="benchmark_house.png" selected>🏛️ Benchmark House (Base Research Paper)</option>
            <option value="synthetic_test.png">🎯 Synthetic High-Contrast Shapes & Concentric Rings</option>
            <option value="circuit_pcb.png">⚡ Electronic PCB Circuit Traces</option>
            <option value="texture_benchmark.png">🌊 Natural Continuous Wave Texture</option>
            <option value="reference_workflow.jpg">📑 Full Project Architecture Workflow</option>
          </select>
        </div>
      </div>

      <!-- Execution Parameters -->
      <div class="card">
        <div class="card-title">⚙️ 2. Negation & Edge Parameters</div>
        
        <div class="param-row">
          <div>
            <label>TCN Parameter m <span class="slider-val" id="val-m-tcn">2</span></label>
            <input type="range" id="m-tcn" min="0" max="6" value="2" oninput="document.getElementById('val-m-tcn').innerText=this.value">
            <small style="font-size: 11px; color: var(--text-muted);">Carry truncated to m LSBs</small>
          </div>
          <div>
            <label>CTCN Parameter m <span class="slider-val" id="val-m-ctcn">2</span></label>
            <input type="range" id="m-ctcn" min="0" max="6" value="2" oninput="document.getElementById('val-m-ctcn').innerText=this.value">
            <small style="font-size: 11px; color: var(--text-muted);">TCN + carry compensation logic</small>
          </div>
        </div>

        <div class="param-row">
          <div>
            <label>Max Resize Dimension</label>
            <select id="max-dim">
              <option value="256">256 px (Ultra Fast)</option>
              <option value="400" selected>400 px (Recommended)</option>
              <option value="512">512 px (High Precision)</option>
              <option value="800">800 px (Full Detail)</option>
            </select>
          </div>
          <div>
            <label>Edge Display Normalization</label>
            <select id="norm-mode">
              <option value="normalize" selected>Global Linear Scaling [0, 255]</option>
              <option value="clip">Direct Saturation Clipping [0, 255]</option>
            </select>
          </div>
        </div>

        <button class="btn" id="run-btn" onclick="executePipeline()">
          <span>⚡ Run Complete Negation Evaluation Pipeline</span>
        </button>
      </div>
    </div>

    <!-- Loading Spinner -->
    <div class="card loader" id="loader">
      <div class="spinner"></div>
      <div style="font-weight: 600;">Executing Sobel Convolutions & Approximate Negation Circuits...</div>
      <div style="font-size: 13px; color: var(--text-muted);">Computing MAE, MSE, MRED, PSNR, SSIM & m-parameter sweeps...</div>
    </div>

    <!-- Results Container -->
    <div id="results-area" style="display: none;">

      <!-- Best Configuration Banner -->
      <div class="best-pill" id="best-banner">
        <div>
          <div class="best-title" id="best-title">🏆 Proposed Improvement: CTCN Selected as Optimal</div>
          <div class="best-desc" id="best-reason">Achieved highest PSNR/cost ratio among qualifying configurations.</div>
        </div>
        <div style="text-align: right; font-family: var(--font-mono); font-size: 14px;">
          <div>PSNR: <span id="best-psnr" style="color: #6ee7b7; font-weight: 700;">-- dB</span></div>
          <div>SSIM: <span id="best-ssim" style="color: #6ee7b7; font-weight: 700;">--</span></div>
          <div>Logic Cost: <span id="best-cost" style="color: #a78bfa; font-weight: 700;">-- units</span></div>
        </div>
      </div>

      <!-- Tabs Navigation -->
      <div class="tabs">
        <button class="tab-btn active" onclick="switchTab('tab-edges')">🖼️ Edge Image Comparison</button>
        <button class="tab-btn" onclick="switchTab('tab-diff')">🔥 Difference / Error Maps</button>
        <button class="tab-btn" onclick="switchTab('tab-metrics')">📊 Performance Tables</button>
        <button class="tab-btn" onclick="switchTab('tab-sweep')">📈 m-Sweep & Complexity Trade-Off</button>
        <button class="tab-btn" onclick="switchTab('tab-gradients')">📐 Sobel Gradients (Gx, Gy)</button>
      </div>

      <!-- Tab 1: Edge Images -->
      <div id="tab-edges">
        <div class="image-grid">
          <div class="image-card">
            <div class="image-header">
              <span>Original Input</span>
              <span class="image-tag" style="background:#374151;">Input</span>
            </div>
            <div class="image-view"><img id="img-orig" src="" alt="Original"></div>
          </div>

          <div class="image-card">
            <div class="image-header">
              <span>Grayscale (8-bit)</span>
              <span class="image-tag" style="background:#374151;">Input</span>
            </div>
            <div class="image-view"><img id="img-gray" src="" alt="Grayscale"></div>
          </div>

          <div class="image-card">
            <div class="image-header">
              <span>Exact Sobel (-x = ~x + 1)</span>
              <span class="image-tag tag-ref">Golden Ref</span>
            </div>
            <div class="image-view"><img id="img-exact" src="" alt="Exact"></div>
          </div>

          <div class="image-card">
            <div class="image-header">
              <span>One's Complement (-x ≈ ~x)</span>
              <span class="image-tag tag-approx">Approx (m=0)</span>
            </div>
            <div class="image-view"><img id="img-ones" src="" alt="One's Complement"></div>
          </div>

          <div class="image-card">
            <div class="image-header">
              <span id="title-tcn">Truncated-Carry (TCN)</span>
              <span class="image-tag tag-approx">Approx</span>
            </div>
            <div class="image-view"><img id="img-tcn" src="" alt="TCN"></div>
          </div>

          <div class="image-card highlight">
            <div class="image-header">
              <span id="title-ctcn">Corrected TCN (CTCN)</span>
              <span class="image-tag tag-best">Paper Method</span>
            </div>
            <div class="image-view"><img id="img-ctcn" src="" alt="CTCN"></div>
          </div>

          <div class="image-card highlight">
            <div class="image-header">
              <span id="title-best">Proposed Best m (Optimal)</span>
              <span class="image-tag tag-best">Proposed Best</span>
            </div>
            <div class="image-view"><img id="img-best" src="" alt="Best"></div>
          </div>
        </div>
      </div>

      <!-- Tab 2: Difference Maps -->
      <div id="tab-diff" style="display: none;">
        <div class="card" style="margin-bottom: 16px;">
          <h4 style="font-size: 14px; color: #f59e0b; margin-bottom: 4px;">Pixel-Level Arithmetic Error Heatmaps (|Approximate - Exact Reference|)</h4>
          <p style="font-size: 12px; color: var(--text-muted);">Bright spots indicate pixels where approximate negation deviates from the true mathematical two's complement reference.</p>
        </div>
        <div class="image-grid">
          <div class="image-card">
            <div class="image-header">| One's Complement − Exact |</div>
            <div class="image-view"><img id="diff-ones" src="" alt="Diff Ones"></div>
          </div>
          <div class="image-card">
            <div class="image-header">| TCN − Exact |</div>
            <div class="image-view"><img id="diff-tcn" src="" alt="Diff TCN"></div>
          </div>
          <div class="image-card">
            <div class="image-header">| CTCN − Exact |</div>
            <div class="image-view"><img id="diff-ctcn" src="" alt="Diff CTCN"></div>
          </div>
          <div class="image-card">
            <div class="image-header">| Proposed Best − Exact |</div>
            <div class="image-view"><img id="diff-best" src="" alt="Diff Best"></div>
          </div>
        </div>
      </div>

      <!-- Tab 3: Performance Tables -->
      <div id="tab-metrics" style="display: none;">
        <div class="card">
          <div class="card-title">📊 Comprehensive Performance Evaluation Summary</div>
          <div class="table-container">
            <table>
              <thead>
                <tr>
                  <th>Negation Architecture</th>
                  <th>m (Bits)</th>
                  <th>MAE (Arithmetic)</th>
                  <th>MRED</th>
                  <th>Error Rate</th>
                  <th>Image MSE</th>
                  <th>PSNR (dB)</th>
                  <th>SSIM</th>
                  <th>Max Pixel Diff</th>
                </tr>
              </thead>
              <tbody id="metrics-tbody"></tbody>
            </table>
          </div>
        </div>

        <div class="card" style="margin-top: 16px;">
          <div class="card-title">ℹ️ Mathematical & Implementation Definitions</div>
          <ul style="font-size: 13px; color: var(--text-muted); line-height: 1.8; margin-left: 20px;">
            <li><strong>Exact Reference:</strong> Two's complement $-x = \\sim x + 1$ (zero arithmetic error).</li>
            <li><strong>One's Complement:</strong> $-x \\approx \\sim x$ (drops carry addition; bounded arithmetic error of $-1$).</li>
            <li><strong>Truncated-Carry (TCN):</strong> Ripple carry confined to $m$ LSBs; upper bits are bit-flipped only.</li>
            <li><strong>Corrected TCN (CTCN):</strong> Adds carry compensation $2^m$ when $x_{\\text{low}} = 0$ (the dropped carry into bit $m$).</li>
            <li><strong>MRED:</strong> Mean Relative Error Displacement computed strictly on non-zero reference values to prevent division by zero.</li>
          </ul>
        </div>
      </div>

      <!-- Tab 4: Sweep Charts & Trade-Off -->
      <div id="tab-sweep" style="display: none;">
        <div class="card">
          <div class="card-title">📈 Parameter Sweep (m = 0, 1, 2, 3, 4, 5) & Hardware Cost Proxy</div>
          <div class="charts-grid">
            <div class="chart-box">
              <h5 style="font-size: 13px; margin-bottom: 8px;">Arithmetic MAE vs. m</h5>
              <img id="chart-mae" src="" alt="MAE Chart">
            </div>
            <div class="chart-box">
              <h5 style="font-size: 13px; margin-bottom: 8px;">Edge Quality (PSNR) vs. m</h5>
              <img id="chart-psnr" src="" alt="PSNR Chart">
            </div>
            <div class="chart-box">
              <h5 style="font-size: 13px; margin-bottom: 8px;">Quality vs. Hardware Cost Proxy</h5>
              <img id="chart-tradeoff" src="" alt="Tradeoff Chart">
            </div>
          </div>

          <div style="margin-top: 20px;">
            <h4 style="font-size: 14px; margin-bottom: 8px; color: #ffffff;">Detailed m-Sweep Results Table</h4>
            <div class="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Method</th>
                    <th>m</th>
                    <th>Arithmetic MAE</th>
                    <th>MRED</th>
                    <th>Image PSNR (dB)</th>
                    <th>SSIM</th>
                    <th>Logic Cost (m+1)</th>
                  </tr>
                </thead>
                <tbody id="sweep-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- Tab 5: Sobel Gradients -->
      <div id="tab-gradients" style="display: none;">
        <div class="image-grid">
          <div class="image-card">
            <div class="image-header">Horizontal Gradient Gx (Sobel Kernel)</div>
            <div class="image-view"><img id="img-gx" src="" alt="Gx Heatmap"></div>
          </div>
          <div class="image-card">
            <div class="image-header">Vertical Gradient Gy (Sobel Kernel)</div>
            <div class="image-view"><img id="img-gy" src="" alt="Gy Heatmap"></div>
          </div>
        </div>
        <div class="card" style="margin-top: 16px;">
          <div class="card-title">Sobel Gradient Datapath Verification</div>
          <div id="gradient-stats-text" style="font-family: var(--font-mono); font-size: 13px; color: var(--text-muted);"></div>
        </div>
      </div>

    </div>
  </div>

  <script>
    let uploadedFile = null;

    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const fileNameDisplay = document.getElementById('file-name');
    const errorBanner = document.getElementById('error-banner');

    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files.length > 0) {
        handleFileSelect(e.dataTransfer.files[0]);
      }
    });
    fileInput.addEventListener('change', (e) => {
      if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
      }
    });

    function handleFileSelect(file) {
      uploadedFile = file;
      fileNameDisplay.innerText = `Selected Custom Upload: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
      document.getElementById('sample-select').value = "";
      errorBanner.style.display = 'none';
      executePipeline();
    }

    document.getElementById('sample-select').addEventListener('change', (e) => {
      if (e.target.value) {
        uploadedFile = null;
        fileNameDisplay.innerText = `Selected Sample: ${e.target.options[e.target.selectedIndex].text}`;
        errorBanner.style.display = 'none';
        executePipeline();
      }
    });

    function switchTab(tabId) {
      ['tab-edges', 'tab-diff', 'tab-metrics', 'tab-sweep', 'tab-gradients'].forEach(id => {
        document.getElementById(id).style.display = (id === tabId) ? 'block' : 'none';
      });
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.getAttribute('onclick').includes(tabId));
      });
    }

    async function executePipeline() {
      const runBtn = document.getElementById('run-btn');
      const loader = document.getElementById('loader');
      const resultsArea = document.getElementById('results-area');

      errorBanner.style.display = 'none';
      runBtn.disabled = true;
      loader.style.display = 'block';

      const formData = new FormData();
      if (uploadedFile) {
        formData.append('image_file', uploadedFile);
      } else {
        const sampleName = document.getElementById('sample-select').value || 'benchmark_house.png';
        formData.append('sample_name', sampleName);
      }

      formData.append('m_tcn', document.getElementById('m-tcn').value);
      formData.append('m_ctcn', document.getElementById('m-ctcn').value);
      formData.append('max_dim', document.getElementById('max-dim').value);
      formData.append('norm_mode', document.getElementById('norm-mode').value);

      try {
        const res = await fetch('/api/process', {
          method: 'POST',
          body: formData
        });

        const data = await res.json();
        if (data.status !== 'success') {
          errorBanner.innerText = 'Error processing image: ' + (data.message || 'Unknown error');
          errorBanner.style.display = 'block';
          return;
        }

        renderResults(data);
      } catch (err) {
        errorBanner.innerText = 'Network error or server unavailable: ' + err.message;
        errorBanner.style.display = 'block';
      } finally {
        runBtn.disabled = false;
        loader.style.display = 'none';
      }
    }

    function renderResults(data) {
      const resultsArea = document.getElementById('results-area');
      resultsArea.style.display = 'block';

      document.getElementById('img-orig').src = data.images.original;
      document.getElementById('img-gray').src = data.images.grayscale;
      document.getElementById('img-exact').src = data.images.exact;
      document.getElementById('img-ones').src = data.images.ones_cpl;
      document.getElementById('img-tcn').src = data.images.tcn;
      document.getElementById('img-ctcn').src = data.images.ctcn;
      document.getElementById('img-best').src = data.images.best;

      document.getElementById('img-gx').src = data.images.gx;
      document.getElementById('img-gy').src = data.images.gy;

      document.getElementById('diff-ones').src = data.images.diff.ones_cpl;
      document.getElementById('diff-tcn').src = data.images.diff.tcn;
      document.getElementById('diff-ctcn').src = data.images.diff.ctcn;
      document.getElementById('diff-best').src = data.images.diff.best;

      const mTcn = document.getElementById('m-tcn').value;
      const mCtcn = document.getElementById('m-ctcn').value;
      document.getElementById('title-tcn').innerText = `Truncated-Carry TCN (m=${mTcn})`;
      document.getElementById('title-ctcn').innerText = `Corrected TCN (m=${mCtcn})`;
      document.getElementById('title-best').innerText = `Proposed Best (m=${data.best_config.m})`;

      document.getElementById('best-title').innerText = `🏆 Optimal Configuration: ${data.best_config.method_label} (m=${data.best_config.m})`;
      document.getElementById('best-reason').innerText = data.best_config.reason;
      document.getElementById('best-psnr').innerText = `${data.best_config.psnr} dB`;
      document.getElementById('best-ssim').innerText = data.best_config.ssim;
      document.getElementById('best-cost').innerText = `${data.best_config.logic_cost} units`;

      const tbody = document.getElementById('metrics-tbody');
      tbody.innerHTML = '';
      data.summary_table.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><strong>${row.method}</strong></td>
          <td>${row.m}</td>
          <td>${row.mae}</td>
          <td>${row.mred}</td>
          <td>${row.error_rate}</td>
          <td>${row.mse_img}</td>
          <td style="color:#6ee7b7; font-weight:600;">${row.psnr}</td>
          <td>${row.ssim}</td>
          <td>${row.max_diff}</td>
        `;
        tbody.appendChild(tr);
      });

      document.getElementById('chart-mae').src = data.charts.mae;
      document.getElementById('chart-psnr').src = data.charts.psnr;
      document.getElementById('chart-tradeoff').src = data.charts.tradeoff;

      const sweepTbody = document.getElementById('sweep-tbody');
      sweepTbody.innerHTML = '';
      data.sweep_records.forEach(r => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td>${r.method_name}</td>
          <td>${r.m}</td>
          <td>${r.mae_str}</td>
          <td>${r.mred_str}</td>
          <td style="color:#6ee7b7;">${r.psnr_str}</td>
          <td>${r.ssim_str}</td>
          <td>${r.logic_cost_abs}</td>
        `;
        sweepTbody.appendChild(tr);
      });

      const gs = data.gradient_stats;
      document.getElementById('gradient-stats-text').innerHTML = `
        Gx Range: [${gs.Gx_min}, ${gs.Gx_max}] | Gy Range: [${gs.Gy_min}, ${gs.Gy_max}]<br>
        Negative Gx Pixels: ${gs.negative_Gx_count.toLocaleString()} | Negative Gy Pixels: ${gs.negative_Gy_count.toLocaleString()}<br>
        Datapath Bit Width: 11-bit Signed (sufficient for ±1020 range)
      `;
    }

    window.addEventListener('DOMContentLoaded', () => {
      executePipeline();
    });
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/process", methods=["POST"])
def process():
    try:
        image_file = request.files.get("image_file")
        if image_file and image_file.filename != "":
            try:
                pil_image = Image.open(image_file.stream)
                pil_image.load()
            except Exception as e:
                return jsonify({
                    "status": "error",
                    "message": f"Unsupported or corrupted image file: {str(e)}. Please upload a standard PNG, JPG, BMP, or WebP image."
                }), 400
        else:
            sample_name = request.form.get("sample_name", "benchmark_house.png")
            sample_name = os.path.basename(sample_name)
            sample_path = os.path.join(SAMPLE_DIR, sample_name)
            
            if not os.path.isfile(sample_path):
                existing_samples = [f for f in os.listdir(SAMPLE_DIR) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
                if existing_samples:
                    sample_path = os.path.join(SAMPLE_DIR, existing_samples[0])
                else:
                    ensure_default_samples()
                    sample_path = os.path.join(SAMPLE_DIR, "synthetic_test.png")

            pil_image = Image.open(sample_path)
            pil_image.load()

        m_tcn = int(request.form.get("m_tcn", 2))
        m_ctcn = int(request.form.get("m_ctcn", 2))
        max_dim = int(request.form.get("max_dim", 400))
        norm_mode = request.form.get("norm_mode", "normalize")

        result = run_web_pipeline(
            pil_image=pil_image,
            m_tcn=m_tcn,
            m_ctcn=m_ctcn,
            max_dim=max_dim,
            norm_mode=norm_mode,
        )
        return jsonify(make_json_safe(result))

    except Exception as exc:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("\n" + "=" * 70)
    print(f"Starting Web Dashboard on http://0.0.0.0:{port} ...")
    print("=" * 70 + "\n")
    app.run(host="0.0.0.0", port=port, debug=False)
