# Software Module Documentation

## Core Engine (`backend/src/`)
| Module | Responsibility | Key Entry Points |
|---|---|---|
| `image_input.py` | Content/format/size/dimension validation, EXIF transpose, SHA-256 | `load_image_from_bytes`, `load_image_from_path` |
| `preprocessing.py` | Alpha-compositing to RGB, aspect-preserving Lanczos resize | `convert_to_rgb`, `preprocess_image` |
| `grayscale.py` | ITU-R BT.601 8-bit grayscale conversion & stats | `rgb_to_grayscale`, `grayscale_stats` |
| `sobel_gradient.py` | Unflipped 3×3 Sobel correlation, range verification | `compute_sobel_gradients`, `verify_sobel_range` |
| `negation_methods.py` | All 4 negation methods, intermediates, scalar references | `apply_negation`, `compute_negation_intermediates`, `ref_*_scalar` |
| `edge_magnitude.py` | Negative-only negation, raw unsigned `|Gx|+|Gy|` | `compute_absolute_gradient`, `compute_raw_edge_magnitude` |
| `normalization.py` | Display scaling (`normalize`, `clip`, `shift8`), shared max | `normalize_for_display`, `normalize_all_shared` |
| `evaluation.py` | Arithmetic error & image quality (RFC 8259 lossless handling) | `evaluate_arithmetic_error`, `evaluate_image_pair`, `compute_ssim_safe` |
| `optimization.py` | Parameter sweep, Pareto frontier, deterministic tie-break | `run_parameter_sweep`, `compute_complexity_proxy` |
| `golden_reference.py` | Deterministic Dataset A & Dataset B dataclasses | `build_arithmetic_golden`, `build_full_image_golden` |

## Exporters (`backend/exporters/`)
- `hex_utils.py` — Fixed-width uppercase two's-complement formatting & SHA-256.
- `hardware_config_export.py` — `hardware_config.json`
- `test_vectors_export.py` — `test_vectors.csv`
- `input_hex_export.py` — `input_vectors.hex`
- `intermediate_export.py` — `intermediate_golden.csv`
- `expected_outputs_export.py` — `expected_outputs.hex`
- `manifest_export.py` — `manifest.json`
- `grayscale_pixels_export.py` — `grayscale_pixels.hex`
- `image_config_export.py` — `image_config.json`
- `expected_gx_gy_export.py` — `expected_gx_gy.hex`
- `expected_edge_export.py` — `expected_edge_magnitude.hex`

## Validators (`backend/validators/`)
- `arithmetic_validator.py` — Input range, boundaries, parameter `m`, independent scalar reference check, carry flags.
- `image_validator.py` — Array shapes, pixel bounds, Sobel `[-1020, +1020]`, raw magnitude `[0, 2040]`, `|Gx|+|Gy|` sum check.
- `format_validator.py` — JSON parse/keys, CSV header/columns, fixed-width uppercase HEX syntax & line counts.
- `package_validator.py` — Orchestrates file checks, SHA-256 manifest verification, and cross-file consistency checks.

## Services (`backend/services/`)
- `image_service.py` — Safe upload persistence & sample image resolution (no path traversal).
- `experiment_service.py` — Runs comparison & optimization pipelines; persists lightweight experiment records.
- `export_service.py` — Orchestrates all 10 exporters, runs validator, writes `README_VLSI_PACKAGE.md`, builds ZIP only when `can_download == True`.
