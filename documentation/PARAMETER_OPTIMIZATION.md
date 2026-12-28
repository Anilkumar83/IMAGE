# Parameter Optimization

Implemented in `backend/src/optimization.py` (`run_parameter_sweep`).

- **Search Range:** Configurable `m_min..m_max` (within `0..bit_width`), methods subset of `["ones_cpl", "tcn", "ctcn"]`.
- **Complexity Proxy (NOT FPGA/ASIC area):** `ones_cpl = 0.5`, `tcn(0) = 0.5`, `tcn(m) = m`, `ctcn(0) = 0.5`, `ctcn(m) = m + 1` (`m < W`), `ctcn(W) = W`, `exact = W`.
- **Pareto Frontier:** Minimizes `complexity_proxy` while maximizing `PSNR` (lossless treated as `+inf`) and `SSIM`.
- **Deterministic Selection & Tie-Breaking:**
  1. Filter configs meeting `PSNR >= psnr_threshold` (or lossless) AND `SSIM >= ssim_threshold`.
  2. Prefer Pareto-optimal candidates in the qualified pool.
  3. Sort deterministically by `(complexity_proxy, -ssim, not is_lossless, -psnr_db, arith_mae, m, method)`.
  4. If none satisfy both thresholds, select highest PSNR (lossless first), then highest SSIM, lowest complexity proxy, smallest `m`.
