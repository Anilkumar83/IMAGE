# Ten-File Description (VLSI Handoff Package)

1. **`hardware_config.json`** — Selected architecture, bit widths, signedness, overflow/rounding policies, image pipeline conventions, and provenance.
2. **`test_vectors.csv`** — Standalone arithmetic verification table pairing signed decimal and fixed-width HEX inputs, exact outputs, approximate outputs, and errors.
3. **`input_vectors.hex`** — Fixed-width uppercase two's-complement arithmetic input words (`$readmemh`-ready).
4. **`intermediate_golden.csv`** — Bit-split (`x_low_hex`, `x_high_hex`), `tcn_raw_signed`, `carry_out`, `correction_term`, and (when image present) `gx`, `gy`, `abs_gx`, `abs_gy`, `raw_magnitude`.
5. **`expected_outputs.hex`** — Expected fixed-width two's-complement arithmetic outputs matching `input_vectors.hex`.
6. **`manifest.json`** — Complete provenance, image ID/dimensions, counts, file sizes, SHA-256 checksums, validation status, assumptions (no local paths).
7. **`grayscale_pixels.hex`** — 8-bit unsigned row-major grayscale image pixels (`H * W` lines, 2 uppercase hex digits).
8. **`image_config.json`** — Full-image metadata, pixel ordering, border policy, Sobel kernel matrices, gradient/magnitude widths, and `expected_gx_gy.hex` line count.
9. **`expected_gx_gy.hex`** — Row-major interleaved 11-bit signed two's-complement gradients (`2 * H * W` lines: line `2*i = Gx[i]`, line `2*i+1 = Gy[i]`).
10. **`expected_edge_magnitude.hex`** — Raw 12-bit unsigned `|Gx| + |Gy|` (`H * W` lines, range `0x000`–`0x7F8`, NOT display-normalized).
