# Phase 1 Repository Audit

## 1. Scope of Inspection
Inspected all existing repository components prior to Phase 1 upgrades:
- `main.py`, `app.py`, `requirements.txt`, `README.md`, `Procfile`, `render.yaml`, `.gitignore`
- `src/`: `image_input.py`, `sobel_gradient.py`, `negation_methods.py`, `edge_magnitude.py`, `evaluation.py`, `proposed_improvement.py`, `visualization.py`, `results_export.py`
- `hardware/`: `rtl/*.v` (11 modules), `tb/*.v` (3 testbenches), `sim/run_all_vivado_sims.bat`, `verification/co_simulation.py`
- `tests/`: `test_negation_methods.py`, `test_web_api.py`
- `sample_images/`: `benchmark_house.png`, `circuit_pcb.png`, `reference_workflow.jpg`, `synthetic_test.png`, `texture_benchmark.png`
- `output/`: `images/`, `graphs/`, `csv/`

## 2. Findings

### 2.1 What Is Already Correct
1. **Four negation architectures** (`exact`, `ones_cpl`, `tcn`, `ctcn`) are implemented in `src/negation_methods.py` and mirrored in `hardware/rtl/neg_*.v`.
2. **Signed gradient precision**: `src/sobel_gradient.py` computes `Gx` and `Gy` in `int32` with `GX_KERNEL` and `GY_KERNEL` matching `hardware/rtl/sobel_gx.v` and `sobel_gy.v`, keeping 8-bit Sobel outputs within `[-1020, +1020]` (11-bit signed).
3. **Edge magnitude & shared normalization**: `src/edge_magnitude.py` passes `G >= 0` unchanged, applies approximate negation only for `G < 0`, sums `|Gx| + |Gy|` (12-bit unsigned range `[0, 2040]`), and normalizes all methods with a shared `global_max`.
4. **Flask web application (`app.py`)**: Provides `/` and `POST /api/process` with `sanitize_input_image` (EXIF, RGBA/transparency compositing) and RFC 8259 JSON sanitization (`make_json_safe`).
5. **Existing test suites**: `tests/test_negation_methods.py` (47 tests) and `tests/test_web_api.py` (10 tests) pass.

### 2.2 What Is Incomplete
1. **`image_input.py` vs `app.py` divergence**: `app.py` has `sanitize_input_image` (EXIF transpose, RGBA white-background compositing, CMYK/1-bit handling), while `src/image_input.py` lacks EXIF correction, transparent RGBA compositing, SHA-256 hashing, and structured metadata.
2. **Parameter sweep range**: `proposed_improvement.py` only sweeps `m = [0, 1, 2, 3, 4, 5]` instead of all intermediate `m ∈ {1, ..., W-1}` (i.e. `1..10` for 11-bit) plus endpoints, and lacks Pareto-front analysis and multi-objective ranking.
3. **Standalone 32-bit configuration**: `negation_methods.py` supports `n_bits` parameter, but `main.py` and tests do not yet run an independent 32-bit arithmetic experiment alongside the 11-bit image pipeline.
4. **Evaluation gaps in `evaluation.py`**: Missing `MRE` (Mean Relative Error), `exact_mismatch_count`, `edge_preservation` metric, `image_mae`, and computational throughput/latency benchmarking.
5. **Missing Phase 1 modules**: `hardware_config.py`, `hardware_export.py`, `hardware_validation.py`, `experiment_manager.py`, `benchmark_suite.py`, `reproducibility.py`, `statistical_analysis.py`, `report_generator.py`.
6. **Missing output directories**: `output/experiments/` and `output/hardware_reference/` (`pixels.hex`, `gradients_gx.hex`, `gradients_gy.hex`, `negation_inputs.hex`, `negation_expected.hex`, `magnitude_expected.hex`, `edge_expected.hex`, `manifest.json`, `hardware_config.json`, `intermediate_golden.csv`, `test_vectors.csv`).

### 2.3 What Is Inconsistent
1. **Convolution vs. Correlation in `sobel_gradient.py`**: `_HAS_SCIPY` uses `scipy.ndimage.convolve` (which flips the kernel, negating `Gx` and `Gy` relative to correlation `GX_KERNEL * patch`), whereas `hardware/rtl/sobel_gx.v` computes `pos_term - neg_term` = `(p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)`, which is **2D correlation** (unflipped kernel)! Because `Gx` is antisymmetric, flipping flips the sign of `Gx` and `Gy`, changing which pixels are negative! This must be documented and aligned so Python's gradient sign matches the RTL kernel orientation (`correlation`).
2. **Duplicate logic**: `app.py` duplicates image sanitization and chart plotting instead of calling shared `src/` helpers.
3. **CTCN `m=0` vs `m>0` documentation**: Clarified in `mathematical_audit.md` and `negation_equations.md`.

### 2.4 What Must Remain Unchanged
- `hardware/rtl/*.v` module interfaces and RTL files (strictly frozen during Phase 1).
- Existing Flask routes (`/` and `/api/process`) and JSON response keys consumed by the frontend.
- `Procfile`, `render.yaml`, `requirements.txt` (compatible with Render deployment).
