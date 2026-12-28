"""
Module: experiment_manager.py
=============================
Structured experiment metadata & non-destructive archiving in `output/experiments/`.
Each run gets a unique experiment ID and is archived under `history/<exp_id>/`
so previous experiment records are preserved.
"""

from __future__ import annotations
from datetime import datetime, timezone
import json
import os
import uuid
import numpy as np

from reproducibility import get_environment_info


def _json_sanitize(obj):
    if isinstance(obj, dict):
        return {str(k): _json_sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_sanitize(v) for v in obj]
    if isinstance(obj, (float, np.floating)):
        if np.isinf(obj):
            return "Infinity" if obj > 0 else "-Infinity"
        if np.isnan(obj):
            return "NaN"
        return float(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return _json_sanitize(obj.tolist())
    return obj


def save_experiment_record(
    output_experiments_dir: str,
    image_metadata: dict,
    config: dict,
    metrics: dict,
    execution_time_s: float,
    repo_dir: str | None = None,
    seed: int = 42,
) -> dict:
    """
    Create a unique experiment record and save:
      - output/experiments/history/<exp_id>/experiment_metadata.json
      - output/experiments/history/<exp_id>/configuration.json
      - output/experiments/history/<exp_id>/execution_log.json
    and update the latest pointers in `output/experiments/`.
    """
    os.makedirs(output_experiments_dir, exist_ok=True)
    ts = datetime.now(timezone.utc)
    exp_id = f"exp_{ts.strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"

    hist_dir = os.path.join(output_experiments_dir, "history", exp_id)
    os.makedirs(hist_dir, exist_ok=True)

    env = get_environment_info(repo_dir=repo_dir, seed=seed)

    metadata = {
        "experiment_id": exp_id,
        "timestamp_utc": ts.isoformat(),
        "input_image": image_metadata,
        "environment": env,
        "execution_time_seconds": round(float(execution_time_s), 6),
        "metrics": _json_sanitize(metrics),
    }
    config_doc = {
        "experiment_id": exp_id,
        "timestamp_utc": ts.isoformat(),
        "configuration": _json_sanitize(config),
    }
    exec_log = {
        "experiment_id": exp_id,
        "timestamp_utc": ts.isoformat(),
        "status": "completed",
        "execution_time_seconds": round(float(execution_time_s), 6),
        "notes": "Deterministic Phase 1 Python execution",
    }

    for target_dir in (hist_dir, output_experiments_dir):
        with open(os.path.join(target_dir, "experiment_metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)
        with open(os.path.join(target_dir, "configuration.json"), "w", encoding="utf-8") as f:
            json.dump(config_doc, f, indent=2)
        with open(os.path.join(target_dir, "execution_log.json"), "w", encoding="utf-8") as f:
            json.dump(exec_log, f, indent=2)

    print(f"[experiment_manager] Recorded '{exp_id}' → '{hist_dir}'")
    return metadata
