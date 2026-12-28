"""
Module: hardware_export.py
==========================
Generates the Phase 1 Software-to-Hardware Reference Package in
`output/hardware_reference/` without modifying any RTL.

Produces:
  - hardware_config.json
  - manifest.json (with vector counts and SHA-256 hashes)
  Dataset A (Standalone arithmetic verification):
    - negation_inputs.hex
    - negation_expected.hex
    - test_vectors.csv
  Dataset B (Complete image-stream verification):
    - pixels.hex
    - gradients_gx.hex
    - gradients_gy.hex
    - magnitude_expected.hex
    - edge_expected.hex
    - intermediate_golden.csv
"""

from __future__ import annotations
import hashlib
import json
import os
import numpy as np
import pandas as pd

from hardware_config import HardwareConfig
from negation_methods import (
    exact_negation,
    ones_complement_negation,
    truncated_carry_negation,
    corrected_truncated_carry_negation,
    to_twos_complement_bits,
)
from edge_magnitude import compute_absolute_value, compute_edge_magnitude, normalize_magnitude


def _hex_digits(bit_width: int) -> int:
    return (bit_width + 3) // 4


def _write_hex_file(path: str, values: np.ndarray, bit_width: int) -> int:
    """Write 1D integer array as fixed-width uppercase hex lines for $readmemh."""
    flat = np.asarray(values, dtype=np.int64).ravel()
    mask = (1 << bit_width) - 1
    digits = _hex_digits(bit_width)
    fmt = f"0{digits}X"
    with open(path, "w", encoding="utf-8") as f:
        for v in flat:
            f.write(format(int(v) & mask, fmt) + "\n")
    return int(flat.size)


def _read_hex_file_unsigned(path: str) -> np.ndarray:
    """Read $readmemh hex file back as int64 unsigned integers."""
    vals = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("//"):
                continue
            vals.append(int(s, 16))
    return np.array(vals, dtype=np.int64)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_dataset_a_vectors(
    n_bits: int = 11,
    tcn_m: int = 2,
    ctcn_m: int = 2,
    random_count: int = 256,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Build Dataset A: directed boundary, zero, positive, negative, and deterministic
    random signed vectors for standalone negation block verification.
    """
    half = 1 << (n_bits - 1)
    directed = [
        0, 1, -1, 2, -2, 3, -3, 4, -4, 7, -7, 8, -8,
        15, -15, 16, -16, 127, -127, 255, -255, 512, -512,
        1020, -1020, half - 1, -half + 1, -half,
    ]
    rng = np.random.default_rng(seed)
    rand_vals = rng.integers(-half, half, size=random_count, dtype=np.int32).tolist()
    all_vals = np.array(directed + rand_vals, dtype=np.int32)

    in_bits = to_twos_complement_bits(all_vals, n_bits=n_bits)
    out_exact = exact_negation(all_vals, n_bits=n_bits)
    out_ones = ones_complement_negation(all_vals, n_bits=n_bits)
    out_tcn = truncated_carry_negation(all_vals, m=tcn_m, n_bits=n_bits)
    out_ctcn = corrected_truncated_carry_negation(all_vals, m=ctcn_m, n_bits=n_bits)

    digits = _hex_digits(n_bits)
    fmt = f"0{digits}X"
    return pd.DataFrame({
        "index": np.arange(len(all_vals), dtype=np.int32),
        "input_signed": all_vals,
        "input_hex": [format(int(u), fmt) for u in in_bits],
        "exact_signed": out_exact,
        "exact_hex": [format(int(u), fmt) for u in to_twos_complement_bits(out_exact, n_bits)],
        "ones_cpl_signed": out_ones,
        "ones_cpl_hex": [format(int(u), fmt) for u in to_twos_complement_bits(out_ones, n_bits)],
        "tcn_signed": out_tcn,
        "tcn_hex": [format(int(u), fmt) for u in to_twos_complement_bits(out_tcn, n_bits)],
        "ctcn_signed": out_ctcn,
        "ctcn_hex": [format(int(u), fmt) for u in to_twos_complement_bits(out_ctcn, n_bits)],
    })


def export_hardware_reference(
    gray: np.ndarray,
    Gx: np.ndarray,
    Gy: np.ndarray,
    output_dir: str,
    selected_arch: str = "ctcn",
    tcn_m: int = 2,
    ctcn_m: int = 2,
    n_bits: int = 11,
    norm_mode: str = "normalize",
    border_policy: str = "reflect",
    seed: int = 42,
) -> dict:
    """
    Export complete Dataset A + Dataset B + config + SHA-256 manifest,
    and validate every written .hex file by reading it back.
    """
    os.makedirs(output_dir, exist_ok=True)
    H, W = gray.shape

    # Dataset A
    df_a = build_dataset_a_vectors(n_bits=n_bits, tcn_m=tcn_m, ctcn_m=ctcn_m, seed=seed)
    a_csv_path = os.path.join(output_dir, "test_vectors.csv")
    df_a.to_csv(a_csv_path, index=False)

    neg_in_hex_path = os.path.join(output_dir, "negation_inputs.hex")
    neg_exp_hex_path = os.path.join(output_dir, "negation_expected.hex")
    _write_hex_file(neg_in_hex_path, df_a["input_signed"].to_numpy(dtype=np.int32), n_bits)
    exp_col = {
        "exact": "exact_signed",
        "ones_cpl": "ones_cpl_signed",
        "tcn": "tcn_signed",
        "ctcn": "ctcn_signed",
    }.get(selected_arch, "ctcn_signed")
    _write_hex_file(neg_exp_hex_path, df_a[exp_col].to_numpy(dtype=np.int32), n_bits)

    # Dataset B (full image stream in row-major order)
    m_sel = ctcn_m if selected_arch == "ctcn" else (tcn_m if selected_arch == "tcn" else 0)
    abs_gx = compute_absolute_value(Gx, selected_arch, m=m_sel, n_bits=n_bits)
    abs_gy = compute_absolute_value(Gy, selected_arch, m=m_sel, n_bits=n_bits)
    mag_raw = compute_edge_magnitude(Gx, Gy, selected_arch, m=m_sel, n_bits=n_bits)
    mag_exact = compute_edge_magnitude(Gx, Gy, "exact", m=0, n_bits=n_bits)
    global_max = int(max(int(mag_raw.max()), int(mag_exact.max()), 1))
    edge_out = normalize_magnitude(mag_raw, norm_mode=norm_mode, global_max=global_max)

    pixels_hex = os.path.join(output_dir, "pixels.hex")
    gx_hex = os.path.join(output_dir, "gradients_gx.hex")
    gy_hex = os.path.join(output_dir, "gradients_gy.hex")
    mag_hex = os.path.join(output_dir, "magnitude_expected.hex")
    edge_hex = os.path.join(output_dir, "edge_expected.hex")

    _write_hex_file(pixels_hex, gray, 8)
    _write_hex_file(gx_hex, Gx, n_bits)
    _write_hex_file(gy_hex, Gy, n_bits)
    _write_hex_file(mag_hex, mag_raw, 12)
    _write_hex_file(edge_hex, edge_out, 8)

    # Intermediate golden CSV (row-major pixel stream)
    b_csv_path = os.path.join(output_dir, "intermediate_golden.csv")
    df_b = pd.DataFrame({
        "pixel_idx": np.arange(gray.size, dtype=np.int32),
        "pixel_u8": gray.ravel().astype(np.uint8),
        "gx_s11": Gx.ravel().astype(np.int32),
        "gy_s11": Gy.ravel().astype(np.int32),
        "abs_gx_u11": abs_gx.ravel().astype(np.int32),
        "abs_gy_u11": abs_gy.ravel().astype(np.int32),
        "magnitude_u12": mag_raw.ravel().astype(np.int32),
        "edge_u8": edge_out.ravel().astype(np.uint8),
    })
    df_b.to_csv(b_csv_path, index=False)

    cfg = HardwareConfig(
        word_width=n_bits,
        pixel_width=8,
        magnitude_width=12,
        output_width=8,
        signed_format="twos_complement",
        selected_architecture=selected_arch,
        tcn_m=tcn_m,
        ctcn_m=ctcn_m,
        image_height=int(H),
        image_width=int(W),
        border_policy=border_policy,
        norm_mode=norm_mode,
        dataset_a_vector_count=int(len(df_a)),
        dataset_b_vector_count=int(gray.size),
    )
    cfg.validate()

    cfg_path = os.path.join(output_dir, "hardware_config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg.to_dict(), f, indent=2)

    # Read-back validation of all .hex files
    readback_checks = {
        "negation_inputs.hex": _verify_hex_roundtrip(neg_in_hex_path, df_a["input_signed"].to_numpy(), n_bits),
        "negation_expected.hex": _verify_hex_roundtrip(neg_exp_hex_path, df_a[exp_col].to_numpy(), n_bits),
        "pixels.hex": _verify_hex_roundtrip(pixels_hex, gray.ravel(), 8),
        "gradients_gx.hex": _verify_hex_roundtrip(gx_hex, Gx.ravel(), n_bits),
        "gradients_gy.hex": _verify_hex_roundtrip(gy_hex, Gy.ravel(), n_bits),
        "magnitude_expected.hex": _verify_hex_roundtrip(mag_hex, mag_raw.ravel(), 12),
        "edge_expected.hex": _verify_hex_roundtrip(edge_hex, edge_out.ravel(), 8),
    }
    if not all(readback_checks.values()):
        failed = [k for k, ok in readback_checks.items() if not ok]
        raise RuntimeError(f"Hardware hex readback verification failed for: {failed}")

    tracked_files = [
        "hardware_config.json",
        "negation_inputs.hex",
        "negation_expected.hex",
        "test_vectors.csv",
        "pixels.hex",
        "gradients_gx.hex",
        "gradients_gy.hex",
        "magnitude_expected.hex",
        "edge_expected.hex",
        "intermediate_golden.csv",
    ]
    manifest = {
        "dataset_a_vectors": int(len(df_a)),
        "dataset_b_vectors": int(gray.size),
        "readback_verified": True,
        "readback_checks": readback_checks,
        "files": {
            fname: {
                "size_bytes": os.path.getsize(os.path.join(output_dir, fname)),
                "sha256": _sha256_file(os.path.join(output_dir, fname)),
            }
            for fname in tracked_files
        },
    }
    manifest_path = os.path.join(output_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"[hardware_export] Exported & verified {len(tracked_files)} files → '{output_dir}'")
    return manifest


def _verify_hex_roundtrip(path: str, source_arr: np.ndarray, bit_width: int) -> bool:
    mask = (1 << bit_width) - 1
    expected_u = np.asarray(source_arr, dtype=np.int64).ravel() & mask
    loaded_u = _read_hex_file_unsigned(path)
    return bool(loaded_u.shape == expected_u.shape and np.array_equal(loaded_u, expected_u))
