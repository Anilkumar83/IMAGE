# Testing Report — v2.0.0

All results below were **actually executed** in this workspace on 2026-12-28 (Python 3.11.9, pytest 8.3.4, Node v22.23.1, Vite 5.4.21).

## 1. Legacy Regression Test Suite
- **Command:** `python -m pytest tests/test_negation_methods.py tests/test_phase1_comprehensive.py -v`
- **Result:** **56 passed, 0 failed, 14 warnings** (matplotlib/pyparsing deprecations) in `12.31 s`.

## 2. New Backend Scientific Engine, 10 Exporters, Validators & REST API Suite
- **Command:** `python -m pytest backend/tests/test_backend_suite.py -v`
- **Result:** **10 passed, 0 failed, 14 warnings** in `4.66 s`.
- **Verified Coverage:**
  1. Exhaustive 11-bit (`-1024..+1023`, all 2,048 patterns) verification for `exact`, `ones_cpl`, `tcn` (`m = 0..11`), and `ctcn` (`m = 0..11`) vs. independent scalar ripple-carry references.
  2. Standalone 32-bit negation kept separate from the 11-bit Sobel datapath.
  3. Most-negative 11-bit unsigned `abs(-1024) == 1024` and max Sobel L1 magnitude `2040` in 12-bit unsigned.
  4. Sobel synthetic step (`+1020`, `0`) and flat (`0`, `0`) gradient checks.
  5. Upload hardening (empty payload, fake content, disallowed extension, `< 3×3` tiny image rejected; RGBA transparent composited onto white).
  6. Deterministic optimization sweep (strict lossless threshold selects `ctcn(m=1)`; `PSNR >= 30 & SSIM >= 0.95` selects lowest complexity proxy `0.5`).
  7. Deterministic golden reference generation (`seed=42`).
  8. Combined 10-file ZIP generation, extraction, re-parsing, HEX width/line-count checks, CSV-vs-HEX alignment, and zero-local-path manifest verification.
  9. Mode A (`arithmetic`, 6 files) and Mode B (`full_image`, 6 files) export modes.
  10. Full Flask REST API lifecycle (`/api/health`, `/api/samples`, `/api/image/upload`, `/api/experiment/compare`, `/api/experiment/results/<id>`, `/api/optimization/run`, `/api/export/combined`, `/status`, `/manifest`, `/validation`, `/files/<name>`, `/download`, path-traversal block, strict RFC 8259 JSON).

## 3. Frontend Type-Check & Production Build
- **Command:** `cd frontend && npm.cmd run build` (`tsc && vite build`)
- **Result:** **0 TypeScript errors, built in 10.13 s** (`2184 modules transformed`).
  - `dist/index.html`: `0.85 kB`
  - `dist/assets/index-CYFt7sJU.css`: `24.07 kB`
  - `dist/assets/index-D8DZ8x0k.js`: `710.83 kB` (warning: chunk > 500 kB due to Recharts/GSAP bundling; functional optimization opportunity)

## 4. Live Server End-to-End Smoke Test
- **Command:** `python scripts/e2e_smoke_test.py`
- **Result:** **`LIVE_E2E_PASSED`**
  - Health: `ok` (`v2.0.0`)
  - SPA HTML served by Flask: `854 bytes`
  - Samples listed: `5`
  - Comparison experiment (`benchmark_house.png`, 128px): `exp_20261228T164014Z_10a98378` (`17.34 ms`)
  - Optimization sweep: `ctcn(m=0)` (meets constraints)
  - Combined 10-file export ZIP download: `vlsi_20261228T164014Z_c4aae980` (`12 archive entries`, `65,136 bytes`)

## 5. Sample Validated 10-File VLSI Package
- **Command:** `python scripts/generate_sample_package.py` (equivalent executed inline)
- **Location:** `examples/validated_vlsi_package/`
- **Status:** **`PASS`** — `vlsi_20261228T163343Z_4c646bcc_combined.zip` (`172,100 bytes`), all 10 required files + `README_VLSI_PACKAGE.md` + `validation_report.json`.

## 6. Known Limitations & Items Not Verified
- **Base IEEE paper PDF:** Not present in repository; CTCN `x_low == 0` condition is mathematically derived and flagged explicitly in docs and UI until verified against the source paper text.
- **Visual browser automation / mobile screenshot QA:** Interactive browser rendering was not visually inspected with a headless browser in this session; Vite build, SPA HTML serving, and all API contracts passed.
- **Hardware / FPGA / ASIC:** Explicitly out of scope; zero Verilog/Vivado/area/power/timing claims are made.
