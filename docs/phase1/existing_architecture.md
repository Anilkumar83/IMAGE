# Existing System Architecture

## 1. Software Pipeline (`main.py` & `src/`)
1. **Input (`image_input.py`)**: `load_image` → `to_grayscale` → `resize_image` (Lanczos, `max_dim=512`) → `uint8` array.
2. **Gradient (`sobel_gradient.py`)**: `compute_sobel_gradients` computes `Gx, Gy` (`int32`) with `reflect` border padding.
3. **Negation (`negation_methods.py`)**: `apply_negation` dispatches `exact`, `ones_cpl`, `tcn`, `ctcn` with `n_bits=11`, `m`.
4. **Magnitude (`edge_magnitude.py`)**: `compute_absolute_value` (`G < 0` negated, `G >= 0` bypassed) → `compute_edge_magnitude` (`|Gx| + |Gy|`) → `normalize_magnitude` (`normalize` with shared `global_max` or `clip`).
5. **Evaluation (`evaluation.py`)**: `evaluate_negation_error` (arithmetic metrics on negative gradients) & `evaluate_image_quality` (MSE, PSNR, SSIM, max diff vs exact).
6. **Optimization (`proposed_improvement.py`)**: `sweep_m_values` → `select_best_ctcn` → plots & CSV export.
7. **Visualization & Export (`visualization.py`, `results_export.py`)**: PNGs and CSVs in `output/`.

## 2. Web Interface (`app.py`)
- Flask server exposing `GET /` (single-page HTML/JS dashboard) and `POST /api/process` (accepts `image_file` or `sample_name`, `m_tcn`, `m_ctcn`, `max_dim`, `norm_mode`).
- Returns JSON with `status`, `time_ms`, `img_stats`, `gradient_stats`, `images` (base64 PNGs), `summary_table`, `best_config`, `charts`, `sweep_records`.

## 3. Existing Hardware Interface (`hardware/rtl/`) — Read-Only Reference
- `pixel_interface.v`: 8-bit unsigned raster pixel stream → 3×3 window (`p00..p22`).
- `sobel_gx.v`: `gx = (p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)` (11-bit signed).
- `sobel_gy.v`: `gy = (p20 + 2*p21 + p22) - (p00 + 2*p01 + p02)` (11-bit signed).
- `neg_exact.v`, `neg_ones_cpl.v`, `neg_tcn.v`, `neg_ctcn.v`: 11-bit signed negation units.
- `abs_val.v`: `method_sel` (`00`=exact, `01`=ones_cpl, `10`=tcn, `11`=ctcn); bypasses `in_grad[WIDTH-1] == 0`.
- `edge_magnitude.v`: 12-bit unsigned `abs_gx + abs_gy`.
- `norm_output.v`: `norm_mode=0` clips `>255` to `255`; `norm_mode=1` divides by 8 (`mag_in[10:3]`).
- `edge_detector_top.v`: Registered output stage (`valid_out`, `edge_pixel_out`) + combinational taps (`gx_out`, `gy_out`, `mag_raw_out`).
