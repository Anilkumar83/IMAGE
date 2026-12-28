"""Exporter 6: manifest.json (complete dataset provenance, checksums, counts, no local paths)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from backend.config import EXPORT_SCHEMA_VERSION, PROJECT_NAME, SOFTWARE_VERSION
from backend.exporters.hex_utils import sha256_file


def export_manifest(
    output_path: str,
    export_id: str,
    export_mode: str,
    image_id: str,
    image_width: int,
    image_height: int,
    method: str,
    parameter_m: int,
    word_width: int,
    pixel_width: int,
    magnitude_width: int,
    border_policy: str,
    file_metadata: dict[str, dict],
    export_dir: str,
    random_seed: int = 42,
    validation_status: str = "PENDING",
) -> dict:
    """Build manifest.json referencing strictly relative filenames (no local paths)."""
    files_entry = {}
    for fname, meta in sorted(file_metadata.items()):
        fpath = os.path.join(export_dir, fname)
        if not os.path.isfile(fpath):
            continue
        files_entry[fname] = {
            "filename": fname,
            "format": meta.get("format", os.path.splitext(fname)[1].lstrip(".").upper()),
            "description": meta.get("description", ""),
            "record_count": int(meta.get("record_count", 0)),
            "bit_width": meta.get("bit_width"),
            "signedness": meta.get("signedness"),
            "size_bytes": int(os.path.getsize(fpath)),
            "sha256": sha256_file(fpath),
        }

    doc = {
        "project_name": PROJECT_NAME,
        "export_id": export_id,
        "export_mode": export_mode,
        "export_version": SOFTWARE_VERSION,
        "schema_version": EXPORT_SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_image_identifier": image_id,
        "image_dimensions": {
            "width": int(image_width),
            "height": int(image_height),
            "pixel_count": int(image_width * image_height),
        },
        "configuration": {
            "architecture": method,
            "parameter_m": int(parameter_m) if method in ("tcn", "ctcn") else 0,
            "word_width_bits": int(word_width),
            "pixel_width_bits": int(pixel_width),
            "gradient_width_bits": 11,
            "magnitude_width_bits": int(magnitude_width),
            "border_policy": border_policy,
            "sobel_convention": "3x3_2d_correlation_unflipped",
            "expected_gx_gy_ordering": "row_major_interleaved_gx_then_gy_per_pixel",
            "magnitude_is_raw_unnormalized": True,
            "random_seed": int(random_seed),
        },
        "validation_status": validation_status,
        "file_count": len(files_entry),
        "files": files_entry,
        "assumptions_and_limitations": [
            "No local filesystem paths are included in this manifest.",
            "expected_edge_magnitude.hex stores raw 12-bit unsigned |Gx|+|Gy| values, NOT display-normalized pixels.",
            "expected_gx_gy.hex stores 2 * H * W lines in row-major order: line 2*i = Gx, line 2*i+1 = Gy.",
            "CTCN equation uses exact carry-out condition (x_low == 0); confirm against original IEEE paper PDF before hardware tape-out.",
            "No FPGA/ASIC area, power, or timing measurements are included; hardware implementation is external.",
        ],
    }
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=2)
    return doc
