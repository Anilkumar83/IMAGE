# Experiment Methodology

1. **Deterministic Preprocessing**: Every input image is sanitized (EXIF-corrected, alpha-composited onto white, converted to 8-bit `'L'`), optionally resized (`max_dim=512`, Lanczos), and hashed (`SHA-256`).
2. **Identical Gradient & Scaling Conditions**: All four architectures share the exact same `Gx`, `Gy` arrays (11-bit signed `[-1020, +1020]`, `reflect` border) and the exact same normalization denominator (`global_max`).
3. **Separate Evaluation Levels**:
   - **Arithmetic Error**: Computed directly on negative gradients (`G < 0`) against exact `W`-bit two's-complement negation. Zero-reference exclusions for MRE/MRED are counted and reported.
   - **Image Quality**: Computed on 8-bit normalized edge maps against the Exact edge map (`PSNR`, `SSIM`, `MSE`, `MAE`, `edge_f1`).
   - **Software Runtime**: Measured via `time.perf_counter()` with warm-up; explicitly kept distinct from RTL hardware propagation delay.
4. **Reproducibility**: Every run writes `experiment_metadata.json`, `configuration.json`, and `execution_log.json` to a unique folder under `output/experiments/history/`.
