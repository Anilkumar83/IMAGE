# Technical Decisions Log

## TD-01: Scope Boundary & Preservation of Existing Files
- **Decision:** Build the upgraded platform in `backend/` and `frontend/` while preserving existing root `src/`, `main.py`, `app.py`, `sample_images/`, `output/`, and `hardware/` untouched.
- **Rationale:** Satisfies Rule 1 & Rule 9 (do not delete existing files or develop Verilog/Vivado/FPGA/ASIC hardware). Legacy scripts and tests continue to work uninterrupted.

## TD-02: CTCN Mathematical Definition & Missing IEEE Paper
- **Decision:** Retain the mathematically consistent ripple-carry CTCN formula `carry_out = 1 if (x_low == 0) else 0` (`CTCN(x, m) = TCN(x, m) + carry_out * 2^m mod 2^W` for `1 <= m < W`, `ones_cpl` for `m=0`, `exact` for `m=W`). Explicitly document the discrepancy with `README.md` line 175 (`x_low != 0`) and mark base-paper verification as **PENDING SOURCE PDF**.
- **Rationale:** By binary two's-complement arithmetic, `(-x_low) mod 2^m = (~x_low) + 1`; a carry exits bit `m-1` iff `x_low == 0`. We never invent a different equation without the original IEEE paper PDF.

## TD-03: Unified 11-bit Image Datapath vs. Standalone Arithmetic Config
- **Decision:** Image pipeline strictly uses: 8-bit unsigned pixels `[0, 255]`, 11-bit signed Sobel gradients (`[-1020, +1020]` inside `[-1024, +1023]`), 11-bit unsigned `|G|` (`[0, 1020]`), and 12-bit unsigned raw magnitude `|Gx| + |Gy|` (`[0, 2040]`). Standalone arithmetic tests support configurable bit widths (`2..32`, default `11` and optional `32`).
- **Rationale:** Prevents mixing 32-bit standalone arithmetic experiments with the 11-bit Sobel datapath.

## TD-04: `expected_gx_gy.hex` Encoding Convention
- **Decision:** Store row-major interleaved pairs: for each pixel index `i` from `0` to `H*W - 1`, line `2*i` is 11-bit signed two's-complement `Gx` (3 uppercase hex digits, masked `0x7FF`), and line `2*i + 1` is 11-bit signed two's-complement `Gy` (3 uppercase hex digits, masked `0x7FF`). Total lines = `2 * H * W`.
- **Rationale:** Explicit, unambiguous, lossless, directly readable by `$readmemh`, trivial to parse in Python/Verilog/MATLAB. Documented in `image_config.json`, `manifest.json`, and `VLSI_OUTPUT_FORMAT_SPECIFICATION.md`.

## TD-05: Raw Edge Magnitude vs. Display Normalization
- **Decision:** `expected_edge_magnitude.hex` **always** stores raw 12-bit unsigned `|Gx| + |Gy|` (3 uppercase hex digits, `0x000`–`0x7F8`). Display-normalized 8-bit PNG images are strictly for web visualization and evaluation metrics.
- **Rationale:** Prevents silently exporting scaled display pixels as raw hardware reference data.

## TD-06: RFC 8259 Strict JSON Handling for Lossless PSNR (`MSE = 0`)
- **Decision:** Never emit bare `Infinity` or `NaN` and never silently replace `Infinity` with a misleading number like `999.0` in API display fields. Return `psnr: null`, `is_lossless: true`, `psnr_display: "∞ (Lossless)"` in JSON APIs, and `inf` / `"inf"` in CSV/documentation with explicit explanation.

## TD-07: Combined Export ZIP Contains Exactly the Ten Required Files (+ README)
- **Decision:** Combined export ZIP includes the exact ten required VLSI handoff files (`hardware_config.json`, `test_vectors.csv`, `input_vectors.hex`, `intermediate_golden.csv`, `expected_outputs.hex`, `manifest.json`, `grayscale_pixels.hex`, `image_config.json`, `expected_gx_gy.hex`, `expected_edge_magnitude.hex`) plus `README_VLSI_PACKAGE.md` and `validation_report.json` in a clearly documented package layout.
- **Rationale:** External VLSI teams get both the exact 10 files at archive root and immediate format/validation documentation.
