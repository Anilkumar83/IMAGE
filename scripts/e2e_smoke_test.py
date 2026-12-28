"""Live end-to-end smoke test: starts Flask serving frontend/dist, exercises APIs & ZIP download."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
import urllib.request
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "http://127.0.0.1:5000"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _get(path: str) -> bytes:
    with _OPENER.open(f"{BASE}{path}", timeout=10) as resp:
        assert resp.status == 200, f"GET {path} -> {resp.status}"
        return resp.read()


def _post_json(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with _OPENER.open(req, timeout=20) as resp:
        assert resp.status in (200, 201), f"POST {path} -> {resp.status}"
        raw = resp.read().decode("utf-8")
        assert ": Infinity" not in raw and ": NaN" not in raw
        return json.loads(raw)


def main() -> None:
    proc = subprocess.Popen(
        [sys.executable, os.path.join(REPO_ROOT, "backend", "app.py")],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        # Wait for server to bind
        last_err = None
        for _ in range(40):
            try:
                health = json.loads(_get("/api/health").decode("utf-8"))
                if health.get("status") == "ok":
                    break
            except Exception as exc:
                last_err = exc
                time.sleep(0.5)
        else:
            out, err = proc.communicate(timeout=2) if proc.poll() is not None else (b"", b"")
            raise RuntimeError(
                f"Flask backend failed to start within timeout. poll={proc.poll()} last_err={last_err!r} stderr={err.decode('utf-8', errors='replace')[:800]}"
            )

        html = _get("/").decode("utf-8")
        assert "Approx" in html or '<div id="root">' in html

        samples = json.loads(_get("/api/samples").decode("utf-8"))
        assert len(samples["samples"]) >= 1

        exp = _post_json("/api/experiment/compare", {
            "sample_name": "benchmark_house.png",
            "method": "ctcn",
            "m_tcn": 2,
            "m_ctcn": 2,
            "max_dim": 128,
            "norm_mode": "normalize",
        })
        assert len(exp["comparison_table"]) == 4

        opt = _post_json("/api/optimization/run", {
            "sample_name": "benchmark_house.png",
            "m_min": 0,
            "m_max": 11,
            "max_dim": 128,
            "psnr_threshold": 30,
            "ssim_threshold": 0.95,
        })
        assert opt["best_configuration"]["meets_constraints"] is True

        ex = _post_json("/api/export/combined", {
            "sample_name": "benchmark_house.png",
            "method": "ctcn",
            "parameter_m": 2,
            "bit_width": 11,
            "max_dim": 128,
            "random_count": 64,
            "random_seed": 42,
        })
        assert ex["status"] == "PASS" and ex["can_download"] is True
        eid = ex["export_id"]

        zip_bytes = _get(f"/api/export/{eid}/download")
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = sorted(zf.namelist())
        expected_10 = {
            "hardware_config.json",
            "test_vectors.csv",
            "input_vectors.hex",
            "intermediate_golden.csv",
            "expected_outputs.hex",
            "manifest.json",
            "grayscale_pixels.hex",
            "image_config.json",
            "expected_gx_gy.hex",
            "expected_edge_magnitude.hex",
        }
        assert expected_10.issubset(set(names)), f"Missing files: {expected_10 - set(names)}"
        print("LIVE_E2E_PASSED")
        print(f"  Health     : {health['status']} (v{health['software_version']})")
        print(f"  SPA HTML   : {len(html)} bytes")
        print(f"  Samples    : {len(samples['samples'])}")
        print(f"  Experiment : {exp['experiment_id']} ({exp['processing_time_ms']} ms)")
        print(f"  Best Opt   : {opt['best_configuration']['method']}(m={opt['best_configuration']['m']})")
        print(f"  Export ID  : {eid} ({len(names)} archive entries, {len(zip_bytes)} bytes)")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
