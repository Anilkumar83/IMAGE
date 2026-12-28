"""
tests/test_phase1_comprehensive.py
==================================
Comprehensive pytest suite for Phase 1 covering:
  A. Image input (PNG/RGBA/BMP/TIFF/metadata/SHA-256)
  B. Sobel mathematical correlation & RTL orientation
  C. Exhaustive 11-bit (all 2048 patterns) & 32-bit standalone negation vs scalar reference
  D. Edge magnitude, overflow & normalization modes (normalize, clip, shift8)
  E. Evaluation metrics (MAE, MSE, MRE, MRED, mismatch count, SSIM small/constant, runtime)
  F. Full m=0..11 sweep & Pareto frontier
  G. Reproducibility & experiment archiving
  H. Hardware reference export & read-back validation
  I. Flask API regression tests (GET / and POST /api/process)
"""

from __future__ import annotations
import os
import sys
import tempfile
import numpy as np
from PIL import Image
import pytest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC_DIR = os.path.join(_REPO_ROOT, "src")
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from image_input import (
    sanitize_input_image,
    process_input_image_with_metadata,
    resize_image,
)
from sobel_gradient import (
    compute_sobel_gradients,
    verify_gradient_range,
    compute_gradient_histograms,
)
from negation_methods import (
    exact_negation,
    ones_complement_negation,
    truncated_carry_negation,
    corrected_truncated_carry_negation,
    ref_exact_negation_scalar,
    ref_ones_complement_scalar,
    ref_tcn_scalar,
    ref_ctcn_scalar,
)
from edge_magnitude import (
    compute_edge_magnitude,
    normalize_magnitude,
    validate_magnitude_overflow,
)
from evaluation import (
    evaluate_negation_error,
    evaluate_image_quality,
    compute_ssim,
    measure_execution_performance,
)
from proposed_improvement import (
    get_valid_m_values,
    sweep_m_values,
    select_best_ctcn,
)
from hardware_export import export_hardware_reference
from hardware_validation import validate_hardware_reference_package
from experiment_manager import save_experiment_record


def test_image_input_formats_and_transparency(tmp_path):
    rgba = Image.new("RGBA", (64, 48), (100, 150, 200, 0))
    rgb, gray = sanitize_input_image(rgba)
    assert rgb.shape == (48, 64, 3) and rgb.dtype == np.uint8
    assert gray.shape == (48, 64) and gray.dtype == np.uint8
    assert np.all(gray == 255)  # transparent composited onto white

    bmp_path = str(tmp_path / "sample.bmp")
    Image.new("RGB", (80, 60), (10, 20, 30)).save(bmp_path)
    _, g_bmp, meta = process_input_image_with_metadata(bmp_path, max_dim=40, display=False)
    assert g_bmp.shape == (30, 40)
    assert meta.was_resized is True
    assert len(meta.sha256) == 64


def test_sobel_matches_rtl_correlation_orientation():
    # Left=0, Right=200 -> RTL sobel_gx = (200-0) + 2*(200-0) + (200-0) = +800
    patch = np.array([
        [0, 100, 200],
        [0, 100, 200],
        [0, 100, 200],
    ], dtype=np.uint8)
    Gx, Gy = compute_sobel_gradients(patch, border_mode="constant", use_correlation=True)
    assert int(Gx[1, 1]) == 800
    assert int(Gy[1, 1]) == 0
    vr = verify_gradient_range(Gx, Gy, n_bits=11)
    assert vr["within_theoretical_sobel_range"] is True
    assert vr["within_nbits_signed_range"] is True
    hist = compute_gradient_histograms(Gx, Gy, bins=16)
    assert len(hist["gx_counts"]) == 16


def test_exhaustive_11bit_negation_against_scalar_reference():
    all_11bit = np.arange(-1024, 1024, dtype=np.int32)
    ex = exact_negation(all_11bit, n_bits=11)
    on = ones_complement_negation(all_11bit, n_bits=11)
    for i, x in enumerate(all_11bit):
        xi = int(x)
        assert int(ex[i]) == ref_exact_negation_scalar(xi, 11)
        assert int(on[i]) == ref_ones_complement_scalar(xi, 11)

    for m in [0, 1, 2, 5, 10, 11]:
        tcn = truncated_carry_negation(all_11bit, m=m, n_bits=11)
        ctcn = corrected_truncated_carry_negation(all_11bit, m=m, n_bits=11)
        for i, x in enumerate(all_11bit):
            xi = int(x)
            assert int(tcn[i]) == ref_tcn_scalar(xi, m, 11)
            assert int(ctcn[i]) == ref_ctcn_scalar(xi, m, 11)


def test_standalone_32bit_negation():
    vals = np.array([0, 1, -1, 123456, -123456, (1 << 31) - 1, -(1 << 31) + 1], dtype=np.int32)
    ex = exact_negation(vals, n_bits=32)
    on = ones_complement_negation(vals, n_bits=32)
    tcn = truncated_carry_negation(vals, m=4, n_bits=32)
    ctcn = corrected_truncated_carry_negation(vals, m=4, n_bits=32)
    np.testing.assert_array_equal(ex, -vals)
    np.testing.assert_array_equal(on, -vals - 1)
    np.testing.assert_array_equal(ctcn, ex)
    assert np.all(np.abs(tcn - ex) <= 16)


def test_edge_magnitude_overflow_and_norm_modes():
    Gx = np.array([[-1020, 1020]], dtype=np.int32)
    Gy = np.array([[1020, -1020]], dtype=np.int32)
    M = compute_edge_magnitude(Gx, Gy, "exact", m=0, n_bits=11)
    assert np.all(M == 2040)
    assert validate_magnitude_overflow(M, 12)["valid"] is True
    assert np.all(normalize_magnitude(M, "clip") == 255)
    assert np.all(normalize_magnitude(M, "shift8") == 255)  # 2040 >> 3 == 255


def test_evaluation_metrics_and_small_ssim():
    g = np.array([-10, -4, 0, 5], dtype=np.int32)
    res = evaluate_negation_error(g, "ones_cpl", m=0, n_bits=11, negative_only=False)
    assert res["mred_zero_excluded_count"] == 1
    assert res["exact_mismatch_count"] == 4

    small_a = np.full((5, 5), 100, dtype=np.uint8)
    small_b = np.full((5, 5), 100, dtype=np.uint8)
    assert compute_ssim(small_a, small_b) == 1.0
    q = evaluate_image_quality(small_a, small_b, "exact")
    assert q["psnr"] == float("inf") and q["mae_img"] == 0.0

    perf = measure_execution_performance(g.reshape(2, 2), g.reshape(2, 2), "ctcn", m=2, repeats=2, warmup=1)
    assert perf["mean_time_ms"] >= 0.0


def test_full_m_sweep_and_pareto():
    rng = np.random.default_rng(7)
    gray = rng.integers(0, 256, (32, 32), dtype=np.uint8)
    Gx, Gy = compute_sobel_gradients(gray)
    M_ex = compute_edge_magnitude(Gx, Gy, "exact", 0, 11)
    edge_ex = normalize_magnitude(M_ex, "normalize", int(M_ex.max()))
    m_vals = get_valid_m_values(11, include_endpoints=True)
    assert m_vals == list(range(0, 12))
    df = sweep_m_values(Gx, Gy, edge_ex, methods=["ones_cpl", "tcn", "ctcn"], m_values=m_vals)
    assert "is_pareto_optimal" in df.columns
    best = select_best_ctcn(df)
    assert best["method"] == "ctcn" and int(best["m"]) == 1


def test_hardware_export_and_experiment_archiving(tmp_path):
    rng = np.random.default_rng(11)
    gray = rng.integers(0, 256, (16, 16), dtype=np.uint8)
    Gx, Gy = compute_sobel_gradients(gray)
    hw_dir = str(tmp_path / "hw_ref")
    manifest = export_hardware_reference(gray, Gx, Gy, hw_dir, selected_arch="ctcn", tcn_m=2, ctcn_m=2)
    assert manifest["readback_verified"] is True
    summary = validate_hardware_reference_package(hw_dir)
    assert summary["status"] == "PASS" and summary["dataset_a_mismatches"] == 0

    exp_dir = str(tmp_path / "experiments")
    r1 = save_experiment_record(exp_dir, {"filename": "a.png"}, {"m": 2}, {"psnr": float("inf")}, 0.1)
    r2 = save_experiment_record(exp_dir, {"filename": "b.png"}, {"m": 3}, {"psnr": 50.0}, 0.2)
    assert r1["experiment_id"] != r2["experiment_id"]
    assert len(os.listdir(os.path.join(exp_dir, "history"))) == 2


def test_flask_api_regression():
    import app as web_app
    client = web_app.app.test_client()
    r_home = client.get("/")
    assert r_home.status_code == 200
    r_proc = client.post("/api/process", data={
        "sample_name": "benchmark_house.png",
        "m_tcn": "2",
        "m_ctcn": "2",
    })
    assert r_proc.status_code == 200
    payload = r_proc.get_json()
    assert payload["status"] == "success"
    assert "exact" in payload["images"] and "ctcn" in payload["images"]
