# Project Architecture

## Overview
The platform is structured as a single-source-of-truth scientific software system delivering:
1. **Python Scientific Engine (`backend/src/`)** — Deterministic image preprocessing, Sobel correlation, four negation architectures, L1 edge magnitude, shared display normalization, evaluation metrics, parameter optimization, and golden reference generation.
2. **Ten VLSI Exporters & Validators (`backend/exporters/`, `backend/validators/`)** — Produces the exact ten handoff files, verifies every value against independent bit-level scalar references, checks cross-file consistency and SHA-256 hashes, and blocks invalid ZIP downloads.
3. **Flask REST Backend (`backend/app.py`, `backend/services/`)** — Validates uploads strictly, persists safe experiment/export IDs, emits RFC 8259 strict JSON, and serves the compiled React SPA when built.
4. **React + TypeScript Research Website (`frontend/`)** — 7-page white academic laboratory UI built with Vite, Tailwind CSS, GSAP, Recharts, and Lucide icons.

## Data Flow

```text
User (Browser / API)
  -> React + TypeScript Website (frontend/)
  -> Flask REST API (backend/app.py)
  -> Image Validation & Preprocessing (image_input -> preprocessing -> grayscale)
  -> 3x3 Sobel Gradients (2D correlation, 11-bit signed [-1020, +1020])
  -> Four Negation Architectures (exact, ones_cpl, tcn, ctcn)
  -> Raw L1 Edge Magnitude (12-bit unsigned [0, 2040])
      ├──> Shared Display Normalization -> Metrics & Comparison UI
      ├──> Parameter Sweep & Pareto Analysis -> Optimization UI
      └──> Golden Reference Dataset -> 10 Exporters -> Validators -> Checksummed ZIP
```

## Explicit Scope Boundary
Our scope ends at validated golden reference files and ZIP delivery. Verilog/SystemVerilog RTL, testbenches, Vivado simulation/synthesis, and FPGA/ASIC physical design are strictly outside scope. Existing legacy files (`src/`, `main.py`, `app.py`, `hardware/`) remain untouched for backward compatibility.
