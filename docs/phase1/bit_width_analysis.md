# Bit-Width Analysis

## 1. Standard 8-Bit Image-Processing Datapath (11-Bit Gradient)
| Stage | Signal | Width | Signedness | Range |
|---|---|---|---|---|
| Input Pixel | `pixel_in` | 8 bits | Unsigned | `[0, 255]` |
| Sobel Gradient | `Gx`, `Gy` | 11 bits | Signed (2's complement) | `[-1024, +1023]` (actual `[-1020, +1020]`) |
| Negation Input | `in_val` | 11 bits | Signed | `[-1024, +1023]` |
| Absolute Gradient | `|Gx|`, `|Gy|` | 11 bits | Unsigned | `[0, 1020]` |
| Edge Magnitude | `|Gx| + |Gy|` | 12 bits | Unsigned | `[0, 2040]` |
| Normalized Output | `edge_pixel_out` | 8 bits | Unsigned | `[0, 255]` |

## 2. Boundary Note on `-1024`
- An 11-bit signed integer spans `[-1024, +1023]`.
- `Gx` and `Gy` from 8-bit pixels only reach `[-1020, +1020]`, so `-1024` cannot occur in the image pipeline.
- Standalone 11-bit negation verification tests `-1024` explicitly and documents its two's-complement wrap (`-(-1024) mod 2048 = -1024` in 11-bit vs `+1024` in `int32`).

## 3. Standalone 32-Bit Arithmetic Configuration
- Supported independently for standalone arithmetic research (`n_bits = 32`, `[-2^31, 2^31 - 1]`).
- Python `int32` storage in the image pipeline is for NumPy convenience only and does not imply 32-bit hardware datapaths.
