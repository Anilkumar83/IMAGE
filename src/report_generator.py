"""
Module: report_generator.py
===========================
Generates structured markdown verification & completion summaries from
actually executed results (no fabricated figures).
"""

from __future__ import annotations
import os
import pandas as pd


def generate_phase1_verification_markdown(
    output_path: str,
    hw_summary: dict,
    benchmark_agg_df: pd.DataFrame,
    test_summary: dict | None = None,
) -> str:
    """Write a factual verification report to *output_path*."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    lines = [
        "# Phase 1 Verification Report",
        "",
        "## 1. Software-to-Hardware Reference Validation",
        f"- **Status:** {hw_summary['status']}",
        f"- **Word Width:** {hw_summary['word_width']} bits (signed two's complement)",
        f"- **Architecture:** `{hw_summary['architecture']}` (TCN `m={hw_summary['tcn_m']}`, CTCN `m={hw_summary['ctcn_m']}`)",
        f"- **Dataset A Vectors:** {hw_summary['dataset_a_vectors']} (Mismatches vs scalar bit reference: {hw_summary['dataset_a_mismatches']})",
        f"- **Dataset B Vectors:** {hw_summary['dataset_b_vectors']} (Count valid: {hw_summary['dataset_b_count_ok']})",
        f"- **Hex Readback Verified:** {hw_summary['readback_verified']}",
        "",
        "## 2. Cross-Image Benchmark Summary",
    ]
    if not benchmark_agg_df.empty:
        lines.append("")
        lines.append(benchmark_agg_df.to_markdown(index=False))
    if test_summary:
        lines.extend([
            "",
            "## 3. Automated Test Execution",
            f"- **Command:** `{test_summary.get('command', 'python -m pytest tests/ -v')}`",
            f"- **Passed:** {test_summary.get('passed', 'N/A')}",
            f"- **Failed:** {test_summary.get('failed', 'N/A')}",
            f"- **Skipped:** {test_summary.get('skipped', 'N/A')}",
        ])

    content = "\n".join(lines) + "\n"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[report_generator] Saved → '{output_path}'")
    return content
