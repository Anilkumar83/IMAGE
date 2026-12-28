# Phase 1 Verification Report

## 1. Automated Test Execution
- **Command:** `python -m pytest tests/test_negation_methods.py tests/test_phase1_comprehensive.py -v`
- **Result:** **56 passed, 0 failed, 0 skipped** in **4.53 s** (Python 3.14.7, pytest 9.2.0).
- **Coverage:**
  - Exhaustive verification of all **2,048** 11-bit signed bit patterns against independent scalar bit-by-bit reference functions (`exact`, `ones_cpl`, `tcn`, `ctcn` for `m ∈ {0, 1, 2, 5, 10, 11}`).
  - Standalone 32-bit negation verification.
  - Sobel 2D correlation alignment with RTL `sobel_gx.v` / `sobel_gy.v`.
  - Image preprocessing (RGBA transparency, BMP, Lanczos resize, SHA-256).
  - Edge magnitude overflow & normalization modes (`normalize`, `clip`, `shift8`).
  - Evaluation metrics, small/constant SSIM, full `m = 0..11` sweep, Pareto frontier.
  - Hardware export `.hex` read-back verification & Flask API regression tests.

## 2. End-to-End Pipeline & Benchmark Execution
- **Command:** `python main.py --no_display --no_verify --benchmark`
- **Single-Image (`benchmark_house.png`, `225×143`):**
  - `One's Complement (m=0)`: `MAE=1.0000`, `MRED=0.1631`, `PSNR=55.43 dB`, `SSIM=0.9994`
  - `Truncated-Carry (TCN, m=2)`: `MAE=0.9218`, `MRED=0.0750`, `PSNR=54.99 dB`, `SSIM=0.9993`
  - `Corrected TCN (CTCN, m=2)`: `MAE=0.0000`, `MRED=0.0000`, `PSNR=∞`, `SSIM=1.0000`
- **Hardware Reference Package (`output/hardware_reference/`):**
  - Dataset A vectors: `284` (`0` mismatches)
  - Dataset B vectors: `32,175` (count valid: `True`, hex readback verified: `True`)
  - Status: **`PASS`**
- **Benchmark Suite (`output/csv/benchmark_summary.csv`):** `15` rows exported across all 5 sample images.
