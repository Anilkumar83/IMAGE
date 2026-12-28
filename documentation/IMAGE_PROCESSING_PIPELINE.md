# Image Processing Pipeline

1. **Upload & Validation (`image_input.py`)**: Validates non-empty payload, <= 20 MB, extension (`.png/.jpg/.jpeg/.bmp/.tif/.tiff`), actual PIL magic bytes/header (`probe.verify()`), decode integrity, EXIF orientation, and dimensions (`3 <= W,H <= 2048`).
2. **Preprocessing (`preprocessing.py`)**: Alpha-composites transparent modes (`RGBA`, `LA`, transparent `P`) onto white, converts to RGB, optionally resizes preserving aspect ratio with Lanczos (`max_dim` always reported explicitly).
3. **Grayscale Conversion (`grayscale.py`)**: Deterministic ITU-R BT.601 (`PIL 'L'`) 8-bit `uint8`.
4. **Sobel Gradients (`sobel_gradient.py`)**: Standard 3×3 unflipped 2D correlation with `reflect` (default) or `constant` (zero-pad) borders; checks `[-1020, +1020]` bounds.
5. **Negation & Magnitude (`negation_methods.py`, `edge_magnitude.py`)**: Passes `G >= 0` unchanged; applies selected negation architecture **only** where `G < 0`; computes raw `M = |Gx| + |Gy|` (12-bit unsigned).
6. **Display Normalization (`normalization.py`)**: Strictly separated from raw hardware export. Supports `normalize` (shared `global_max` across all 4 methods), `clip` (`[0, 255]`), and `shift8` (`>> 3`).
