# Mathematical Specification

## 1. Bit-Width & Representation Contract (Standard Image Pipeline)
- Input grayscale pixel `I(r, c)`: 8-bit unsigned `[0, 255]`.
- Sobel gradients `Gx, Gy`: 11-bit signed two's complement `[-1024, +1023]` (theoretical 8-bit Sobel range `[-1020, +1020]`).
- Absolute gradient `|G|`: 11-bit unsigned `[0, 1020]` (safely accommodates `|-1024| = +1024` in standalone 11-bit arithmetic).
- Raw edge magnitude `M = |Gx| + |Gy|`: 12-bit unsigned `[0, 2040]`.

## 2. Sobel Operator (2D Correlation, Unflipped)
- `Gx = (p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)`
- `Gy = (p20 + 2*p21 + p22) - (p00 + 2*p01 + p02)`

## 3. Four Negation Equations (Word Width `W`, `X_u = X mod 2^W`)
1. **Exact:** `Y_u = (~X_u + 1) mod 2^W`
2. **One's Complement:** `Y_u = (~X_u) mod 2^W` (error `-1` LSB for `X != -2^(W-1)`)
3. **TCN (`0 <= m <= W`):** `Y_u = ((~X_high) & high_mask) | ((-X_low) & low_mask)` (error `-2^m` iff `X_low == 0`, else `0`)
4. **CTCN (`0 <= m <= W`):** For `1 <= m < W`, `c_out = 1 iff X_low == 0`, `Y_u = (TCN_u + c_out * 2^m) mod 2^W`. For `m = 0`: One's complement baseline. For `m = W`: Exact negation.

> **Verification Status:** The original IEEE base paper PDF is not included in the repository. Verify the `c_out` condition (`x_low == 0`) against the original paper text before final ASIC/FPGA sign-off.
