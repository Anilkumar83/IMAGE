"""Comprehensive pytest suite for the new backend scientific engine, 10 exporters,
validators, ZIP packaging, and Flask REST APIs.
"""

from __future__ import annotations

import csv
import io
import json
import os
import zipfile
import numpy as np
from PIL import Image
import pytest

from backend.app import app as flask_app
from backend.config import ARITHMETIC_MODE_FILES, FULL_IMAGE_MODE_FILES, REQUIRED_TEN_FILES
from backend.services.export_service import generate_vlsi_export
from backend.src.edge_magnitude import check_magnitude_range, compute_raw_edge_magnitude
from backend.src.evaluation import evaluate_arithmetic_error, evaluate_image_pair
from backend.src.golden_reference import build_arithmetic_golden, build_full_image_golden
from backend.src.grayscale import rgb_to_grayscale
from backend.src.image_input import ImageValidationError, load_image_from_bytes
from backend.src.negation_methods import (
    apply_negation,
    ref_ctcn_scalar,
    ref_exact_scalar,
    ref_ones_scalar,
    ref_tcn_scalar,
    to_unsigned_bits,
)
from backend.src.normalization import normalize_for_display
from backend.src.optimization import run_parameter_sweep
from backend.src.preprocessing import preprocess_image
from backend.src.sobel_gradient import compute_sobel_gradients, verify_sobel_range


def _png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 1. Exhaustive Mathematical & Scientific Unit Tests
# ---------------------------------------------------------------------------
def test_exhaustive_11bit_all_four_methods_and_all_m():
    vals = np.arange(-1024, 1024, dtype=np.int32)
    ex = apply_negation(vals, "exact", 11)
    on = apply_negation(vals, "ones_cpl", 11)
    for i, x in enumerate(vals):
        xi = int(x)
        assert int(ex[i]) == ref_exact_scalar(xi, 11)
        assert int(on[i]) == ref_ones_scalar(xi, 11)

    for m in range(0, 12):
        tcn = apply_negation(vals, "tcn", 11, {"m": m})
        ctcn = apply_negation(vals, "ctcn", 11, {"m": m})
        for i, x in enumerate(vals):
            xi = int(x)
            assert int(tcn[i]) == ref_tcn_scalar(xi, m, 11)
            assert int(ctcn[i]) == ref_ctcn_scalar(xi, m, 11)


def test_standalone_32bit_separation():
    vals = np.array([0, 1, -1, 1024, -1024, 123456789, -123456789, (1 << 31) - 1, -(1 << 31) + 1], dtype=np.int32)
    ex = apply_negation(vals, "exact", 32)
    on = apply_negation(vals, "ones_cpl", 32)
    tcn = apply_negation(vals, "tcn", 32, {"m": 4})
    ctcn = apply_negation(vals, "ctcn", 32, {"m": 4})
    np.testing.assert_array_equal(ex, -vals)
    np.testing.assert_array_equal(on, -vals - 1)
    np.testing.assert_array_equal(ctcn, ex)
    assert np.all(np.abs(tcn - ex) <= 16)


def test_most_negative_11bit_unsigned_abs():
    gx = np.array([[-1024, 1020, -1020, 0]], dtype=np.int32)
    gy = np.array([[0, -1020, 1020, 0]], dtype=np.int32)
    agx, agy, mag = compute_raw_edge_magnitude(gx, gy, "exact", 0, 11)
    assert int(agx[0, 0]) == 1024
    assert int(mag[0, 1]) == 2040
    assert int(mag[0, 2]) == 2040
    assert check_magnitude_range(mag, 12)["valid"] is True


def test_sobel_synthetic_patterns():
    # Vertical intensity step: left 0, right 255 -> center Gx = +1020, Gy = 0
    step = np.zeros((5, 5), dtype=np.uint8)
    step[:, 2:] = 255
    gx, gy = compute_sobel_gradients(step, border_mode="constant")
    assert int(gx[2, 1]) == 1020
    assert int(gy[2, 1]) == 0
    assert verify_sobel_range(gx, gy)["within_theoretical_sobel_range"] is True

    flat = np.full((8, 8), 128, dtype=np.uint8)
    gx_f, gy_f = compute_sobel_gradients(flat)
    assert np.all(gx_f == 0) and np.all(gy_f == 0)


def test_image_upload_validation_hardening():
    with pytest.raises(ImageValidationError):
        load_image_from_bytes(b"", "empty.png")
    with pytest.raises(ImageValidationError):
        load_image_from_bytes(b"not an image", "fake.png")
    with pytest.raises(ImageValidationError):
        load_image_from_bytes(_png_bytes(Image.new("RGB", (10, 10))), "script.exe")
    with pytest.raises(ImageValidationError):
        load_image_from_bytes(_png_bytes(Image.new("RGB", (2, 2))), "tiny.png")

    # RGBA transparent composited onto white
    rgba = Image.new("RGBA", (20, 20), (10, 20, 30, 0))
    pil, info = load_image_from_bytes(_png_bytes(rgba), "alpha.png")
    prep = preprocess_image(pil, max_dim=100)
    gray = rgb_to_grayscale(prep.rgb)
    assert info.original_format == "PNG"
    assert np.all(gray == 255)


def test_evaluation_and_optimization_determinism():
    rng = np.random.default_rng(7)
    gray = rng.integers(0, 256, (32, 32), dtype=np.uint8)
    gx, gy = compute_sobel_gradients(gray)
    sweep1 = run_parameter_sweep(gx, gy, m_min=0, m_max=11)
    sweep2 = run_parameter_sweep(gx, gy, m_min=0, m_max=11)
    assert sweep1["best_configuration"] == sweep2["best_configuration"]
    # Minimum complexity_proxy meeting PSNR>=30 & SSIM>=0.95 is m=0 (cost 0.5)
    assert sweep1["best_configuration"]["complexity_proxy"] == 0.5
    assert sweep1["best_configuration"]["meets_constraints"] is True
    # Strict lossless/high-quality threshold selects CTCN(m=1) (lowest lossless cost=2.0)
    sweep_strict = run_parameter_sweep(gx, gy, m_min=0, m_max=11, psnr_threshold=90.0, ssim_threshold=0.9999)
    assert sweep_strict["best_configuration"]["method"] == "ctcn"
    assert sweep_strict["best_configuration"]["m"] == 1
    assert sweep_strict["best_configuration"]["psnr_db"] is None
    assert sweep_strict["best_configuration"]["is_lossless"] is True

    # Zero-error image pair uses None + is_lossless=True (RFC 8259 safe)
    z = np.zeros((8, 8), dtype=np.uint8)
    q = evaluate_image_pair(z, z, "exact")
    assert q["psnr_db"] is None and q["is_lossless"] is True
    assert normalize_for_display(np.zeros((4, 4), dtype=np.int32), "normalize", 0).max() == 0

    arith = evaluate_arithmetic_error(np.array([-5, -2, 0, 3], dtype=np.int32), "ones_cpl", 0, 11, negative_only=False)
    assert arith["mred_zero_excluded_count"] == 1


# ---------------------------------------------------------------------------
# 2. Ten-File VLSI Exporter, Validator & ZIP Integrity Tests
# ---------------------------------------------------------------------------
def test_deterministic_golden_reference():
    g1 = build_arithmetic_golden(method="ctcn", m=2, bit_width=11, random_count=64, seed=42)
    g2 = build_arithmetic_golden(method="ctcn", m=2, bit_width=11, random_count=64, seed=42)
    np.testing.assert_array_equal(g1.input_signed, g2.input_signed)
    np.testing.assert_array_equal(g1.approx_signed, g2.approx_signed)
    np.testing.assert_array_equal(g1.carry_out, g2.carry_out)


def test_combined_export_ten_files_and_zip_reparse(tmp_path):
    rng = np.random.default_rng(123)
    arr = rng.integers(0, 256, (16, 20), dtype=np.uint8)
    pil = Image.fromarray(arr, mode="L")

    rec = generate_vlsi_export(
        export_mode="combined",
        method="ctcn",
        parameter_m=2,
        bit_width=11,
        pil_img=pil,
        image_id="unit_test_img",
        max_dim=64,
        random_count=128,
        random_seed=42,
        output_dir_override=str(tmp_path / "pkg"),
    )
    assert rec["status"] == "PASS"
    assert rec["can_download"] is True
    assert set(f["filename"] for f in rec["files_summary"]) == set(REQUIRED_TEN_FILES)

    zip_path = tmp_path / "pkg" / rec["zip_filename"]
    assert zip_path.is_file()
    extract_dir = tmp_path / "extracted"
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        for req in REQUIRED_TEN_FILES:
            assert req in names
        assert "README_VLSI_PACKAGE.md" in names
        assert "validation_report.json" in names
        zf.extractall(extract_dir)

    # Re-parse all critical files and cross-check against golden math
    img_cfg = json.loads((extract_dir / "image_config.json").read_text(encoding="utf-8"))
    assert img_cfg["width"] == 20 and img_cfg["height"] == 16
    assert img_cfg["pixel_count"] == 320
    assert img_cfg["expected_gx_gy_line_count"] == 640

    px_lines = (extract_dir / "grayscale_pixels.hex").read_text(encoding="utf-8").splitlines()
    gxgy_lines = (extract_dir / "expected_gx_gy.hex").read_text(encoding="utf-8").splitlines()
    mag_lines = (extract_dir / "expected_edge_magnitude.hex").read_text(encoding="utf-8").splitlines()
    assert len(px_lines) == 320
    assert len(gxgy_lines) == 640
    assert len(mag_lines) == 320
    assert all(len(l) == 2 for l in px_lines)
    assert all(len(l) == 3 for l in gxgy_lines)
    assert all(len(l) == 3 for l in mag_lines)

    # Verify manifest has zero local paths
    manifest_text = (extract_dir / "manifest.json").read_text(encoding="utf-8")
    assert "C:\\" not in manifest_text and "/Users/" not in manifest_text

    # Re-verify test_vectors.csv vs input_vectors.hex & expected_outputs.hex
    in_hex = (extract_dir / "input_vectors.hex").read_text(encoding="utf-8").splitlines()
    out_hex = (extract_dir / "expected_outputs.hex").read_text(encoding="utf-8").splitlines()
    with open(extract_dir / "test_vectors.csv", "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(in_hex) == len(out_hex)
    for i, r in enumerate(rows):
        assert r["input_hex"] == in_hex[i]
        assert r["expected_approximate_hex"] == out_hex[i]


def test_arithmetic_and_full_image_modes(tmp_path):
    rec_a = generate_vlsi_export(
        export_mode="arithmetic", method="tcn", parameter_m=3, bit_width=11,
        random_count=64, output_dir_override=str(tmp_path / "arith"),
    )
    assert rec_a["status"] == "PASS"
    assert set(f["filename"] for f in rec_a["files_summary"]) == set(ARITHMETIC_MODE_FILES)

    pil = Image.fromarray(np.random.default_rng(1).integers(0, 256, (12, 12), dtype=np.uint8), mode="L")
    rec_b = generate_vlsi_export(
        export_mode="full_image", method="ones_cpl", parameter_m=0, bit_width=11,
        pil_img=pil, image_id="img_b", output_dir_override=str(tmp_path / "img"),
    )
    assert rec_b["status"] == "PASS"
    assert set(f["filename"] for f in rec_b["files_summary"]) == set(FULL_IMAGE_MODE_FILES)


# ---------------------------------------------------------------------------
# 3. Flask REST API Integration Tests
# ---------------------------------------------------------------------------
def test_flask_rest_api_end_to_end():
    client = flask_app.test_client()

    # Health & samples
    r_h = client.get("/api/health")
    assert r_h.status_code == 200 and r_h.get_json()["status"] == "ok"

    r_s = client.get("/api/samples")
    assert r_s.status_code == 200 and len(r_s.get_json()["samples"]) >= 1

    # Upload invalid file rejected
    r_bad = client.post("/api/image/upload", data={"image_file": (io.BytesIO(b"junk"), "bad.png")})
    assert r_bad.status_code == 400

    # Upload valid image
    img_bytes = _png_bytes(Image.fromarray(np.random.default_rng(9).integers(0, 256, (24, 24), dtype=np.uint8), mode="L"))
    r_up = client.post("/api/image/upload", data={"image_file": (io.BytesIO(img_bytes), "test_e2e.png")})
    assert r_up.status_code == 201
    image_id = r_up.get_json()["image"]["image_id"]

    # Run comparison experiment (strict JSON: no bare Infinity/NaN)
    r_exp = client.post("/api/experiment/compare", json={
        "image_id": image_id, "m_tcn": 2, "m_ctcn": 2, "max_dim": 64, "norm_mode": "normalize"
    })
    assert r_exp.status_code == 200
    raw = r_exp.get_data(as_text=True)
    assert ": Infinity" not in raw and ": NaN" not in raw
    exp_data = r_exp.get_json()
    assert len(exp_data["comparison_table"]) == 4
    rows_by_m = {r["method"]: r for r in exp_data["comparison_table"]}
    assert rows_by_m["ones_cpl"]["raw_changed_pixels"] > 0
    assert rows_by_m["ctcn"]["raw_changed_pixels"] == 0
    assert "raw_diff" in exp_data["images"] and "overlay" in exp_data["images"]
    exp_id = exp_data["experiment_id"]

    # Fetch stored experiment result
    r_get = client.get(f"/api/experiment/results/{exp_id}")
    assert r_get.status_code == 200

    # Run optimization
    r_opt = client.post("/api/optimization/run", json={
        "image_id": image_id, "m_min": 0, "m_max": 11, "psnr_threshold": 30, "ssim_threshold": 0.95
    })
    assert r_opt.status_code == 200
    assert r_opt.get_json()["best_configuration"]["meets_constraints"] is True

    # Generate combined export, check manifest/validation/single file/ZIP & path-traversal protection
    r_ex = client.post("/api/export/combined", json={
        "image_id": image_id, "method": "ctcn", "parameter_m": 2, "bit_width": 11, "random_count": 64
    })
    assert r_ex.status_code == 201
    ex_data = r_ex.get_json()
    export_id = ex_data["export_id"]
    assert ex_data["can_download"] is True

    assert client.get(f"/api/export/{export_id}/status").status_code == 200
    assert client.get(f"/api/export/{export_id}/manifest").status_code == 200
    assert client.get(f"/api/export/{export_id}/validation").get_json()["validation_status"] == "PASS"
    assert client.get(f"/api/export/{export_id}/files/image_config.json").status_code == 200
    assert client.get(f"/api/export/{export_id}/files/../../app.py").status_code in (400, 404)

    r_zip = client.get(f"/api/export/{export_id}/download")
    assert r_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_zip.data), "r") as zf:
        for req in REQUIRED_TEN_FILES:
            assert req in zf.namelist()
