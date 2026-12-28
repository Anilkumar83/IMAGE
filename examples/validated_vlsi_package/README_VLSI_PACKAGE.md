# VLSI Handoff Package — `vlsi_20261228T163343Z_4c646bcc`

- **Export Mode:** `combined`
- **Validation Status:** `PASS`
- **Generated (UTC):** `2026-12-28T16:33:43.720257+00:00`

## Included Reference Files

| File | Format | Records | Width | Signedness | Description |
|---|---|---:|---:|---|---|
| `expected_edge_magnitude.hex` | HEX | 32175 | 12 | unsigned | Raw 12-bit unsigned |Gx|+|Gy| edge magnitudes (unnormalized). |
| `expected_gx_gy.hex` | HEX | 64350 | 11 | signed_twos_complement | Interleaved row-major Gx, Gy (2 lines per pixel: Gx then Gy). |
| `expected_outputs.hex` | HEX | 290 | 11 | signed_twos_complement | Fixed-width expected arithmetic outputs matching input_vectors.hex. |
| `grayscale_pixels.hex` | HEX | 32175 | 8 | unsigned | 8-bit row-major grayscale image pixels. |
| `hardware_config.json` | JSON | 1 | 11 | signed | Arithmetic architecture and pipeline configuration contract. |
| `image_config.json` | JSON | 1 | 8 | unsigned | Full-image dimensions, ordering, border policy, and Sobel contract. |
| `input_vectors.hex` | HEX | 290 | 11 | signed_twos_complement | Fixed-width two's-complement arithmetic inputs. |
| `intermediate_golden.csv` | CSV | 290 | 11 | signed | Intermediate bit splits, carry_out, correction, and golden outputs. |
| `test_vectors.csv` | CSV | 290 | 11 | signed | Standalone arithmetic verification vectors (decimal + HEX). |

## Interpretation Notes for External VLSI Teams
- All `.hex` files use **uppercase fixed-width hexadecimal**, one word per line (`$readmemh`-compatible).
- `input_vectors.hex` and `expected_outputs.hex`: signed two's-complement arithmetic vectors (default 11-bit -> 3 hex digits).
- `grayscale_pixels.hex`: 8-bit unsigned row-major image pixels (`top-left` to `bottom-right`).
- `expected_gx_gy.hex`: row-major interleaved pairs — line `2*i` = `Gx[i]`, line `2*i+1` = `Gy[i]` (11-bit signed two's complement, 3 hex digits).
- `expected_edge_magnitude.hex`: **raw** 12-bit unsigned `|Gx| + |Gy|` (`[0, 2040]`), NOT display-normalized pixels.
- Verify CTCN equation (`carry_out = 1 iff x_low == 0`) against the original IEEE base paper before hardware sign-off.
- No FPGA/ASIC area, power, or timing measurements are included; this package contains software-verified golden reference data only.
