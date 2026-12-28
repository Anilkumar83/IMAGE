# Hardware Data Contract (`output/hardware_reference/`)

## Encoding & Ordering
- **Hex Format**: Fixed-width uppercase hexadecimal words (1 word per line), compatible with SystemVerilog `$readmemh`.
- **Signed Representation**: Two's complement (`11`-bit `Gx`, `Gy`, negation inputs/outputs -> 3 hex digits, masked with `0x7FF`).
- **Unsigned Representation**:
  - `pixels.hex`, `edge_expected.hex`: 8-bit unsigned (2 hex digits, `0x00`–`0xFF`).
  - `magnitude_expected.hex`: 12-bit unsigned (3 hex digits, `0x000`–`0x7F8`).
- **Pixel Ordering**: Row-major (`top-left` to `bottom-right`).

## Dataset Separation
- **Dataset A (`negation_inputs.hex`, `negation_expected.hex`, `test_vectors.csv`)**: 284 standalone arithmetic vectors (directed boundaries + deterministic random 11-bit signed values) for standalone negation modules (`neg_exact`, `neg_ones_cpl`, `neg_tcn`, `neg_ctcn`).
- **Dataset B (`pixels.hex`, `gradients_gx.hex`, `gradients_gy.hex`, `magnitude_expected.hex`, `edge_expected.hex`, `intermediate_golden.csv`)**: Complete grayscale pixel stream and expected intermediate/final outputs for `edge_detector_top.v`.
- **Provenance**: `hardware_config.json` and `manifest.json` (with SHA-256 hashes and read-back verification status).
