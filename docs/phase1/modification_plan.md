# Phase 1 Modification Plan

1. **Upgrade `src/image_input.py`**: Add EXIF orientation correction, RGBA/transparency compositing onto white, CMYK/1-bit handling, SHA-256 input hash, format/dimension metadata dataclass, and reusable `sanitize_input_image`.
2. **Upgrade `src/sobel_gradient.py`**: Standardize to 2D correlation matching `sobel_gx.v` / `sobel_gy.v`, document convolution vs. correlation, add histogram & range/bit-width verification helpers.
3. **Upgrade `src/negation_methods.py`**: Add independent mathematical reference functions (`ref_exact`, `ref_ones_complement`, `ref_tcn`, `ref_ctcn`), support configurable `n_bits` (`11` and `32`), and separate bit-pattern (`uint`) vs signed (`int32`) outputs.
4. **Upgrade `src/edge_magnitude.py`**: Preserve raw 12-bit magnitude, validate overflow, support shared global normalization, clipping, and `>> 3` hardware-equivalent scaling (`shift8`).
5. **Upgrade `src/evaluation.py`**: Add `MRE`, `exact_mismatch_count`, `image_mae`, `edge_preservation`, explicit zero-reference exclusion reporting, and repeated-run timing/throughput measurement.
6. **Upgrade `src/proposed_improvement.py`**: Sweep all intermediate `m = 1..W-1` (`1..10` for 11-bit) + endpoints, add Pareto-front computation and multi-objective ranking, and generate all required plots (`psnr_vs_m`, `ssim_vs_m`, `mae_vs_m`, `mred_vs_m`, `quality_vs_complexity`, `pareto_front`).
7. **Create New Phase 1 Modules**:
   - `src/hardware_config.py`
   - `src/hardware_export.py`
   - `src/hardware_validation.py`
   - `src/experiment_manager.py`
   - `src/reproducibility.py`
   - `src/statistical_analysis.py`
   - `src/benchmark_suite.py`
   - `src/report_generator.py`
8. **Update `main.py`, `visualization.py`, `results_export.py`, and `app.py`**: Wire new modules while preserving all existing Flask routes and response contracts.
9. **Expand `tests/`**: Add `pytest` suites covering all 11 test categories (A–K) and run end-to-end verification.
10. **Complete `docs/phase1/` and `README.md`**.
