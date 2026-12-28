# Changelog

## v2.0.0 — 2026-12-28
- Completed full repository audit (`PROJECT_AUDIT.md`, `IMPLEMENTATION_STATUS.md`, `TECHNICAL_DECISIONS.md`).
- Built modular `backend/src/` scientific engine (strict upload validation, preprocessing, grayscale, Sobel, 4 negation models with intermediate breakdown, raw edge magnitude, shared normalization, RFC 8259 metrics, deterministic optimization, golden reference generator).
- Built all 10 VLSI file exporters (`backend/exporters/`), 4 automated validators (`backend/validators/`), and gated ZIP packaging service (`backend/services/export_service.py`).
- Fixed boolean-vs-int serialization bug in JSON sanitizer (`isinstance(bool, int)` trap).
- Built structured Flask REST API (`backend/app.py`) with 14+ endpoints and path-traversal protection.
- Built 7-page React + TypeScript + Vite + Tailwind CSS + GSAP + Recharts + Lucide research website (`frontend/`).
- Generated validated 10-file sample package at `examples/validated_vlsi_package/`.
- Preserved legacy `src/`, `main.py`, `app.py`, `sample_images/`, `output/`, and `hardware/` untouched.
