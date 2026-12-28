"""Cross-file consistency and full export package validator."""

from __future__ import annotations

import os
from datetime import datetime, timezone

from backend.config import ARITHMETIC_MODE_FILES, FULL_IMAGE_MODE_FILES, REQUIRED_TEN_FILES
from backend.exporters.hex_utils import sha256_file
from backend.exporters.intermediate_export import INTERMEDIATE_COLUMNS
from backend.exporters.test_vectors_export import TEST_VECTOR_COLUMNS
from backend.src.golden_reference import ArithmeticGoldenDataset, FullImageGoldenDataset
from backend.validators.arithmetic_validator import validate_arithmetic_dataset
from backend.validators.format_validator import validate_csv_file, validate_hex_file, validate_json_file
from backend.validators.image_validator import validate_image_dataset


def _expected_files_for_mode(export_mode: str) -> list[str]:
    if export_mode == "arithmetic":
        return list(ARITHMETIC_MODE_FILES)
    if export_mode == "full_image":
        return list(FULL_IMAGE_MODE_FILES)
    if export_mode == "combined":
        return list(REQUIRED_TEN_FILES)
    raise ValueError(f"Unknown export_mode '{export_mode}'.")


def validate_export_package(
    export_dir: str,
    export_id: str,
    export_mode: str,
    arith: ArithmeticGoldenDataset | None = None,
    full_img: FullImageGoldenDataset | None = None,
) -> dict:
    """Run format, scientific, and cross-file validation on an exported directory."""
    expected_files = _expected_files_for_mode(export_mode)
    file_results: dict[str, dict] = {}
    passed_checks: list[dict] = []
    failed_checks: list[dict] = []
    warnings: list[dict] = []

    def record(name: str, ok: bool, detail: str, warn_only: bool = False) -> None:
        item = {"name": name, "status": "PASS" if ok else ("WARNING" if warn_only else "FAIL"), "detail": detail}
        if ok:
            passed_checks.append(item)
        elif warn_only:
            warnings.append(item)
        else:
            failed_checks.append(item)

    # 1. File presence check
    missing = [f for f in expected_files if not os.path.isfile(os.path.join(export_dir, f))]
    record("required_files_present", len(missing) == 0, f"expected={len(expected_files)}, missing={missing}")

    # 2. Arithmetic / Image dataset scientific validators
    if arith is not None:
        a_res = validate_arithmetic_dataset(arith)
        for chk in a_res["checks"]:
            record(chk["name"], chk["status"] == "PASS", chk["detail"], warn_only=(chk["status"] == "WARNING"))

    if full_img is not None:
        i_res = validate_image_dataset(full_img)
        for chk in i_res["checks"]:
            record(chk["name"], chk["status"] == "PASS", chk["detail"], warn_only=(chk["status"] == "WARNING"))

    # 3. File-level format checks & parsed caches for cross-file verification
    hw_cfg = None
    img_cfg = None
    tv_rows = None
    in_hex_vals = None
    out_hex_vals = None
    px_hex_vals = None
    gxgy_hex_vals = None
    mag_hex_vals = None

    for fname in expected_files:
        fpath = os.path.join(export_dir, fname)
        if not os.path.isfile(fpath):
            file_results[fname] = {"status": "FAIL", "error": "Missing file", "record_count": 0}
            continue

        if fname == "hardware_config.json":
            r = validate_json_file(fpath, ["project_name", "schema_version", "architecture", "arithmetic"])
            hw_cfg = r.get("data")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": 1, "error": r.get("error")}
            record("format_hardware_config", r["ok"], r.get("error") or "Valid JSON schema")

        elif fname == "image_config.json":
            r = validate_json_file(fpath, ["width", "height", "pixel_count", "pixel_depth_bits", "gradient_width_bits", "output_magnitude_width_bits"])
            img_cfg = r.get("data")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": 1, "error": r.get("error")}
            record("format_image_config", r["ok"], r.get("error") or "Valid JSON schema")

        elif fname == "manifest.json":
            r = validate_json_file(fpath, ["project_name", "export_id", "export_mode", "files", "configuration"])
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": len(r.get("data", {}).get("files", {})), "error": r.get("error")}
            record("format_manifest", r["ok"], r.get("error") or "Valid manifest JSON")
            if r["ok"]:
                manifest = r["data"]
                # Verify checksums for every non-manifest file in manifest
                bad_hashes = []
                for mf_name, mf_info in manifest["files"].items():
                    mf_path = os.path.join(export_dir, mf_name)
                    if not os.path.isfile(mf_path) or sha256_file(mf_path) != mf_info["sha256"]:
                        bad_hashes.append(mf_name)
                record("manifest_sha256_integrity", len(bad_hashes) == 0, f"mismatched={bad_hashes}" if bad_hashes else f"All {len(manifest['files'])} checksums match")

        elif fname == "test_vectors.csv":
            r = validate_csv_file(fpath, TEST_VECTOR_COLUMNS)
            tv_rows = r.get("rows")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["row_count"], "error": r.get("error")}
            record("format_test_vectors_csv", r["ok"], r.get("error") or f"{r['row_count']} rows verified")

        elif fname == "intermediate_golden.csv":
            r = validate_csv_file(fpath, INTERMEDIATE_COLUMNS)
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["row_count"], "error": r.get("error")}
            record("format_intermediate_golden_csv", r["ok"], r.get("error") or f"{r['row_count']} rows verified")

        elif fname == "input_vectors.hex":
            bw = arith.bit_width if arith else 11
            cnt = arith.vector_count if arith else None
            r = validate_hex_file(fpath, bw, cnt)
            in_hex_vals = r.get("values")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["line_count"], "error": r.get("error")}
            record("format_input_vectors_hex", r["ok"], r.get("error") or f"{r['line_count']} x {bw}-bit hex words")

        elif fname == "expected_outputs.hex":
            bw = arith.bit_width if arith else 11
            cnt = arith.vector_count if arith else None
            r = validate_hex_file(fpath, bw, cnt)
            out_hex_vals = r.get("values")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["line_count"], "error": r.get("error")}
            record("format_expected_outputs_hex", r["ok"], r.get("error") or f"{r['line_count']} x {bw}-bit hex words")

        elif fname == "grayscale_pixels.hex":
            cnt = full_img.width * full_img.height if full_img else None
            r = validate_hex_file(fpath, 8, cnt)
            px_hex_vals = r.get("values")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["line_count"], "error": r.get("error")}
            record("format_grayscale_pixels_hex", r["ok"], r.get("error") or f"{r['line_count']} x 8-bit hex pixels")

        elif fname == "expected_gx_gy.hex":
            gw = full_img.gradient_width if full_img else 11
            cnt = (2 * full_img.width * full_img.height) if full_img else None
            r = validate_hex_file(fpath, gw, cnt)
            gxgy_hex_vals = r.get("values")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["line_count"], "error": r.get("error")}
            record("format_expected_gx_gy_hex", r["ok"], r.get("error") or f"{r['line_count']} interleaved {gw}-bit hex words")

        elif fname == "expected_edge_magnitude.hex":
            mw = full_img.magnitude_width if full_img else 12
            cnt = (full_img.width * full_img.height) if full_img else None
            r = validate_hex_file(fpath, mw, cnt)
            mag_hex_vals = r.get("values")
            file_results[fname] = {"status": "PASS" if r["ok"] else "FAIL", "record_count": r["line_count"], "error": r.get("error")}
            record("format_expected_edge_magnitude_hex", r["ok"], r.get("error") or f"{r['line_count']} x {mw}-bit raw unsigned words")

    # 4. Cross-file consistency checks
    if tv_rows is not None and in_hex_vals is not None and out_hex_vals is not None:
        counts_ok = len(tv_rows) == len(in_hex_vals) == len(out_hex_vals)
        vals_ok = counts_ok and all(
            int(tv_rows[i][2], 16) == in_hex_vals[i] and int(tv_rows[i][9], 16) == out_hex_vals[i]
            for i in range(len(tv_rows))
        )
        record("cross_arith_csv_vs_hex", vals_ok, "test_vectors.csv matches input_vectors.hex & expected_outputs.hex bit-for-bit")

    if img_cfg is not None and px_hex_vals is not None:
        ok = len(px_hex_vals) == img_cfg["pixel_count"]
        record("cross_image_cfg_vs_pixels", ok, f"{len(px_hex_vals)} == {img_cfg['pixel_count']}")

    if img_cfg is not None and gxgy_hex_vals is not None:
        ok = len(gxgy_hex_vals) == 2 * img_cfg["pixel_count"]
        record("cross_image_cfg_vs_gx_gy", ok, f"{len(gxgy_hex_vals)} == {2 * img_cfg['pixel_count']}")

    if img_cfg is not None and mag_hex_vals is not None and full_img is not None:
        expected_mag_u = full_img.raw_magnitude.ravel().tolist()
        ok = (len(mag_hex_vals) == img_cfg["pixel_count"]) and (mag_hex_vals == expected_mag_u)
        record("cross_image_cfg_vs_magnitude", ok, "expected_edge_magnitude.hex matches golden raw L1 magnitudes exactly")

    if hw_cfg is not None and arith is not None:
        ok = (
            hw_cfg["architecture"]["key"] == arith.method
            and hw_cfg["architecture"]["parameter_m"] == arith.parameter_m
            and hw_cfg["arithmetic"]["word_width_bits"] == arith.bit_width
        )
        record("cross_hw_config_vs_dataset", ok, "hardware_config.json matches selected architecture/parameter/width")

    overall_status = "FAIL" if failed_checks else ("WARNING" if warnings else "PASS")
    return {
        "export_id": export_id,
        "export_mode": export_mode,
        "validation_status": overall_status,
        "can_download": overall_status != "FAIL",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "passed_count": len(passed_checks),
            "failed_count": len(failed_checks),
            "warning_count": len(warnings),
            "file_count": len(file_results),
        },
        "file_results": file_results,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "warnings": warnings,
    }
