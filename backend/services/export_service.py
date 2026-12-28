"""VLSI export orchestration service: runs all 10 exporters, validates, builds README & ZIP."""

from __future__ import annotations

import json
import os
import uuid
import zipfile
from datetime import datetime, timezone

from PIL import Image

from backend.config import (
    ARITHMETIC_MODE_FILES,
    DEFAULT_BORDER_POLICY,
    DEFAULT_MAX_DIM,
    DEFAULT_RANDOM_SEED,
    DEFAULT_WORD_WIDTH,
    EXPORTS_DIR,
    FULL_IMAGE_MODE_FILES,
    REQUIRED_TEN_FILES,
    ensure_runtime_dirs,
)
from backend.exporters.expected_edge_export import export_expected_edge_magnitude_hex
from backend.exporters.expected_gx_gy_export import export_expected_gx_gy_hex
from backend.exporters.expected_outputs_export import export_expected_outputs_hex
from backend.exporters.grayscale_pixels_export import export_grayscale_pixels_hex
from backend.exporters.hardware_config_export import export_hardware_config
from backend.exporters.image_config_export import export_image_config
from backend.exporters.input_hex_export import export_input_vectors_hex
from backend.exporters.intermediate_export import export_intermediate_golden
from backend.exporters.manifest_export import export_manifest
from backend.exporters.test_vectors_export import export_test_vectors
from backend.src.golden_reference import (
    ArithmeticGoldenDataset,
    FullImageGoldenDataset,
    build_arithmetic_golden,
    build_full_image_golden,
)
from backend.src.grayscale import rgb_to_grayscale
from backend.src.preprocessing import preprocess_image
from backend.validators.package_validator import validate_export_package


def _build_package_readme(export_id: str, export_mode: str, file_meta: dict[str, dict], validation: dict) -> str:
    lines = [
        f"# VLSI Handoff Package — `{export_id}`",
        "",
        f"- **Export Mode:** `{export_mode}`",
        f"- **Validation Status:** `{validation['validation_status']}`",
        f"- **Generated (UTC):** `{validation['validated_at_utc']}`",
        "",
        "## Included Reference Files",
        "",
        "| File | Format | Records | Width | Signedness | Description |",
        "|---|---|---:|---:|---|---|",
    ]
    for fname, m in sorted(file_meta.items()):
        lines.append(
            f"| `{fname}` | {m.get('format','')} | {m.get('record_count',0)} | "
            f"{m.get('bit_width') or '—'} | {m.get('signedness') or '—'} | {m.get('description','')} |"
        )
    lines.extend([
        "",
        "## Interpretation Notes for External VLSI Teams",
        "- All `.hex` files use **uppercase fixed-width hexadecimal**, one word per line (`$readmemh`-compatible).",
        "- `input_vectors.hex` and `expected_outputs.hex`: signed two's-complement arithmetic vectors (default 11-bit -> 3 hex digits).",
        "- `grayscale_pixels.hex`: 8-bit unsigned row-major image pixels (`top-left` to `bottom-right`).",
        "- `expected_gx_gy.hex`: row-major interleaved pairs — line `2*i` = `Gx[i]`, line `2*i+1` = `Gy[i]` (11-bit signed two's complement, 3 hex digits).",
        "- `expected_edge_magnitude.hex`: **raw** 12-bit unsigned `|Gx| + |Gy|` (`[0, 2040]`), NOT display-normalized pixels.",
        "- Verify CTCN equation (`carry_out = 1 iff x_low == 0`) against the original IEEE base paper before hardware sign-off.",
        "- No FPGA/ASIC area, power, or timing measurements are included; this package contains software-verified golden reference data only.",
        "",
    ])
    return "\n".join(lines)


def generate_vlsi_export(
    export_mode: str,
    method: str = "ctcn",
    parameter_m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
    pil_img: Image.Image | None = None,
    image_id: str = "standalone_arithmetic",
    max_dim: int | None = DEFAULT_MAX_DIM,
    border_policy: str = DEFAULT_BORDER_POLICY,
    random_count: int = 256,
    random_seed: int = DEFAULT_RANDOM_SEED,
    output_dir_override: str | None = None,
) -> dict:
    """Generate, validate, and ZIP a VLSI handoff package."""
    if export_mode not in ("arithmetic", "full_image", "combined"):
        raise ValueError(f"Invalid export_mode '{export_mode}'.")
    if method not in ("exact", "ones_cpl", "tcn", "ctcn"):
        raise ValueError(f"Invalid method '{method}'.")

    ensure_runtime_dirs()
    export_id = f"vlsi_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    export_dir = output_dir_override or os.path.join(EXPORTS_DIR, export_id)
    os.makedirs(export_dir, exist_ok=True)

    eff_m = int(parameter_m) if method in ("tcn", "ctcn") else 0

    arith_ds: ArithmeticGoldenDataset | None = None
    full_img_ds: FullImageGoldenDataset | None = None
    img_w, img_h = 0, 0

    if export_mode in ("arithmetic", "combined"):
        arith_ds = build_arithmetic_golden(
            method=method, m=eff_m, bit_width=bit_width, random_count=random_count, seed=random_seed
        )

    if export_mode in ("full_image", "combined"):
        if pil_img is None:
            raise ValueError(f"An input image is required for export_mode='{export_mode}'.")
        prep = preprocess_image(pil_img, max_dim=max_dim)
        gray = rgb_to_grayscale(prep.rgb)
        full_img_ds = build_full_image_golden(
            gray=gray,
            image_id=image_id,
            method=method,
            m=eff_m,
            border_policy=border_policy,
            gradient_width=11,
            magnitude_width=12,
        )
        img_w, img_h = full_img_ds.width, full_img_ds.height

    file_meta: dict[str, dict] = {}

    # 1. hardware_config.json (all modes)
    export_hardware_config(
        output_path=os.path.join(export_dir, "hardware_config.json"),
        method=method,
        parameter_m=eff_m,
        bit_width=bit_width,
        pixel_width=8,
        magnitude_width=12,
        border_policy=border_policy,
        random_seed=random_seed,
        export_id=export_id,
    )
    file_meta["hardware_config.json"] = {
        "format": "JSON",
        "record_count": 1,
        "bit_width": bit_width,
        "signedness": "signed",
        "description": "Arithmetic architecture and pipeline configuration contract.",
    }

    # Arithmetic mode / Combined files (2, 3, 4, 5)
    if arith_ds is not None:
        tv_count = export_test_vectors(os.path.join(export_dir, "test_vectors.csv"), arith_ds)
        file_meta["test_vectors.csv"] = {
            "format": "CSV",
            "record_count": tv_count,
            "bit_width": bit_width,
            "signedness": "signed",
            "description": "Standalone arithmetic verification vectors (decimal + HEX).",
        }
        in_count = export_input_vectors_hex(os.path.join(export_dir, "input_vectors.hex"), arith_ds)
        file_meta["input_vectors.hex"] = {
            "format": "HEX",
            "record_count": in_count,
            "bit_width": bit_width,
            "signedness": "signed_twos_complement",
            "description": "Fixed-width two's-complement arithmetic inputs.",
        }
        inter_count = export_intermediate_golden(
            os.path.join(export_dir, "intermediate_golden.csv"),
            arith=arith_ds,
            full_img=full_img_ds,
        )
        file_meta["intermediate_golden.csv"] = {
            "format": "CSV",
            "record_count": inter_count,
            "bit_width": bit_width,
            "signedness": "signed",
            "description": "Intermediate bit splits, carry_out, correction, and golden outputs.",
        }
        out_count = export_expected_outputs_hex(os.path.join(export_dir, "expected_outputs.hex"), arith_ds)
        file_meta["expected_outputs.hex"] = {
            "format": "HEX",
            "record_count": out_count,
            "bit_width": bit_width,
            "signedness": "signed_twos_complement",
            "description": "Fixed-width expected arithmetic outputs matching input_vectors.hex.",
        }

    # Full-image / Combined files (7, 8, 9, 10)
    if full_img_ds is not None:
        px_count = export_grayscale_pixels_hex(os.path.join(export_dir, "grayscale_pixels.hex"), full_img_ds)
        file_meta["grayscale_pixels.hex"] = {
            "format": "HEX",
            "record_count": px_count,
            "bit_width": 8,
            "signedness": "unsigned",
            "description": "8-bit row-major grayscale image pixels.",
        }
        export_image_config(os.path.join(export_dir, "image_config.json"), full_img_ds)
        file_meta["image_config.json"] = {
            "format": "JSON",
            "record_count": 1,
            "bit_width": 8,
            "signedness": "unsigned",
            "description": "Full-image dimensions, ordering, border policy, and Sobel contract.",
        }
        gxgy_count = export_expected_gx_gy_hex(os.path.join(export_dir, "expected_gx_gy.hex"), full_img_ds)
        file_meta["expected_gx_gy.hex"] = {
            "format": "HEX",
            "record_count": gxgy_count,
            "bit_width": 11,
            "signedness": "signed_twos_complement",
            "description": "Interleaved row-major Gx, Gy (2 lines per pixel: Gx then Gy).",
        }
        mag_count = export_expected_edge_magnitude_hex(
            os.path.join(export_dir, "expected_edge_magnitude.hex"), full_img_ds
        )
        file_meta["expected_edge_magnitude.hex"] = {
            "format": "HEX",
            "record_count": mag_count,
            "bit_width": 12,
            "signedness": "unsigned",
            "description": "Raw 12-bit unsigned |Gx|+|Gy| edge magnitudes (unnormalized).",
        }

    # 6. manifest.json (generated before validation with PENDING, then updated after validation)
    manifest_path = os.path.join(export_dir, "manifest.json")
    manifest = export_manifest(
        output_path=manifest_path,
        export_id=export_id,
        export_mode=export_mode,
        image_id=image_id,
        image_width=img_w,
        image_height=img_h,
        method=method,
        parameter_m=eff_m,
        word_width=bit_width,
        pixel_width=8,
        magnitude_width=12,
        border_policy=border_policy,
        file_metadata=file_meta,
        export_dir=export_dir,
        random_seed=random_seed,
        validation_status="PENDING",
    )

    # Validate
    validation = validate_export_package(
        export_dir=export_dir,
        export_id=export_id,
        export_mode=export_mode,
        arith=arith_ds,
        full_img=full_img_ds,
    )

    # Re-write manifest.json with final validation status (hashes of data files stay unchanged)
    manifest = export_manifest(
        output_path=manifest_path,
        export_id=export_id,
        export_mode=export_mode,
        image_id=image_id,
        image_width=img_w,
        image_height=img_h,
        method=method,
        parameter_m=eff_m,
        word_width=bit_width,
        pixel_width=8,
        magnitude_width=12,
        border_policy=border_policy,
        file_metadata=file_meta,
        export_dir=export_dir,
        random_seed=random_seed,
        validation_status=validation["validation_status"],
    )

    # Persist validation_report.json & README_VLSI_PACKAGE.md (kept outside manifest's 10-file hash map)
    val_path = os.path.join(export_dir, "validation_report.json")
    with open(val_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(validation, f, indent=2)

    readme_path = os.path.join(export_dir, "README_VLSI_PACKAGE.md")
    with open(readme_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(_build_package_readme(export_id, export_mode, file_meta, validation))

    # Build ZIP ONLY if validation allows download
    zip_filename = f"{export_id}_{export_mode}.zip"
    zip_path = os.path.join(export_dir, zip_filename)
    expected_list = (
        ARITHMETIC_MODE_FILES if export_mode == "arithmetic"
        else FULL_IMAGE_MODE_FILES if export_mode == "full_image"
        else REQUIRED_TEN_FILES
    )
    if validation["can_download"]:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fname in expected_list:
                zf.write(os.path.join(export_dir, fname), arcname=fname)
            zf.write(val_path, arcname="validation_report.json")
            zf.write(readme_path, arcname="README_VLSI_PACKAGE.md")

    summary_rows = []
    for fname in expected_list:
        fpath = os.path.join(export_dir, fname)
        fmeta = file_meta.get(fname, {})
        fval = validation["file_results"].get(fname, {})
        summary_rows.append({
            "filename": fname,
            "size_bytes": int(os.path.getsize(fpath)) if os.path.isfile(fpath) else 0,
            "record_count": int(fval.get("record_count", fmeta.get("record_count", 0))),
            "format": fmeta.get("format", "JSON" if fname.endswith(".json") else "HEX"),
            "bit_width": fmeta.get("bit_width"),
            "signedness": fmeta.get("signedness"),
            "description": fmeta.get("description", "Dataset provenance and SHA-256 manifest." if fname == "manifest.json" else ""),
            "validation_status": fval.get("status", "PASS"),
            "error": fval.get("error"),
        })

    record = {
        "export_id": export_id,
        "export_mode": export_mode,
        "status": validation["validation_status"],
        "can_download": validation["can_download"],
        "zip_filename": zip_filename if validation["can_download"] else None,
        "zip_size_bytes": int(os.path.getsize(zip_path)) if os.path.isfile(zip_path) else 0,
        "files_summary": summary_rows,
        "manifest": manifest,
        "validation": validation,
    }
    with open(os.path.join(export_dir, "export_status.json"), "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return record


def load_export_status(export_id: str) -> dict | None:
    clean_id = os.path.basename(export_id).strip()
    if not clean_id.startswith("vlsi_") or not clean_id.replace("_", "").isalnum():
        return None
    status_path = os.path.join(EXPORTS_DIR, clean_id, "export_status.json")
    if not os.path.isfile(status_path):
        return None
    with open(status_path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_export_file(export_id: str, filename: str) -> str | None:
    clean_id = os.path.basename(export_id).strip()
    if not clean_id.startswith("vlsi_") or not clean_id.replace("_", "").isalnum():
        return None
    safe_name = os.path.basename(filename).strip()
    allowed = set(REQUIRED_TEN_FILES) | {"validation_report.json", "README_VLSI_PACKAGE.md"}
    if safe_name not in allowed:
        return None
    fpath = os.path.join(EXPORTS_DIR, clean_id, safe_name)
    return fpath if os.path.isfile(fpath) else None
