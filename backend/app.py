"""Structured Flask REST API for the Approximate Negation Scientific Platform.

Provides:
    GET  /api/health
    GET  /api/samples
    POST /api/image/upload
    POST /api/experiment/run
    POST /api/experiment/compare
    GET  /api/experiment/results/<experiment_id>
    POST /api/optimization/run
    POST /api/export/arithmetic
    POST /api/export/full-image
    POST /api/export/combined
    GET  /api/export/<export_id>/status
    GET  /api/export/<export_id>/manifest
    GET  /api/export/<export_id>/validation
    GET  /api/export/<export_id>/download
    GET  /api/export/<export_id>/files/<filename>
    GET  / (serves built React frontend when frontend/dist exists)
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
from typing import Any

# Ensure repo root is importable when executed directly
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "matplotlib_cache")

import numpy as np
from flask import Flask, jsonify, request, send_file, send_from_directory

from backend.config import (
    DEFAULT_BORDER_POLICY,
    DEFAULT_M_CTCN,
    DEFAULT_M_TCN,
    DEFAULT_MAX_DIM,
    DEFAULT_NORM_MODE,
    DEFAULT_RANDOM_SEED,
    DEFAULT_WORD_WIDTH,
    EXPORTS_DIR,
    FRONTEND_DIST_DIR,
    MAX_UPLOAD_BYTES,
    PROJECT_NAME,
    SAMPLE_DATA_DIR,
    SOFTWARE_VERSION,
    ensure_runtime_dirs,
)
from backend.services.experiment_service import (
    get_experiment_result,
    run_comparison_experiment,
    run_optimization_experiment,
)
from backend.services.export_service import (
    generate_vlsi_export,
    load_export_status,
    resolve_export_file,
)
from backend.services.image_service import (
    list_sample_images,
    resolve_image_source,
    save_uploaded_image,
)
from backend.src.image_input import ImageValidationError, load_image_from_bytes
from backend.src.negation_methods import SUPPORTED_METHODS

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("approx_neg_api")

ensure_runtime_dirs()

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES


# Strict RFC 8259 JSON sanitizer (never leaks bare Infinity or NaN)
def _json_safe(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (float, np.floating)):
        if np.isinf(obj) or np.isnan(obj):
            return None
        return float(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, np.ndarray):
        return _json_safe(obj.tolist())
    return obj


def _json_error(message: str, status_code: int = 400, code: str = "BAD_REQUEST"):
    return jsonify({"status": "error", "code": code, "message": message}), status_code


@app.after_request
def _add_cors_and_security_headers(response):
    response.headers["Access-Control-Allow-Origin"] = os.environ.get("CORS_ORIGIN", "*")
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.errorhandler(413)
def _payload_too_large(_err):
    return _json_error(
        f"Upload exceeds maximum allowed size ({MAX_UPLOAD_BYTES // (1024 * 1024)} MB).",
        413,
        "PAYLOAD_TOO_LARGE",
    )


def _extract_payload() -> dict:
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form.to_dict()


def _parse_int(value: Any, default: int, name: str, lo: int, hi: int) -> int:
    if value is None or value == "":
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parameter '{name}' must be an integer.") from exc
    if not (lo <= parsed <= hi):
        raise ValueError(f"Parameter '{name}'={parsed} must be between {lo} and {hi}.")
    return parsed


def _parse_float(value: Any, default: float, name: str, lo: float, hi: float) -> float:
    if value is None or value == "":
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parameter '{name}' must be numeric.") from exc
    if not (lo <= parsed <= hi):
        raise ValueError(f"Parameter '{name}'={parsed} must be between {lo} and {hi}.")
    return parsed


def _resolve_request_image(payload: dict):
    """Resolve image from multipart upload, stored image_id, or built-in sample_name."""
    uploaded = request.files.get("image_file")
    if uploaded and uploaded.filename:
        raw = uploaded.read()
        pil_img, info = load_image_from_bytes(raw, filename=uploaded.filename)
        return pil_img, {"image_id": f"inline_{info.sha256[:10]}", **info.to_dict()}
    return resolve_image_source(
        image_id=payload.get("image_id"),
        sample_name=payload.get("sample_name"),
    )


# ---------------------------------------------------------------------------
# Health & Samples
# ---------------------------------------------------------------------------
@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "ok",
        "project_name": PROJECT_NAME,
        "software_version": SOFTWARE_VERSION,
        "supported_methods": list(SUPPORTED_METHODS),
        "sample_count": len(list_sample_images()),
    })


@app.route("/api/samples", methods=["GET"])
def api_samples():
    return jsonify({"status": "success", "samples": list_sample_images()})


@app.route("/api/samples/<sample_name>/preview", methods=["GET"])
def api_sample_preview(sample_name: str):
    clean = os.path.basename(sample_name)
    fpath = os.path.join(SAMPLE_DATA_DIR, clean)
    if not os.path.isfile(fpath):
        return _json_error("Sample image not found.", 404, "NOT_FOUND")
    return send_file(fpath)


# ---------------------------------------------------------------------------
# Image Upload
# ---------------------------------------------------------------------------
@app.route("/api/image/upload", methods=["POST"])
def api_image_upload():
    file_obj = request.files.get("image_file")
    if not file_obj or not file_obj.filename:
        return _json_error("Missing 'image_file' in multipart upload.", 400, "MISSING_FILE")
    try:
        meta = save_uploaded_image(file_obj.read(), filename=file_obj.filename)
        return jsonify({"status": "success", "image": _json_safe(meta)}), 201
    except ImageValidationError as exc:
        return _json_error(str(exc), 400, "INVALID_IMAGE")
    except Exception as exc:
        logger.exception("Image upload failed")
        return _json_error(f"Unexpected upload error: {exc}", 500, "INTERNAL_ERROR")


# ---------------------------------------------------------------------------
# Experiment Execution & Results
# ---------------------------------------------------------------------------
def _handle_experiment():
    payload = _extract_payload()
    try:
        pil_img, meta = _resolve_request_image(payload)
        bit_width = _parse_int(payload.get("bit_width"), DEFAULT_WORD_WIDTH, "bit_width", 2, 32)
        m_tcn = _parse_int(payload.get("m_tcn"), DEFAULT_M_TCN, "m_tcn", 0, bit_width)
        m_ctcn = _parse_int(payload.get("m_ctcn"), DEFAULT_M_CTCN, "m_ctcn", 0, bit_width)
        max_dim_raw = payload.get("max_dim")
        max_dim = None if str(max_dim_raw).lower() in ("none", "full", "original") else _parse_int(
            max_dim_raw, DEFAULT_MAX_DIM, "max_dim", 16, 1024
        )
        border_policy = str(payload.get("border_policy") or DEFAULT_BORDER_POLICY).lower()
        norm_mode = str(payload.get("norm_mode") or DEFAULT_NORM_MODE).lower()
        selected_method = str(payload.get("method") or "ctcn").lower()
        if selected_method not in SUPPORTED_METHODS:
            raise ValueError(f"Unsupported method '{selected_method}'.")

        result = run_comparison_experiment(
            pil_img=pil_img,
            image_meta=meta,
            m_tcn=m_tcn,
            m_ctcn=m_ctcn,
            max_dim=max_dim,
            border_policy=border_policy,
            norm_mode=norm_mode,
            bit_width=bit_width,
            selected_method=selected_method,
        )
        return jsonify({"status": "success", **_json_safe(result)})
    except (ImageValidationError, ValueError) as exc:
        return _json_error(str(exc), 400, "VALIDATION_ERROR")
    except Exception as exc:
        logger.exception("Experiment execution failed")
        return _json_error(f"Processing failed: {exc}", 500, "INTERNAL_ERROR")


@app.route("/api/experiment/run", methods=["POST"])
def api_experiment_run():
    return _handle_experiment()


@app.route("/api/experiment/compare", methods=["POST"])
def api_experiment_compare():
    return _handle_experiment()


@app.route("/api/experiment/results/<experiment_id>", methods=["GET"])
def api_experiment_results(experiment_id: str):
    data = get_experiment_result(experiment_id)
    if data is None:
        return _json_error(f"Experiment '{experiment_id}' not found.", 404, "NOT_FOUND")
    return jsonify({"status": "success", **_json_safe(data)})


# ---------------------------------------------------------------------------
# Optimization Sweep
# ---------------------------------------------------------------------------
@app.route("/api/optimization/run", methods=["POST"])
def api_optimization_run():
    payload = _extract_payload()
    try:
        pil_img, meta = _resolve_request_image(payload)
        bit_width = _parse_int(payload.get("bit_width"), DEFAULT_WORD_WIDTH, "bit_width", 2, 32)
        m_min = _parse_int(payload.get("m_min"), 0, "m_min", 0, bit_width)
        m_max = _parse_int(payload.get("m_max"), bit_width, "m_max", m_min, bit_width)
        max_dim = _parse_int(payload.get("max_dim"), DEFAULT_MAX_DIM, "max_dim", 16, 1024)
        border_policy = str(payload.get("border_policy") or DEFAULT_BORDER_POLICY).lower()
        norm_mode = str(payload.get("norm_mode") or DEFAULT_NORM_MODE).lower()
        psnr_thr = _parse_float(payload.get("psnr_threshold"), 30.0, "psnr_threshold", 0.0, 120.0)
        ssim_thr = _parse_float(payload.get("ssim_threshold"), 0.95, "ssim_threshold", 0.0, 1.0)

        methods_raw = payload.get("methods")
        if isinstance(methods_raw, str):
            methods = [m.strip().lower() for m in methods_raw.split(",") if m.strip()]
        elif isinstance(methods_raw, list) and methods_raw:
            methods = [str(m).lower() for m in methods_raw]
        else:
            methods = ["ones_cpl", "tcn", "ctcn"]
        for m_key in methods:
            if m_key not in SUPPORTED_METHODS:
                raise ValueError(f"Unsupported method '{m_key}' in sweep.")

        result = run_optimization_experiment(
            pil_img=pil_img,
            image_meta=meta,
            methods=methods,
            m_min=m_min,
            m_max=m_max,
            bit_width=bit_width,
            max_dim=max_dim,
            border_policy=border_policy,
            norm_mode=norm_mode,
            psnr_threshold=psnr_thr,
            ssim_threshold=ssim_thr,
        )
        return jsonify({"status": "success", **_json_safe(result)})
    except (ImageValidationError, ValueError) as exc:
        return _json_error(str(exc), 400, "VALIDATION_ERROR")
    except Exception as exc:
        logger.exception("Optimization sweep failed")
        return _json_error(f"Optimization failed: {exc}", 500, "INTERNAL_ERROR")


# ---------------------------------------------------------------------------
# VLSI Export Center (10 Validated Files + ZIP)
# ---------------------------------------------------------------------------
def _handle_export(export_mode: str):
    payload = _extract_payload()
    try:
        method = str(payload.get("method") or "ctcn").lower()
        if method not in SUPPORTED_METHODS:
            raise ValueError(f"Unsupported method '{method}'.")
        bit_width = _parse_int(payload.get("bit_width"), DEFAULT_WORD_WIDTH, "bit_width", 2, 32)
        parameter_m = _parse_int(payload.get("parameter_m", payload.get("m")), DEFAULT_M_CTCN, "parameter_m", 0, bit_width)
        border_policy = str(payload.get("border_policy") or DEFAULT_BORDER_POLICY).lower()
        random_count = _parse_int(payload.get("random_count"), 256, "random_count", 16, 4096)
        random_seed = _parse_int(payload.get("random_seed"), DEFAULT_RANDOM_SEED, "random_seed", 0, 2**31 - 1)
        max_dim = _parse_int(payload.get("max_dim"), DEFAULT_MAX_DIM, "max_dim", 16, 512)

        pil_img = None
        image_id = "standalone_arithmetic"
        if export_mode in ("full_image", "combined"):
            pil_img, meta = _resolve_request_image(payload)
            image_id = str(meta.get("image_id", "image"))

        record = generate_vlsi_export(
            export_mode=export_mode,
            method=method,
            parameter_m=parameter_m,
            bit_width=bit_width,
            pil_img=pil_img,
            image_id=image_id,
            max_dim=max_dim,
            border_policy=border_policy,
            random_count=random_count,
            random_seed=random_seed,
        )
        return jsonify({"status": "success", **_json_safe(record)}), 201
    except (ImageValidationError, ValueError) as exc:
        return _json_error(str(exc), 400, "VALIDATION_ERROR")
    except Exception as exc:
        logger.exception("Export generation failed")
        return _json_error(f"Export failed: {exc}", 500, "INTERNAL_ERROR")


@app.route("/api/export/arithmetic", methods=["POST"])
def api_export_arithmetic():
    return _handle_export("arithmetic")


@app.route("/api/export/full-image", methods=["POST"])
def api_export_full_image():
    return _handle_export("full_image")


@app.route("/api/export/combined", methods=["POST"])
def api_export_combined():
    return _handle_export("combined")


@app.route("/api/export/<export_id>/status", methods=["GET"])
def api_export_status(export_id: str):
    rec = load_export_status(export_id)
    if rec is None:
        return _json_error(f"Export '{export_id}' not found.", 404, "NOT_FOUND")
    return jsonify({"status": "success", **_json_safe(rec)})


@app.route("/api/export/<export_id>/manifest", methods=["GET"])
def api_export_manifest(export_id: str):
    rec = load_export_status(export_id)
    if rec is None:
        return _json_error(f"Export '{export_id}' not found.", 404, "NOT_FOUND")
    return jsonify(_json_safe(rec["manifest"]))


@app.route("/api/export/<export_id>/validation", methods=["GET"])
def api_export_validation(export_id: str):
    rec = load_export_status(export_id)
    if rec is None:
        return _json_error(f"Export '{export_id}' not found.", 404, "NOT_FOUND")
    return jsonify(_json_safe(rec["validation"]))


@app.route("/api/export/<export_id>/download", methods=["GET"])
def api_export_download(export_id: str):
    rec = load_export_status(export_id)
    if rec is None:
        return _json_error(f"Export '{export_id}' not found.", 404, "NOT_FOUND")
    if not rec.get("can_download") or not rec.get("zip_filename"):
        return _json_error("Export failed mandatory validation; download is blocked.", 409, "VALIDATION_BLOCKED")
    zip_path = os.path.join(EXPORTS_DIR, os.path.basename(export_id), rec["zip_filename"])
    if not os.path.isfile(zip_path):
        return _json_error("Export ZIP archive is missing.", 404, "NOT_FOUND")
    return send_file(zip_path, as_attachment=True, download_name=rec["zip_filename"])


@app.route("/api/export/<export_id>/files/<filename>", methods=["GET"])
def api_export_single_file(export_id: str, filename: str):
    rec = load_export_status(export_id)
    if rec is None:
        return _json_error(f"Export '{export_id}' not found.", 404, "NOT_FOUND")
    if not rec.get("can_download"):
        return _json_error("Export failed mandatory validation; download is blocked.", 409, "VALIDATION_BLOCKED")
    fpath = resolve_export_file(export_id, filename)
    if fpath is None:
        return _json_error(f"File '{filename}' not found in export '{export_id}'.", 404, "NOT_FOUND")
    return send_file(fpath, as_attachment=True, download_name=os.path.basename(fpath))


# ---------------------------------------------------------------------------
# Serve Built React Frontend (SPA fallback)
# ---------------------------------------------------------------------------
@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path: str):
    if path.startswith("api/"):
        return _json_error("API endpoint not found.", 404, "NOT_FOUND")
    if os.path.isdir(FRONTEND_DIST_DIR):
        target = os.path.join(FRONTEND_DIST_DIR, path)
        if path and os.path.isfile(target):
            return send_from_directory(FRONTEND_DIST_DIR, path)
        index_path = os.path.join(FRONTEND_DIST_DIR, "index.html")
        if os.path.isfile(index_path):
            return send_from_directory(FRONTEND_DIST_DIR, "index.html")
    return jsonify({
        "status": "ok",
        "message": "Flask Scientific API is running. Start the React frontend dev server or build frontend/dist.",
        "health": "/api/health",
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
