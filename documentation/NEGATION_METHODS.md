# Negation Methods Reference

See `backend/src/negation_methods.py`. All four architectures share the unified interface:

```python
apply_negation(values, method, bit_width=11, parameters={"m": 2})
```

| Method Key | Name | Parameter `m` | Standalone 32-bit Support | Exhaustively Verified (11-bit) |
|---|---|---|---|---|
| `exact` | Exact Two's-Complement | unused (`0`) | Yes | All 2,048 patterns |
| `ones_cpl` | One's Complement | unused (`0`) | Yes | All 2,048 patterns |
| `tcn` | Truncated Carry Negation | `0 <= m <= W` | Yes | All 2,048 patterns × `m = 0..11` |
| `ctcn` | Corrected Truncated Carry Negation | `0 <= m <= W` | Yes | All 2,048 patterns × `m = 0..11` |

Every production vectorized implementation is cross-checked against an independent bit-by-bit scalar ripple-carry reference (`ref_*_scalar`).
