"""
Module: negation_methods.py
===========================
Implements four negation architectures plus independent scalar mathematical
reference implementations for configurable word width W (`n_bits`):

  1. exact    : Exact Two's-Complement Negation  Y = -X = (~X + 1) mod 2^W
  2. ones_cpl : One's-Complement Negation        Y = ~X
  3. tcn      : Truncated-Carry Negation         TCN(X, m)
  4. ctcn     : Corrected Truncated-Carry        CTCN(X, m)

Primary image-processing width : n_bits = 11 (signed range [-1024, +1023])
Standalone arithmetic support  : n_bits = 32 (or any W in [2, 32])
"""

from __future__ import annotations
import numpy as np

N_BITS_DEFAULT = 11

METHOD_NAMES = {
    "exact":    "Exact Two's-Complement",
    "ones_cpl": "One's Complement",
    "tcn":      "Truncated-Carry (TCN)",
    "ctcn":     "Corrected TCN (CTCN)",
}


def validate_word_width(n_bits: int) -> None:
    if not isinstance(n_bits, (int, np.integer)) or n_bits < 2 or n_bits > 32:
        raise ValueError(f"n_bits must be an integer in [2, 32], got {n_bits}")


def to_twos_complement_bits(x: np.ndarray, n_bits: int = N_BITS_DEFAULT) -> np.ndarray:
    """Convert signed integer array *x* to W-bit unsigned bit patterns."""
    validate_word_width(n_bits)
    mask_n = np.int64((1 << n_bits) - 1)
    return (np.asarray(x, dtype=np.int64) & mask_n).astype(np.uint64)


def from_twos_complement_bits(u: np.ndarray, n_bits: int = N_BITS_DEFAULT) -> np.ndarray:
    """Sign-extend W-bit unsigned bit patterns to signed int32."""
    validate_word_width(n_bits)
    return _sign_extend_int64(np.asarray(u, dtype=np.int64), n_bits)


# ===========================================================================
# Production Vectorized Implementations
# ===========================================================================

def exact_negation(x: np.ndarray, n_bits: int | None = None) -> np.ndarray:
    """
    Exact two's-complement negation: -x = ~x + 1.
    When *n_bits* is None, performs mathematical -x in int32.
    When *n_bits* is specified, performs W-bit two's-complement (~x_u + 1) & mask_n.
    """
    arr = np.asarray(x, dtype=np.int32)
    if n_bits is None:
        return (-arr).astype(np.int32)
    validate_word_width(n_bits)
    mask_n = np.int64((1 << n_bits) - 1)
    x_u = arr.astype(np.int64) & mask_n
    neg_u = ((~x_u) + 1) & mask_n
    return _sign_extend_int64(neg_u, n_bits)


def ones_complement_negation(x: np.ndarray, n_bits: int = N_BITS_DEFAULT) -> np.ndarray:
    """One's-complement approximate negation: ~x in n_bits, sign-extended."""
    validate_word_width(n_bits)
    arr = np.asarray(x, dtype=np.int32)
    mask_n = np.int64((1 << n_bits) - 1)
    x_u = arr.astype(np.int64) & mask_n
    flipped = (~x_u) & mask_n
    return _sign_extend_int64(flipped, n_bits)


def truncated_carry_negation(
    x: np.ndarray,
    m: int,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Truncated-Carry Negation (TCN) with parameter *m* in [0, n_bits].
    Carry propagation is confined to the lower *m* bits; upper bits are bit-flipped.
    """
    validate_word_width(n_bits)
    if not (0 <= m <= n_bits):
        raise ValueError(f"Parameter m={m} must be in [0, {n_bits}] for n_bits={n_bits}.")

    arr = np.asarray(x, dtype=np.int32)
    mask_n = np.int64((1 << n_bits) - 1)
    low_mask = np.int64((1 << m) - 1)
    high_mask = mask_n ^ low_mask

    x_u = arr.astype(np.int64) & mask_n
    v_low = x_u & low_mask
    v_high = x_u & high_mask

    negate_low = (-v_low) & low_mask
    flip_high = (~v_high) & high_mask
    result_u = (flip_high | negate_low) & mask_n

    return _sign_extend_int64(result_u, n_bits)


def corrected_truncated_carry_negation(
    x: np.ndarray,
    m: int,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Corrected Truncated-Carry Negation (CTCN) with parameter *m* in [0, n_bits].
    Adds 2^m when (x & low_mask) == 0 (the carry-out condition from m-bit negation)
    for m > 0; m = 0 acts as the uncorrected ones-complement baseline.
    """
    validate_word_width(n_bits)
    if not (0 <= m <= n_bits):
        raise ValueError(f"Parameter m={m} must be in [0, {n_bits}] for n_bits={n_bits}.")

    arr = np.asarray(x, dtype=np.int32)
    mask_n = np.int64((1 << n_bits) - 1)
    low_mask = np.int64((1 << m) - 1)

    tcn_result = truncated_carry_negation(arr, m, n_bits).astype(np.int64) & mask_n

    if m == 0 or m == n_bits:
        correction = np.zeros_like(arr, dtype=np.int64)
    else:
        x_u = arr.astype(np.int64) & mask_n
        x_low = x_u & low_mask
        carry_out = (x_low == 0).astype(np.int64)
        correction = carry_out * np.int64(1 << m)

    corrected_u = (tcn_result + correction) & mask_n
    return _sign_extend_int64(corrected_u, n_bits)


def apply_negation(
    x: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """Unified dispatcher for all four negation architectures."""
    key = method.lower()
    if key == "exact":
        return exact_negation(x, n_bits=n_bits)
    elif key == "ones_cpl":
        return ones_complement_negation(x, n_bits=n_bits)
    elif key == "tcn":
        return truncated_carry_negation(x, m=m, n_bits=n_bits)
    elif key == "ctcn":
        return corrected_truncated_carry_negation(x, m=m, n_bits=n_bits)
    else:
        raise ValueError(
            f"Unknown negation method '{method}'. Choose from: {list(METHOD_NAMES.keys())}"
        )


def compute_negation_error(
    x: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """Compute element-wise signed error: approx_neg(x) - exact_neg(x)."""
    exact = exact_negation(x, n_bits=n_bits)
    approx = apply_negation(x, method, m, n_bits)
    return (approx.astype(np.int64) - exact.astype(np.int64)).astype(np.int32)


# ===========================================================================
# Independent Scalar Mathematical Reference Implementations (for verification)
# ===========================================================================

def _bits_from_int(val: int, n_bits: int) -> list[int]:
    """Return LSB-first bit list [b_0, ..., b_{n-1}] of two's-complement *val*."""
    mask = (1 << n_bits) - 1
    u = int(val) & mask
    return [(u >> i) & 1 for i in range(n_bits)]


def _int_from_bits(bits: list[int]) -> int:
    """Convert LSB-first bit list to signed Python int."""
    n = len(bits)
    u = sum((b & 1) << i for i, b in enumerate(bits))
    if bits[-1] == 1:
        return u - (1 << n)
    return u


def ref_exact_negation_scalar(val: int, n_bits: int = N_BITS_DEFAULT) -> int:
    """Independent bit-by-bit ripple-carry (~x + 1) reference."""
    bits = _bits_from_int(val, n_bits)
    inv = [1 - b for b in bits]
    carry = 1
    out = []
    for b in inv:
        s = b ^ carry
        carry = b & carry
        out.append(s)
    return _int_from_bits(out)


def ref_ones_complement_scalar(val: int, n_bits: int = N_BITS_DEFAULT) -> int:
    """Independent bit-by-bit (~x) reference."""
    bits = _bits_from_int(val, n_bits)
    return _int_from_bits([1 - b for b in bits])


def ref_tcn_scalar(val: int, m: int, n_bits: int = N_BITS_DEFAULT) -> int:
    """Independent bit-by-bit TCN reference (carry stops after bit m-1)."""
    bits = _bits_from_int(val, n_bits)
    inv = [1 - b for b in bits]
    carry = 1 if m > 0 else 0
    out = []
    for i, b in enumerate(inv):
        if i < m:
            s = b ^ carry
            carry = b & carry
            out.append(s)
        else:
            out.append(b)
    return _int_from_bits(out)


def ref_ctcn_scalar(val: int, m: int, n_bits: int = N_BITS_DEFAULT) -> int:
    """Independent bit-by-bit CTCN reference (NOR carry predictor + upper increment)."""
    if m == 0:
        return ref_ones_complement_scalar(val, n_bits)
    if m >= n_bits:
        return ref_exact_negation_scalar(val, n_bits)
    bits = _bits_from_int(val, n_bits)
    tcn_bits = _bits_from_int(ref_tcn_scalar(val, m, n_bits), n_bits)
    # NOR of lower m bits: 1 iff all bits[0..m-1] are 0
    carry = 1 if all(bits[i] == 0 for i in range(m)) else 0
    out = list(tcn_bits)
    for i in range(m, n_bits):
        s = out[i] ^ carry
        carry = out[i] & carry
        out[i] = s
    return _int_from_bits(out)


def _sign_extend_int64(value_unsigned: np.ndarray, n_bits: int) -> np.ndarray:
    """Sign-extend an n-bit unsigned value stored in int64 -> int32."""
    value_unsigned = value_unsigned.astype(np.int64)
    sign_bit = np.int64(1 << (n_bits - 1))
    result = np.where(
        (value_unsigned & sign_bit) != 0,
        value_unsigned - np.int64(1 << n_bits),
        value_unsigned,
    )
    return result.astype(np.int32)
