# Evaluation Metrics

## Level A — Arithmetic Negation Error (Negative Gradients Only)
- **MAE:** Mean of `|approx - exact|`
- **MSE:** Mean of `(approx - exact)^2`
- **Max Abs Error / Min / Max Error**
- **Error Rate:** Fraction of samples with `approx != exact`
- **MRE & MRED:** Mean signed and absolute relative error (zero-value exact denominators explicitly excluded and counted in `mred_zero_excluded_count`)

## Level B — Image Quality Metrics (Display-Normalized, Shared `global_max`)
- **MAE / MSE (image)**
- **PSNR (dB):** `10 * log10(255^2 / MSE)`. When `MSE == 0`, returns `psnr_db = null`, `is_lossless = true`, `psnr_display = "∞ (Lossless)"` in strict RFC 8259 JSON.
- **SSIM:** Safe for small (`< 11px`) and constant images (`1.0` when identical).
- **Max Pixel Diff & Raw Magnitude Max Diff:** Both reported side-by-side so normalization amplification (e.g. `texture_benchmark.png` with `global_max=36`) is transparent.
- **Edge F1 / Precision / Recall:** Binary edge preservation at threshold `30`.
