"""
Module: hardware_validation.py
==============================
Validates exported hardware-reference datasets against independent scalar
bit-level references and formats the Phase 1 Hardware Verification Report.
"""

from __future__ import annotations
import json
import os
import numpy as np
import pandas as pd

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


def validate_hardware_reference_package(hw_dir: str) -> dict:
    """
    Verify manifest, config, Dataset A vectors, and Dataset B image-stream golden CSV.
    """
    manifest_path = os.path.join(hw_dir, "manifest.json")
    config_path = os.path.join(hw_dir, "hardware_config.json")
    if not os.path.isfile(manifest_path) or not os.path.isfile(config_path):
        raise FileNotFoundError(f"Missing manifest.json or hardware_config.json in '{hw_dir}'")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    n_bits = int(cfg["word_width"])
    tcn_m = int(cfg["tcn_m"])
    ctcn_m = int(cfg["ctcn_m"])

    # Verify Dataset A against independent scalar bit-by-bit reference
    df_a = pd.read_csv(os.path.join(hw_dir, "test_vectors.csv"))
    inputs = df_a["input_signed"].to_numpy(dtype=np.int32)

    mismatches = 0
    for idx, x in enumerate(inputs):
        xi = int(x)
        if int(df_a["exact_signed"].iloc[idx]) != ref_exact_negation_scalar(xi, n_bits):
            mismatches += 1
        if int(df_a["ones_cpl_signed"].iloc[idx]) != ref_ones_complement_scalar(xi, n_bits):
            mismatches += 1
        if int(df_a["tcn_signed"].iloc[idx]) != ref_tcn_scalar(xi, tcn_m, n_bits):
            mismatches += 1
        if int(df_a["ctcn_signed"].iloc[idx]) != ref_ctcn_scalar(xi, ctcn_m, n_bits):
            mismatches += 1

    # Verify Dataset B counts
    df_b = pd.read_csv(os.path.join(hw_dir, "intermediate_golden.csv"))
    expected_b = int(cfg["image_height"]) * int(cfg["image_width"])
    b_count_ok = len(df_b) == expected_b

    passed = (mismatches == 0) and b_count_ok and bool(manifest.get("readback_verified", False))
    return {
        "status": "PASS" if passed else "FAIL",
        "word_width": n_bits,
        "architecture": cfg["selected_architecture"],
        "tcn_m": tcn_m,
        "ctcn_m": ctcn_m,
        "dataset_a_vectors": len(df_a),
        "dataset_a_mismatches": mismatches,
        "dataset_b_vectors": len(df_b),
        "dataset_b_count_ok": b_count_ok,
        "readback_verified": bool(manifest.get("readback_verified", False)),
    }


def format_hardware_verification_report(summary: dict) -> str:
    """Format a structured text verification report."""
    return (
        "HARDWARE VERIFICATION REPORT\n\n"
        "Configuration:\n"
        f"    Width       : {summary['word_width']}\n"
        f"    Architecture: {summary['architecture']}\n"
        f"    TCN M       : {summary['tcn_m']}\n"
        f"    CTCN M      : {summary['ctcn_m']}\n\n"
        "Verification:\n"
        f"    Dataset A vectors     : {summary['dataset_a_vectors']}\n"
        f"    Dataset A mismatches  : {summary['dataset_a_mismatches']}\n"
        f"    Dataset B vectors     : {summary['dataset_b_vectors']}\n"
        f"    Dataset B count valid : {summary['dataset_b_count_ok']}\n"
        f"    Hex readback verified : {summary['readback_verified']}\n\n"
        f"Status:\n    {summary['status']}\n"
    )
