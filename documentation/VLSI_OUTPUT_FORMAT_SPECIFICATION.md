# VLSI Output Format Specification & Ten-File Contract

Schema Version: **`2.0.0`**

## Required Ten Files

| # | Filename | Modes | Format | Width / Signedness | Record Count | Ordering / Format |
|---:|---|---|---|---|---:|---|
| 1 | `hardware_config.json` | A, B, C | JSON | Config | 1 doc | Architecture, bit widths, encoding, conventions, provenance |
| 2 | `test_vectors.csv` | A, C | CSV | W-bit signed | `N_a` | Header + `N_a` rows (`vector_id`, `input_value`, `input_hex`, `bit_width`, `method`, `parameter_m`, `expected_exact`, `expected_exact_hex`, `expected_approximate`, `expected_approximate_hex`, `expected_error`) |
| 3 | `input_vectors.hex` | A, C | HEX | W-bit signed (2's compl.) | `N_a` | Uppercase fixed-width, 1 word/line (`$readmemh`) |
| 4 | `intermediate_golden.csv` | A, C | CSV | Mixed | `N_a` | `vector_id,gx,gy,selected_signed_input,x_low_hex,x_high_hex,tcn_raw_signed,carry_out,correction_term,abs_gx,abs_gy,raw_magnitude,expected_exact,expected_result,expected_result_hex,error_signed` |
| 5 | `expected_outputs.hex` | A, C | HEX | W-bit signed (2's compl.) | `N_a` | Aligned 1:1 with `input_vectors.hex` |
| 6 | `manifest.json` | A, B, C | JSON | Meta | 1 doc | Relative filenames, sizes, counts, SHA-256 checksums, validation status (zero local paths) |
| 7 | `grayscale_pixels.hex` | B, C | HEX | 8-bit unsigned | `H × W` | Row-major (`top-left` to `bottom-right`), 2 hex digits (`00`–`FF`) |
| 8 | `image_config.json` | B, C | JSON | Meta | 1 doc | Width, height, pixel depth, ordering, border policy, Sobel kernels, gradient & magnitude widths |
| 9 | `expected_gx_gy.hex` | B, C | HEX | 11-bit signed (2's compl.) | `2 × H × W` | Row-major interleaved: line `2*i = Gx[i]`, line `2*i+1 = Gy[i]`, 3 hex digits (mask `0x7FF`) |
| 10 | `expected_edge_magnitude.hex` | B, C | HEX | 12-bit unsigned | `H × W` | Raw unnormalized `|Gx| + |Gy|` in `[0, 2040]`, 3 hex digits (`000`–`7F8`) |

- **Mode A (`arithmetic`):** files 1, 2, 3, 4, 5, 6.
- **Mode B (`full_image`):** files 1, 6, 7, 8, 9, 10.
- **Mode C (`combined`):** all 10 files + `validation_report.json` + `README_VLSI_PACKAGE.md`.

## Example Verified Package
A pre-generated and validated combined 10-file package from `sample_images/benchmark_house.png` (`max_dim=256`, `ctcn`, `m=2`, `11-bit`) is stored at `examples/validated_vlsi_package/`.
