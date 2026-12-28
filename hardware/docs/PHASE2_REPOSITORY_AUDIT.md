# Phase 2 Repository Audit (Checkpoint 1)

## 1. Audit Scope & Files Inspected
- **Verilog RTL (`hardware/rtl/`, 11 files):** `neg_exact.v`, `neg_ones_cpl.v`, `neg_tcn.v`, `neg_ctcn.v`, `sobel_gx.v`, `sobel_gy.v`, `abs_val.v`, `edge_magnitude.v`, `norm_output.v`, `pixel_interface.v`, `edge_detector_top.v`.
- **Testbenches (`hardware/tb/`, 3 files):** `tb_negation_circuits.v`, `tb_sobel_gradients.v`, `tb_edge_detector_top.v`.
- **Simulation & Verification:** `hardware/sim/run_all_vivado_sims.bat`, `hardware/verification/co_simulation.py`.
- **Phase 1 Reference & Config:** `output/hardware_reference/hardware_config.json`, `manifest.json`, `test_vectors.csv`, `intermediate_golden.csv`, `negation_inputs.hex`, `negation_expected.hex`, `output/csv/*.csv`, `output/experiments/configuration.json`, `docs/phase1/*.md`, `README.md`, `Project.md`, `git status -s`, `git log -n 15 --oneline`.
- **Python Source & Tests:** `main.py`, `src/*.py` (all 16 modules), `tests/test_negation_methods.py`, `tests/test_phase1_comprehensive.py`, `tests/test_web_api.py`.
- **Root-Level Build Artifacts:** `xvlog.log` (`Vivado Simulator v2024.1`), `xelab.log` (empty), `xvlog.pb`, `xelab.pb` (stale simulation artifacts committed at repo root).
- **Research Paper Check:** No PDF/text copy of the base IEEE paper is present in the repository (only `README.md`, `Project.md`, and `sample_images/reference_workflow.jpg`, which lists the four method names without the CTCN boolean equation).

## 1.1 Host Simulation Tool Availability (Checked This Session)
- **Vivado 2024.1 (`C:\Xilinx\Vivado\2024.1\bin\{xvlog,xelab,xsim}.bat`):** **NOT FOUND** on this host (`Test-Path` returned `False`; no `Xilinx`/`Vivado` folder under `C:\` or `D:\` and no EDA environment variables set).
- **Icarus Verilog (`iverilog`, `vvp`):** **NOT FOUND** on `PATH`.
- **Python / pytest:** Available (`Python 3.11`, `pytest`).
- **Implication:** Until Vivado 2024.1 (or another Verilog simulator) is located or installed, RTL simulation stages (Checkpoints 4–8) will be blocked from running live `xvlog`/`xelab`/`xsim` commands.

## 2. Existing RTL Modules, Parameters, Widths, Signedness & Interfaces

| Module | Parameters | Key Inputs | Key Outputs | Latency / Type |
|---|---|---|---|---|
| `neg_exact.v` | `WIDTH=11` | `signed [WIDTH-1:0] in_val` | `signed [WIDTH-1:0] out_val` | Combinational |
| `neg_ones_cpl.v` | `WIDTH=11` | `signed [WIDTH-1:0] in_val` | `signed [WIDTH-1:0] out_val` | Combinational |
| `neg_tcn.v` | `WIDTH=11`, `M=2` | `signed [WIDTH-1:0] in_val` | `signed [WIDTH-1:0] out_val` | Combinational |
| `neg_ctcn.v` | `WIDTH=11`, `M=2` | `signed [WIDTH-1:0] in_val` | `signed [WIDTH-1:0] out_val` | Combinational |
| `sobel_gx.v` | `PIXEL_WIDTH=8`, `GRAD_WIDTH=11` | `p00..p22` (`[PIXEL_WIDTH-1:0]`) | `signed [GRAD_WIDTH-1:0] gx` | Combinational |
| `sobel_gy.v` | `PIXEL_WIDTH=8`, `GRAD_WIDTH=11` | `p00..p22` (`[PIXEL_WIDTH-1:0]`) | `signed [GRAD_WIDTH-1:0] gy` | Combinational |
| `abs_val.v` | `WIDTH=11`, `M=2` | `signed [WIDTH-1:0] in_grad`, `[1:0] method_sel` | `[WIDTH-1:0] out_abs` (unsigned) | Combinational |
| `edge_magnitude.v` | `IN_WIDTH=11`, `MAG_WIDTH=12` | `[IN_WIDTH-1:0] abs_gx, abs_gy` | `[MAG_WIDTH-1:0] magnitude` | Combinational |
| `norm_output.v` | `IN_WIDTH=12`, `OUT_WIDTH=8` | `[IN_WIDTH-1:0] mag_in`, `norm_mode` | `[OUT_WIDTH-1:0] pixel_out` | Combinational |
| `pixel_interface.v` | `PIXEL_WIDTH=8`, `LINE_WIDTH=512` | `clk`, `rst_n`, `pixel_valid_in`, `pixel_in` | `window_valid_out`, `p00..p22` | Sequential (dual line buffer) |
| `edge_detector_top.v` | `PIXEL_WIDTH=8`, `GRAD_WIDTH=11`, `MAG_WIDTH=12`, `OUT_WIDTH=8`, `M=2` | `clk`, `rst_n`, `valid_in`, `p00..p22`, `[1:0] method_sel`, `norm_mode` | `valid_out` (reg), `gx_out`/`gy_out`/`mag_raw_out` (comb), `edge_pixel_out` (reg) | Mixed (0-cycle comb taps + 1-cycle reg output) |

## 3. Missing Modules & Files (vs. Target Phase 2 Structure)
- **RTL:** `negation_selector.v`, `sobel_core.v`, `pixel_window_3x3.v` (currently named `pixel_interface.v` and not instantiated in `edge_detector_top.v`).
- **Testbenches:** `tb_neg_exact.v`, `tb_neg_ones_cpl.v`, `tb_neg_tcn.v`, `tb_neg_ctcn.v`, `tb_negation_selector.v`, `tb_sobel_gx.v`, `tb_sobel_gy.v`, `tb_pixel_window_3x3.v`, `tb_edge_magnitude.v`.
- **Verification & Config:** `hardware/config/hardware_config.json`, `hardware/verification/compare_results.py`, `generate_test_vectors.py`, `run_verification.py`.
- **Simulation & Results:** `run_arithmetic_sims.bat`, `run_sobel_sims.bat`, `run_top_sims.bat`, `hardware/results/simulation_logs/`, `co_simulation_report.json/.csv/.md`.

## 4. Known Bugs, Arithmetic & Width Risks
1. **Illegal zero-count replication in `neg_ctcn.v:52`:** `{{(WIDTH-1-M){1'b0}}, 1'b1, {M{1'b0}}}` produces `{0{1'b0}}` when `M == WIDTH - 1` (e.g., `M = 10` for `WIDTH = 11`).
2. **Unsigned unary minus in `neg_tcn.v:40`:** `assign low_exact_neg = -in_val[M-1:0];` negates an unsigned part-select (works mod $2^M$, but triggers lint warnings and should be explicit two's complement).
3. **Hardcoded bit-widths in `sobel_gx.v`, `sobel_gy.v`:** Zero-extension prefixes `3'b000` and `2'b00` assume `PIXEL_WIDTH=8`, `GRAD_WIDTH=11` despite being parameterized.
4. **Hardcoded bit-widths in `norm_output.v`:** `12'd255`, `8'd255`, `mag_in[11]`, `mag_in[10:3]` assume `IN_WIDTH=12`, `OUT_WIDTH=8`. Also only supports `clip` and `shift8`, not `global_max` linear scaling used by default in Phase 1 `main.py`.
5. **Streaming gap in `edge_detector_top.v`:** Does not integrate `pixel_interface.v`; expects an external 3×3 window (`p00..p22`).
6. **Mixed latency in `edge_detector_top.v`:** `gx_out`, `gy_out`, `mag_raw_out` are combinational while `valid_out` and `edge_pixel_out` are registered (1-cycle delay).
7. **Border handling missing in `pixel_interface.v`:** Drops first 2 rows/columns instead of matching Phase 1 `reflect` padding; lacks frame-end/start reset semantics.
8. **Unsigned subtraction bug in `tb_edge_detector_top.v:96-97`:** `exact_gx = (in02 - in00) + ...` subtracts unsigned 8-bit `reg`s before integer widening (wraps mod 256 if `in02 < in00`).
9. **Mixed signedness connection in `neg_ctcn.v:39`:** `wire [WIDTH-1:0] tcn_raw` (unsigned) connects to `neg_tcn`'s `output wire signed [WIDTH-1:0] out_val`.
10. **Width comparison in `pixel_interface.v:69`:** `wr_ptr == LINE_WIDTH - 1` compares 16-bit `reg` to 32-bit integer parameter; `line_buf_0`/`line_buf_1` are uninitialized on reset (relies on `window_valid_out` gating).
11. **`abs_val.v` corner case (`-1024`):** `neg_exact(-1024)` wraps to `-1024` (`11'h400`), which as unsigned 11-bit `out_abs` equals `+1024` (correct magnitude); `ones_cpl` yields `1023`, `tcn(M=2)` yields `1020`, `ctcn(M=2)` yields `1024`. Behavior should be explicitly documented and regression-tested.
12. **`README.md` vs. implementation CTCN discrepancy:** `README.md` line 175 still states `c_out = 1 if the low m bits of x are non-zero`, contradicting `src/negation_methods.py`, `hardware/rtl/neg_ctcn.v`, and `docs/phase1/mathematical_audit.md` (`x_low == 0`).
13. **Hardware export `ctcn_m` mismatch vs. `best_configuration.csv`:** `output/csv/best_configuration.csv` selects `ctcn` with `m=1`, whereas `main.py` line 245 passes `ctcn_m=m_ctcn` (default `2`) to `export_hardware_reference(...)`, so `output/hardware_reference/hardware_config.json` records `selected_architecture: "ctcn"`, `ctcn_m: 2`.
14. **CTCN exactness implication (needs base-paper check):** Under `carry_out = (x_low == 0)`, `output/csv/m_sweep_results.csv` reports `MAE=0`, `MSE=0`, `PSNR=inf`, `SSIM=1.0` for all `ctcn` values `m = 1..11`. Must be checked against the actual base IEEE paper in Checkpoint 2.
15. **Anomaly flagged for Checkpoint 2 (`texture_benchmark.png`):** `output/csv/benchmark_summary.csv` reports `ones_cpl` PSNR = `29.72 dB` (`max_pixel_diff = 15`) and `tcn(m=2)` PSNR = `21.79 dB`, `SSIM = 0.7405` (`max_pixel_diff = 57`), much worse than other images — likely `global_max` linear normalization sensitivity on low-contrast gradients; needs verification in Checkpoint 2.
16. **Minor serialization note:** `output/experiments/configuration.json` stores `"use_correlation": 1` (integer) instead of boolean `true`.
17. **Config path mismatch:** `hardware_config.json` currently lives in `output/hardware_reference/hardware_config.json`; `hardware/config/hardware_config.json` does not yet exist.
18. **Stale root-level Vivado artifacts:** `xvlog.log`, `xvlog.pb`, `xelab.log`, `xelab.pb` are tracked at repository root.

## 5. Missing Verification & Test Coverage
1. **`tb_negation_circuits.v`:** Not exhaustive (misses `-1024` and most of the 2,048 11-bit patterns); instantiates `M=1` and `M=3` DUTs without checking their outputs; only checks `|CTCN_err| <= |TCN_err|` instead of independent expected bit patterns.
2. **`tb_edge_detector_top.v`:** Stages 3, 4, and 5 unconditionally increment `pass_count` with zero assertions; does not verify `valid_out` timing or streaming pixel sequences.
3. **`pixel_interface.v`, `abs_val.v`, `edge_magnitude.v`, `norm_output.v`:** Zero standalone testbench coverage.
4. **`co_simulation.py`:** Runs a Python bit-level emulator rather than invoking Vivado and comparing actual RTL simulation outputs against Phase 1 golden vectors; does not emit JSON/CSV/MD reports.
5. **`run_all_vivado_sims.bat`:** Hardcodes paths and does not save logs to `hardware/results/simulation_logs/` or verify `PASS`/`FAIL` strings inside `xsim` output.
6. **Base Paper Ambiguity:** No PDF of the base IEEE paper is stored in the repo; CTCN equation validation against the paper itself is **BLOCKED BY MISSING RESEARCH SOURCE** until provided or confirmed.

## 6. Recommended Changes (For Subsequent Checkpoints)
- **Checkpoint 2:** Formally validate Phase 1 math/data (and confirm base-paper CTCN equation).
- **Checkpoint 3:** Author `hardware/docs/RTL_ARCHITECTURE.md` defining clean streaming vs. window interfaces, aligned pipeline latency, border policy, and exact bit widths.
- **Checkpoint 4:** Fix `neg_ctcn.v` (`M = WIDTH-1` replication bug), `neg_tcn.v` explicit 2's complement, add `negation_selector.v`, and add exhaustive 2,048-pattern testbenches for `M = 0..WIDTH`.
- **Checkpoint 5–6:** Parameterize `sobel_gx.v`, `sobel_gy.v`, `norm_output.v`; add `sobel_core.v` and `pixel_window_3x3.v` with tests; fix `tb_edge_detector_top.v` assertions and unsigned-subtraction bug; integrate full streaming path.
- **Checkpoint 7–8:** Upgrade `co_simulation.py` to actually parse Vivado RTL simulation outputs vs. Phase 1 golden `.hex`/`.csv` vectors and emit `co_simulation_report.json/.csv/.md`; save simulation logs to `hardware/results/simulation_logs/`.
