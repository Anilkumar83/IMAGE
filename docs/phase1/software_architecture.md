# Phase 1 Software Architecture

## Module Responsibilities (`src/`)
| Module | Responsibility |
|---|---|
| `image_input.py` | Image loading, EXIF orientation, RGBA/transparency compositing, 8-bit grayscale conversion, Lanczos resizing, SHA-256 & `ImageMetadata`. |
| `sobel_gradient.py` | 3×3 Sobel `Gx`/`Gy` 2D correlation matching RTL orientation, range verification (`[-1020, +1020]`), histograms, `int32` intermediate storage. |
| `negation_methods.py` | Vectorized implementations (`exact`, `ones_cpl`, `tcn`, `ctcn`) for configurable `n_bits` (`11`, `32`) + independent scalar bit-level reference functions. |
| `edge_magnitude.py` | Positive-gradient bypass, negative-gradient negation, `|Gx| + |Gy|` (12-bit unsigned), overflow checks, and consistent normalization (`normalize`, `clip`, `shift8`). |
| `evaluation.py` | Arithmetic errors (MAE, MSE, min/max, MRE, MRED with explicit zero-exclusion count, mismatch count), image quality (MSE, MAE, PSNR, SSIM, edge F1), and Python runtime benchmarks. |
| `proposed_improvement.py` | Full `m = 1..10` (+ `0`, `11`) sweep, Pareto frontier (`is_pareto_optimal`), multi-objective selection, and real-value plots. |
| `hardware_config.py` | Validated `HardwareConfig` dataclass defining the software-to-hardware interface contract. |
| `hardware_export.py` | Exports Dataset A (standalone arithmetic `.hex` + CSV) and Dataset B (image-stream `.hex` + CSV) + `manifest.json` with SHA-256 and read-back verification. |
| `hardware_validation.py` | Validates exported hardware reference files against scalar bit-level references and formats `HARDWARE VERIFICATION REPORT`. |
| `experiment_manager.py` | Non-destructive experiment archiving in `output/experiments/history/<exp_id>/`. |
| `reproducibility.py` | Records git commit hash, Python/NumPy versions, and deterministic seed. |
| `statistical_analysis.py` | Cross-image statistical aggregation for benchmark runs. |
| `benchmark_suite.py` | Repeatable benchmark runner across `sample_images/` exporting `benchmark_summary.csv`. |
| `report_generator.py` | Generates factual markdown verification reports from executed metrics. |
| `visualization.py` | Saves edge maps, comparison grids, difference maps, and bar charts. |
| `results_export.py` | Exports CSV tables and console summaries. |
