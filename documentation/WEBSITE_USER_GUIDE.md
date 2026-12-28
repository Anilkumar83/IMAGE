# Website User Guide

## Running Locally
1. **Start Flask API backend:**
   ```powershell
   python backend/app.py
   ```
   Runs on `http://127.0.0.1:5000`.
2. **Start React frontend (dev mode with `/api` proxy):**
   ```powershell
   cd frontend
   npm run dev
   ```
   Open `http://127.0.0.1:5173`.
3. **Production build (served directly by Flask):**
   ```powershell
   cd frontend
   npm run build
   cd ..
   python backend/app.py
   ```
   Open `http://127.0.0.1:5000`.

## Pages Overview
- **Home** — Research overview, 4 architecture cards, single-source-of-truth pipeline schematic.
- **Methodology** — Formal equations, bit-width contract, CTCN verification note, metrics & optimization rules.
- **Experiment Studio** — Upload or pick a sample, configure parameters, inspect all 8 maps + interactive wipe slider & difference heatmap.
- **Results** — Live Recharts bar charts, 4 metric cards, comparison table, CSV download.
- **Optimization** — Sweep `m`, filter by PSNR/SSIM constraints, Pareto scatter, best-config rationale, CSV download.
- **VLSI Export** — 6-step guided generation, automated validation table, JSON inspectors, individual & ZIP downloads.
- **Documentation** — Exact 10-file specification, HEX ordering diagram, REST API table.
