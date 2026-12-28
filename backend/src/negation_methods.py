"""Four negation architectures with unified interface, intermediate breakdown,
and independent bit-by-bit scalar reference implementations.

Methods:
    1. exact    : Y = (~X + 1) mod 2^W
    2. ones_cpl : Y = (~X) mod 2^W
    3. tcn      : Lower m bits exact negation; upper W-m bits bitwise inverted (no carry)
    4. ctcn     : TCN + carry_out * 2^m where carry_out = 1 iff lower m bits == 0
                  (m = 0 -> ones_cpl baseline; m = W -> exact)

Scientific Note (CTCN Verification Status):
    The carry condition `x_low == 0` follows directly from binary two's-complement
    arithmetic: `(-x_low) mod 2^m = (~x_low) + 1`, which emits a carry out of bit
    m-1 iff all lower m bits are 0. Because the original IEEE paper PDF is not present
    in this repository, paper-text confirmation remains flagged in documentation.
"""

from __future__ import annotations

import numpy as np

from backend.config import ARCHITECTURE_NAMES, DEFAULT_WORD_WIDTH


SUPPORTED_METHODS = ("exact", "ones_cpl", "tcn", "ctcn")


def validate_bit_width(bit_width: int) -> None:
    if not isinstance(bit_width, (int, np.integer)) or bit_width < 2 or bit_width > 32:
        raise ValueError(f"bit_width must be an integer in [2, 32], got {bit_width}.")


def validate_parameter_m(m: int, bit_width: int) -> None:
    validate_bit_width(bit_width)
    if not isinstance(m, (int, np.integer)) or not (0 <= int(m) <= int(bit_width)):
        raise ValueError(f"Parameter m={m} must be in [0, {bit_width}] for bit_width={bit_width}.")


def to_unsigned_bits(values: np.ndarray, bit_width: int = DEFAULT_WORD_WIDTH) -> np.ndarray:
    """Encode signed integers into W-bit unsigned two's-complement bit patterns."""
    validate_bit_width(bit_width)
    mask = np.int64((1 << bit_width) - 1)
    return (np.asarray(values, dtype=np.int64) & mask).astype(np.uint64)


def from_unsigned_bits(unsigned_vals: np.ndarray, bit_width: int = DEFAULT_WORD_WIDTH) -> np.ndarray:
    """Decode W-bit unsigned two's-complement patterns to signed int32."""
    validate_bit_width(bit_width)
    arr = np.asarray(unsigned_vals, dtype=np.int64)
    sign_bit = np.int64(1 << (bit_width - 1))
    modulus = np.int64(1 << bit_width)
    signed = np.where((arr & sign_bit) != 0, arr - modulus, arr)
    return signed.astype(np.int32)


def exact_negation(values: np.ndarray, bit_width: int = DEFAULT_WORD_WIDTH) -> np.ndarray:
    """Exact W-bit two's-complement negation: (~X + 1) mod 2^W."""
    validate_bit_width(bit_width)
    mask = np.int64((1 << bit_width) - 1)
    x_u = np.asarray(values, dtype=np.int64) & mask
    y_u = ((~x_u) + 1) & mask
    return from_unsigned_bits(y_u, bit_width)


def ones_complement_negation(values: np.ndarray, bit_width: int = DEFAULT_WORD_WIDTH) -> np.ndarray:
    """One's-complement negation: (~X) mod 2^W."""
    validate_bit_width(bit_width)
    mask = np.int64((1 << bit_width) - 1)
    x_u = np.asarray(values, dtype=np.int64) & mask
    y_u = (~x_u) & mask
    return from_unsigned_bits(y_u, bit_width)


def truncated_carry_negation(
    values: np.ndarray,
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
) -> np.ndarray:
    """Truncated Carry Negation (TCN) confining carry chain to lower m bits."""
    validate_parameter_m(m, bit_width)
    mask = np.int64((1 << bit_width) - 1)
    low_mask = np.int64((1 << m) - 1)
    high_mask = mask ^ low_mask

    x_u = np.asarray(values, dtype=np.int64) & mask
    x_low = x_u & low_mask
    x_high = x_u & high_mask

    neg_low = (-x_low) & low_mask
    inv_high = (~x_high) & high_mask
    y_u = (inv_high | neg_low) & mask
    return from_unsigned_bits(y_u, bit_width)


def corrected_truncated_carry_negation(
    values: np.ndarray,
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
) -> np.ndarray:
    """Corrected Truncated Carry Negation (CTCN).

    For 1 <= m < W: adds 2^m when (x & (2^m - 1)) == 0 (exact carry out of bit m-1).
    For m == 0: returns One's Complement baseline.
    For m == W: returns Exact Two's Complement.
    """
    validate_parameter_m(m, bit_width)
    if m == 0:
        return ones_complement_negation(values, bit_width)
    if m == bit_width:
        return exact_negation(values, bit_width)

    mask = np.int64((1 << bit_width) - 1)
    low_mask = np.int64((1 << m) - 1)
    x_u = np.asarray(values, dtype=np.int64) & mask
    tcn_u = to_unsigned_bits(truncated_carry_negation(values, m, bit_width), bit_width).astype(np.int64)

    carry_out = (x_u & low_mask) == 0
    correction = np.where(carry_out, np.int64(1 << m), np.int64(0))
    y_u = (tcn_u + correction) & mask
    return from_unsigned_bits(y_u, bit_width)


def apply_negation(
    values: np.ndarray,
    method: str,
    bit_width: int = DEFAULT_WORD_WIDTH,
    parameters: dict | None = None,
) -> np.ndarray:
    """Unified dispatcher for all four negation architectures."""
    key = method.lower().strip()
    params = parameters or {}
    m = int(params.get("m", 2))
    if key == "exact":
        return exact_negation(values, bit_width=bit_width)
    if key == "ones_cpl":
        return ones_complement_negation(values, bit_width=bit_width)
    if key == "tcn":
        return truncated_carry_negation(values, m=m, bit_width=bit_width)
    if key == "ctcn":
        return corrected_truncated_carry_negation(values, m=m, bit_width=bit_width)
    raise ValueError(f"Unknown method '{method}'. Choose from {SUPPORTED_METHODS}.")


def compute_negation_intermediates(
    values: np.ndarray,
    method: str,
    bit_width: int = DEFAULT_WORD_WIDTH,
    m: int = 2,
) -> dict[str, np.ndarray]:
    """Compute explicit intermediate bit/carry signals for golden reference export."""
    key = method.lower().strip()
    if key not in SUPPORTED_METHODS:
        raise ValueError(f"Unknown method '{method}'.")
    validate_parameter_m(m, bit_width)

    eff_m = m if key in ("tcn", "ctcn") else 0
    mask = np.int64((1 << bit_width) - 1)
    low_mask = np.int64((1 << eff_m) - 1)

    x_signed = np.asarray(values, dtype=np.int32)
    x_u = (x_signed.astype(np.int64) & mask)
    x_low = x_u & low_mask
    x_high = x_u & (mask ^ low_mask)

    exact_s = exact_negation(x_signed, bit_width)
    tcn_s = truncated_carry_negation(x_signed, eff_m, bit_width) if key in ("tcn", "ctcn") else exact_s
    approx_s = apply_negation(x_signed, key, bit_width, {"m": eff_m})

    if key == "ctcn" and 1 <= eff_m < bit_width:
        carry_out = ((x_low == 0).astype(np.int32))
        correction = (carry_out.astype(np.int64) * np.int64(1 << eff_m)).astype(np.int32)
    elif key == "exact":
        carry_out = np.ones_like(x_signed, dtype=np.int32)
        correction = np.zeros_like(x_signed, dtype=np.int32)
    else:
        carry_out = np.zeros_like(x_signed, dtype=np.int32)
        correction = np.zeros_like(x_signed, dtype=np.int32)

    error_s = (approx_s.astype(np.int64) - exact_s.astype(np.int64)).astype(np.int32)
    return {
        "input_signed": x_signed,
        "input_unsigned": x_u.astype(np.uint64),
        "x_low": x_low.astype(np.uint64),
        "x_high": x_high.astype(np.uint64),
        "tcn_raw_signed": tcn_s,
        "carry_out": carry_out,
        "correction_term": correction,
        "exact_signed": exact_s,
        "approx_signed": approx_s,
        "approx_unsigned": to_unsigned_bits(approx_s, bit_width),
        "error_signed": error_s,
    }


def get_method_label(method: str) -> str:
    return ARCHITECTURE_NAMES.get(method.lower(), method)


# ---------------------------------------------------------------------------
# Independent bit-by-bit scalar reference functions (no NumPy bit tricks)
# ---------------------------------------------------------------------------
def _to_lsb_bits(val: int, bit_width: int) -> list[int]:
    u = int(val) & ((1 << bit_width) - 1)
    return [(u >> i) & 1 for i in range(bit_width)]


def _from_lsb_bits(bits: list[int]) -> int:
    n = len(bits)
    u = sum((b & 1) << i for i, b in enumerate(bits))
    return u - (1 << n) if bits[-1] == 1 else u


def ref_exact_scalar(val: int, bit_width: int = DEFAULT_WORD_WIDTH) -> int:
    inv = [1 - b for b in _to_lsb_bits(val, bit_width)]
    carry = 1
    out = []
    for b in inv:
        out.append(b ^ carry)
        carry = b & carry
    return _from_lsb_bits(out)


def ref_ones_scalar(val: int, bit_width: int = DEFAULT_WORD_WIDTH) -> int:
    return _from_lsb_bits([1 - b for b in _to_lsb_bits(val, bit_width)])


def ref_tcn_scalar(val: int, m: int, bit_width: int = DEFAULT_WORD_WIDTH) -> int:
    inv = [1 - b for b in _to_lsb_bits(val, bit_width)]
    carry = 1 if m > 0 else 0
    out = []
    for i, b in enumerate(inv):
        if i < m:
            out.append(b ^ carry)
            carry = b & carry
        else:
            out.append(b)
    return _from_lsb_bits(out)


def ref_ctcn_scalar(val: int, m: int, bit_width: int = DEFAULT_WORD_WIDTH) -> int:
    if m == 0:
        return ref_ones_scalar(val, bit_width)
    if m >= bit_width:
        return ref_exact_scalar(val, bit_width)
    bits = _to_lsb_bits(val, bit_width)
    out = _to_lsb_bits(ref_tcn_scalar(val, m, bit_width), bit_width)
    carry = 1 if all(bits[i] == 0 for i in range(m)) else 0
    for i in range(m, bit_width):
        s = out[i] ^ carry
        carry = out[i] & carry
        out[i] = s
    return _from_lsb_bits(out)
