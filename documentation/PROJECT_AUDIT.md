# Project Audit — Approximate Negation Based Image Edge Detection

> **Date:** 2026-12-28  
> **Git Baseline:** `4f1cf10` (`main` branch, clean except untracked `.jetro/`)  
> **Scope Notice:** Per Master Engineering Prompt, **our scope is exclusively the Python scientific engine, Flask backend APIs, React + TypeScript research website, and the ten validated VLSI handoff files**. We will **not** develop or modify Verilog RTL, testbenches, Vivado simulations, FPGA, or ASIC implementations. Existing `hardware/` files are preserved untouched as historical reference only.

## 1. Repository Architecture (Existing State)

```text
image_process/
├── main.py                      # CLI Phase 1 pipeline runner
├── app.py                       # Monolithic 1,222-line Flask + inline HTML/JS dashboard
├── requirements.txt             # Python dependencies (no pytest/flask-cors listed)
├── Procfile / render.yaml       # Render deployment config for legacy app.py
├── README.md / Project.md       # Project documentation & roadmap
├── src/                         # 16 Python scientific & export modules
│   ├── image_input.py
│   ├── sobel_gradient.py
│   ├── negation_methods.py
│   ├── edge_magnitude.py
│   ├── evaluation.py
│   ├── proposed_improvement.py
│   ├── visualization.py
│   ├── results_export.py
│   ├── hardware_config.py
│   ├── hardware_export.py
│   ├── hardware_validation.py
│   ├── experiment_manager.py
│   ├── benchmark_suite.py
│   ├── reproducibility.py
│   ├── statistical_analysis.py
│   └── report_generator.py
├── tests/                       # 56 pytest tests (all pass) + 1 live-server script
│   ├── test_negation_methods.py
│   ├── test_phase1_comprehensive.py
│   └── test_web_api.py
├── sample_images/               # 5 benchmark images
├── output/                      # Generated CSVs, graphs, images, experiments, hardware_reference/
├── docs/phase1/                 # 13 Phase 1 markdown reports
└── hardware/                    # Out of scope (preserved untouched)
```

## 2. Classification of Existing Features

| Category | Feature / File | Status Classification | Notes |
|---|---|---|---|
| **Negation Core** | `src/negation_methods.py` (`exact`, `ones_cpl`, `tcn`, `ctcn`) | **Implemented, requires paper verification** | All 56 pytest tests pass including exhaustive 2,048 11-bit checks vs. internal scalar reference. **However**, base IEEE paper PDF is missing from the repo; `ctcn` exactness (`carry_out = (x_low == 0)`) makes `CTCN(m>=1)` mathematically exact, while `README.md` line 175 still states `x_low != 0`. |
| **Sobel Operator** | `src/sobel_gradient.py` | **Correct and reusable** | 2D correlation (`use_correlation=True`), standard 3×3 kernels, `reflect` or `constant` borders, `[-1020, +1020]` range verification. |
| **Image Ingestion** | `src/image_input.py` | **Correct and reusable** (needs size/content hardening) | EXIF correction, RGBA white-background compositing, Lanczos resize, SHA-256. Missing strict max file-size/dimension/magic-byte checks for web uploads. |
| **Edge Magnitude & Norm** | `src/edge_magnitude.py` | **Correct and reusable** | Positive pass-through, negative-only approx negation, `|Gx|+|Gy|` in `[0, 2040]` (12-bit unsigned), shared `global_max` normalization (`normalize`, `clip`, `shift8`). Note: `texture_benchmark.png` has `global_max=36`, causing 7.08× amplification of raw errors in display-normalized PSNR (`21.79 dB` for TCN m=2) — mathematically expected, not a bug. |
| **Evaluation Metrics** | `src/evaluation.py` | **Correct and reusable** | MAE, MSE, MRE, MRED (explicit zero-exclusion count), error rate, PSNR, SSIM (small/constant-safe), Edge F1/precision/recall, runtime benchmark. |
| **Optimization** | `src/proposed_improvement.py` | **Implemented but requires validation & refinement** | Sweeps `m=0..11`, Pareto frontier, deterministic selection. Note: `psnr_finite = 999.0` magic cap affects `quality_per_cost` ranking when multiple configs are lossless; `main.py` sweeps `0..11` while `app.py` only sweeps `0..5`. |
| **Reproducibility** | `src/experiment_manager.py`, `src/reproducibility.py` | **Correct and reusable** | Unique IDs, non-destructive history archiving. Minor bug: `configuration.json` serialized `"use_correlation": 1` (not `true`). |
| **Hardware Export** | `src/hardware_export.py`, `src/hardware_config.py`, `src/hardware_validation.py` | **Partially implemented / incorrect filenames & schemas** | Exports to `output/hardware_reference/` with **legacy filenames** (`negation_inputs.hex`, `negation_expected.hex`, `pixels.hex`, `gradients_gx.hex`, `gradients_gy.hex`, `magnitude_expected.hex`, `edge_expected.hex`). Does **not** produce the required ten filenames (`input_vectors.hex`, `expected_outputs.hex`, `grayscale_pixels.hex`, `image_config.json`, `expected_gx_gy.hex`, `expected_edge_magnitude.hex`). Also exports **display-normalized** `edge_expected.hex` and `main.py` exports `ctcn_m=2` while `best_configuration.csv` picked `ctcn_m=1`. |
| **Web Backend** | `app.py` (1,222 lines) | **Partially implemented / monolithic** | Only exposes `/` and `/api/process` with inline HTML/CSS/JS string template. Missing structured REST endpoints (`/api/image/upload`, `/api/experiment/run`, `/api/experiment/compare`, `/api/optimization/run`, `/api/export/*`, `/api/health`), ZIP packaging, export IDs, CORS, and safe validation gating. Uses hardcoded `999.0` for `Infinity`. |
| **Frontend** | Inline HTML/JS inside `app.py` | **Missing React + TypeScript frontend** | No `frontend/` directory, no `package.json`, no React/Vite/Tailwind/GSAP/Recharts/Lucide setup. |
| **Documentation** | `docs/phase1/*.md`, `README.md`, `Project.md` | **Partially outdated / incomplete** | `README.md` contradicts code on CTCN condition; missing the 15 required target docs in `documentation/`. |
| **Tests** | `tests/test_negation_methods.py`, `tests/test_phase1_comprehensive.py`, `tests/test_web_api.py` | **Good baseline (56/56 passing)** | Missing unit tests for the 10 new exporters, validators, ZIP packaging, Flask REST API suite, and frontend/E2E verification. |
| **Legacy Hardware** | `hardware/` (11 `.v`, 3 TBs, `.bat`, `co_simulation.py`) + root `xvlog.*`/`xelab.*` | **Out of scope** | Preserved untouched. Will not be expanded or claimed as verified hardware. |

## 3. Baseline Verification Executed

- **Command:** `python -m pytest tests/test_negation_methods.py tests/test_phase1_comprehensive.py -v`
- **Result:** **56 passed, 14 warnings (matplotlib/pyparsing deprecations), 0 failed** in `12.31 s` (Python `3.11.9`, pytest `8.3.4`).
- **Diagnostic Executed:** Independently verified `texture_benchmark.png` anomaly:
  - Raw magnitude ranges: `exact [0, 36]`, `ones_cpl [0, 36]`, `tcn(m=2) [0, 36]`, `ctcn(m=2) [0, 36]`.
  - Raw max magnitude diff: `ones_cpl = 2`, `tcn(m=2) = 8`.
  - Because `global_max = 36`, display scaling factor is `255 / 36 = 7.0833`, turning `8` into `round(8 * 7.0833) = 57` pixel diff and PSNR `21.79 dB`. Confirmed mathematically expected behavior of `global_max` linear normalization on low-contrast images.

## 4. Scientific Correctness Risks & Blockers

1. **CRITICAL — Missing IEEE Base Paper Source:** No PDF or text excerpt of *"Analytical Error Evaluation and Hardware Implementation of Approximate Negation Circuits for Image Edge Detection"* is stored in the repository.
   - Under `carry_out = (x_low == 0)`, `CTCN(m)` is **mathematically exact** for all `m >= 1` on `[-1023, +1023]` (since `~0_m + 1 = 2^m` produces a carry out of bit `m-1` iff `x_low == 0`).
   - Meanwhile, `README.md` line 175 states `c_out = 1 if the low m bits of x are non-zero`.
   - We MUST flag this clearly in `documentation/`, `MATHEMATICAL_SPECIFICATION.md`, and the website Methodology page — and NOT silently alter the formula or invent a different equation. If the user provides the base paper PDF/equation, we can immediately verify and adjust if needed.
2. **Legacy `edge_expected.hex` Confusion:** The existing `output/hardware_reference/edge_expected.hex` stores **display-normalized** 8-bit pixels rather than raw 12-bit edge magnitudes. The new 10-file VLSI package strictly separates raw 12-bit `expected_edge_magnitude.hex` from display-normalized PNGs.
3. **`ctcn_m` Export Drift:** `main.py` passed `m_ctcn=2` instead of `best_config['m']=1` when exporting `hardware_config.json`.
4. **Corner Case `-1024` in 11-bit Signed Arithmetic:** `|-1024| = +1024` cannot fit in 11-bit signed `[-1024, +1023]`, so 11-bit exact negation wraps to `-1024` (`0x400`), which as 11-bit **unsigned** equals `+1024`. Standard 8-bit Sobel gradients are bounded in `[-1020, +1020]`, so `-1024` never occurs in the image pipeline, but standalone 11-bit arithmetic vectors include and explicitly document it.
5. **JSON `Infinity` Handling:** `app.py` converts `float('inf')` to `999.0`, which could mislead users if not flagged as lossless (`is_lossless: true`, `psnr: null`, `psnr_display: "∞"`).

## 5. Ten-File VLSI Export Readiness Assessment

| # | Required File | Existing Equivalent | Status | Gap to Close |
|---|---|---|---|---|
| 1 | `hardware_config.json` | `output/hardware_reference/hardware_config.json` | Partial | Add schema version, overflow/rounding/gradient/magnitude conventions, provenance; remove local paths. |
| 2 | `test_vectors.csv` | `output/hardware_reference/test_vectors.csv` | Partial | Standardize schema (`vector_id`, `input_value`, `bit_width`, `method`, `parameter_m`, `expected_exact`, `expected_approximate`, `expected_error`, hex & carry columns). |
| 3 | `input_vectors.hex` | `negation_inputs.hex` | Rename + upgrade | Fixed-width uppercase two's-complement HEX with validation. |
| 4 | `intermediate_golden.csv` | `output/hardware_reference/intermediate_golden.csv` | Partial | Include carry-out flag, low/high split, TCN raw, correction term, signed/unsigned columns clearly documented. |
| 5 | `expected_outputs.hex` | `negation_expected.hex` | Rename + upgrade | Fixed-width signed two's-complement arithmetic output HEX matching `test_vectors.csv`. |
| 6 | `manifest.json` | `output/hardware_reference/manifest.json` | Partial | Add project name, schema/export version, safe image ID, full counts, sizes, SHA-256 for all 10 files, assumptions, no local paths. |
| 7 | `grayscale_pixels.hex` | `pixels.hex` | Rename + upgrade | Fixed-width 8-bit row-major pixel HEX. |
| 8 | `image_config.json` | Missing | **Missing** | New exporter with width, height, depth, format, color model, ordering, border policy, Sobel convention, gradient/mag widths, image ID, schema version. |
| 9 | `expected_gx_gy.hex` | `gradients_gx.hex` + `gradients_gy.hex` | **Missing unified file** | Interleaved signed 11-bit two's-complement HEX (documented explicit ordering: `Gx` line then `Gy` line per row-major pixel, 2×H×W lines). |
| 10 | `expected_edge_magnitude.hex` | `magnitude_expected.hex` | Rename + upgrade | Raw 12-bit unsigned `|Gx|+|Gy|` HEX (never display-normalized). |

## 6. Frontend Readiness Assessment

- **Existing UI:** Inline HTML template inside `app.py` (dark theme, static matplotlib PNG charts, single page, no VLSI export center, no routing, no component library).
- **Target UI:** Dedicated `frontend/` built with **React + TypeScript + Vite + Tailwind CSS + GSAP + Recharts + Lucide icons**, crisp white academic research lab aesthetic, 7 full pages (`Home`, `Methodology`, `Experiment Studio`, `Results & Comparison`, `Parameter Optimization`, `VLSI Export Center`, `Documentation`).
- **Status:** Missing — to be scaffolded and built in Checkpoints 4–6 after backend & 10-file export engine are verified.

## 7. Prioritized Development Plan & Exact First Files to Create/Modify

1. **Checkpoint 1 (Complete):** `documentation/PROJECT_AUDIT.md`, `documentation/IMPLEMENTATION_STATUS.md`, `documentation/TECHNICAL_DECISIONS.md`.
2. **Checkpoint 2 (Scientific Engine):** Create `backend/config.py`, `backend/src/` reusing & enhancing verified `src/` logic (keeping legacy `src/` & `main.py` intact for backward compatibility): `image_input.py`, `preprocessing.py`, `grayscale.py`, `sobel_gradient.py`, `negation_methods.py`, `edge_magnitude.py`, `normalization.py`, `evaluation.py`, `optimization.py`, `golden_reference.py`. Add comprehensive unit/math tests.
3. **Checkpoint 3 (Ten VLSI Exporters & Validators):** Create `backend/exporters/` (all 10 exporters), `backend/validators/` (`arithmetic_validator.py`, `image_validator.py`, `format_validator.py`, `package_validator.py`), `backend/services/export_service.py`, ZIP packaging with package `README.md`, and `examples/validated_vlsi_package/`. Run export/validation tests.
4. **Checkpoint 4–6 (Flask API + React Website):** Create `backend/app.py` + `backend/services/{image_service,experiment_service}.py` exposing all REST APIs, and `frontend/` (React + TS + Vite + Tailwind + GSAP + Recharts + Lucide) with all 7 pages.
5. **Checkpoint 7–8 (Integration, E2E, Docs):** Wire React <-> Flask (Vite dev proxy + production static serving), run full pytest + frontend build + live E2E ZIP extraction/re-parse test, write complete `documentation/` suite (15 documents).
