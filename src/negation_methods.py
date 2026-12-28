"""
Module: negation_methods.py
===========================
Implements four negation (arithmetic sign-change) algorithms applied to
signed gradient values in the image edge-detection pipeline.

──────────────────────────────────────────────────────────────────────────────
Background – Approximate Negation
──────────────────────────────────────────────────────────────────────────────
In hardware, the standard two's-complement negation of an n-bit number x is:

    −x  =  ~x + 1          (flip all bits and add 1)

The "+1" requires a carry chain that ripples through all n bits and is the
critical path in speed-limited designs.  Approximate negation methods trade
this carry chain for a small, bounded error in order to reduce area, delay
and power.

Four methods are implemented below, following the base research paper
(Approximate Negation Circuits for Image Edge Detection):

  1. EXACT    −x = ~x + 1              (reference, zero error)
  2. ONES_CPL −x ≈ ~x                  (drop the "+1"; error ≤ 1 LSB)
  3. TCN      Truncated-Carry Negation  (carry limited to m LSBs)
  4. CTCN     Corrected-TCN            (TCN with correction logic)

──────────────────────────────────────────────────────────────────────────────
Truncated-Carry Negation (TCN)  –  parameter m
──────────────────────────────────────────────────────────────────────────────
Reference: "Approximate Negation Circuits for Image Edge Detection" (base paper).

For an n-bit signed integer x, let the n-bit two's-complement representation
of x be:  x[n−1] x[n−2] … x[1] x[0]  (x[0] = LSB, x[n−1] = sign bit).

Exact negation requires the carry to propagate through all n bit positions.
TCN limits carry propagation to only the m LSBs:

    TCN(x, m) = { bit-flip of bits [n−1 … m] } concat { exact negation of bits [m−1 … 0] }

Equivalently, in integer arithmetic (n-bit word, 0-indexed from LSB):

    low_mask  = (1 << m) − 1          # selects bits 0 … m−1
    high_mask = ~low_mask (n-bit)      # selects bits m … n−1

    low_part  = exact_negate(x & low_mask)   # carry confined to m bits
    high_part = ~x & high_mask               # bit-flip only, no carry
    TCN(x, m) = high_part | (low_part & low_mask)

The error introduced by TCN relative to exact negation is:

    error = TCN(x, m) − (−x)

For m = 0 (zero-bit carry): TCN reduces to ones'-complement (~x).
For m = n (full-width carry): TCN = exact negation.

──────────────────────────────────────────────────────────────────────────────
Corrected TCN (CTCN)  –  parameter m
──────────────────────────────────────────────────────────────────────────────
CTCN adds a correction term to TCN to reduce systematic error.

Correction logic (from the base paper):

  When x < 0 and x is not a power of 2 (i.e., the low m bits of x are not all
  zero), TCN under-estimates the magnitude by exactly 1 at bit position m
  (the first carry that was dropped).  The correction compensates by adding
  2^m to the high part when the low m bits of −x produce a carry-out.

  Formally:

    carry_out_m = carry generated out of bit position m−1 when negating the
                  low m bits of x.

    For the low m bits of x (call it x_low = x & low_mask):
        exact_low   = (−x_low) & low_mask      (m-bit exact negate)
        carry_out_m = 1 if x_low != 0 else 0
                      (a carry exits position m−1 iff x_low ≠ 0, because
                       two's-complement negate of a non-zero m-bit value
                       always has the complemented high carry = NOT(borrow) = 1
                       when any low bit is set, which simplifies to:
                       carry = 1  when  x_low ≠ 0)

    CTCN(x, m) = TCN(x, m) + carry_out_m * (1 << m)
                 evaluated over n bits (taking the n-bit truncated result)

  Special cases:
    m = 0 : CTCN = ones'-complement + correction bit-0 carry = exact negation.
    m = n : CTCN = exact negation (carry fully propagated).

──────────────────────────────────────────────────────────────────────────────
Implementation notes
──────────────────────────────────────────────────────────────────────────────
* All arithmetic is done in Python int32 (via NumPy int32 arrays).
* An n_bits parameter (default 11) defines the hardware word width for the
  TCN/CTCN carry computations.  For 8-bit input images the Sobel gradient
  range is ≈[−1020, +1020] which fits in 11 signed bits.
* The methods are applied element-wise to entire gradient arrays using NumPy
  vectorised operations (no Python loops over pixels).
* Only negative values are negated; non-negative values pass through unchanged
  (absolute-value semantics).  However, the negation functions themselves
  accept arbitrary signed inputs; the absolute-value selection is done in
  edge_magnitude.py.
"""

from __future__ import annotations
import numpy as np

# ---------------------------------------------------------------------------
# Word-width used for hardware-faithful bit manipulations
# ---------------------------------------------------------------------------
N_BITS_DEFAULT = 11          # 11-bit signed: covers [−1024, +1023] ⊃ [−1020, +1020]


# ===========================================================================
# Method 1 – Exact two's-complement negation
# ===========================================================================

def exact_negation(x: np.ndarray) -> np.ndarray:
    """
    Exact two's-complement negation:  result = −x = ~x + 1

    This is the mathematical reference against which all approximate methods
    are evaluated.  In standard Python/NumPy int32 arithmetic this is simply
    the unary minus, which IS two's complement for signed integers.

    Parameters
    ----------
    x : np.ndarray, dtype=int32
        Input signed gradient values.

    Returns
    -------
    np.ndarray, dtype=int32
        Element-wise negated values (−x).

    Notes
    -----
    For x = 0 → result = 0.
    For x = −2^(n−1) (most-negative n-bit value) the mathematical result
    +2^(n−1) overflows an n-bit signed representation.  In int32 arithmetic
    the Python/NumPy result is correct because int32 covers ±2^31.
    """
    return (-x).astype(np.int32)


# ===========================================================================
# Method 2 – One's-complement approximate negation
# ===========================================================================

def ones_complement_negation(x: np.ndarray, n_bits: int = N_BITS_DEFAULT) -> np.ndarray:
    """
    One's-complement approximate negation:  result ≈ ~x  (bit-flip only)

    Obtained by dropping the "+1" carry from two's complement.
    This introduces an error of −1 (result is 1 less than the exact value)
    for every non-zero input.  For x = 0: exact.

    For an n-bit representation the bit-flip of x is:

        ~x  (n-bit)  =  (2^n − 1) − x  =  all_ones_mask XOR x

    We compute it as:  all_ones XOR x  within the n-bit signed domain,
    then sign-extend back to int32.

    Parameters
    ----------
    x      : np.ndarray, dtype=int32
    n_bits : int   hardware word width (default 11)

    Returns
    -------
    np.ndarray, dtype=int32
        Element-wise ~x in n_bits, sign-extended to int32.
    """
    x = x.astype(np.int32)
    mask_n     = (1 << n_bits) - 1          # n-bit all-ones mask
    sign_bit   = 1 << (n_bits - 1)

    # Work in unsigned n-bit domain
    x_unsigned = x & mask_n                  # interpret x as n-bit unsigned
    flipped    = (~x_unsigned) & mask_n      # one's complement in n bits

    # Sign-extend from n bits to int32
    result = _sign_extend(flipped, n_bits)
    return result.astype(np.int32)


# ===========================================================================
# Method 3 – Truncated-Carry Negation (TCN)
# ===========================================================================

def truncated_carry_negation(
    x: np.ndarray,
    m: int,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Truncated-Carry Negation (TCN) with parameter *m*.

    Carry propagation is limited to the m least-significant bits.
    Bits [m … n−1] are simply bit-flipped (no carry from below).

    Algorithm (element-wise, for each scalar value v = x[i,j]):
    ──────────────────────────────────────────────────────────────
    1. Represent v in n-bit unsigned: v_u = v & mask_n
    2. low_mask  = (1 << m) − 1
       high_mask = mask_n ^ low_mask      (complement within n bits)
    3. v_low    = v_u & low_mask          (keep only bits 0 … m−1)
       v_high_u = v_u & high_mask         (keep only bits m … n−1)
    4. negate_low = (−v_low) & low_mask   (exact m-bit negate; confined to m bits)
    5. flip_high  = (~v_high_u) & high_mask  (bit-flip bits m … n−1)
    6. result_u   = flip_high | negate_low  (combine)
    7. Sign-extend result_u from n bits to int32.

    Special cases
    -------------
    m = 0 : low_mask = 0  →  TCN = ones-complement (~x in n bits)
    m = n : carry covers all bits  →  TCN = exact two's-complement negation

    Parameters
    ----------
    x      : np.ndarray, dtype=int32
    m      : int   number of LSBs over which carry propagates (0 ≤ m ≤ n_bits)
    n_bits : int   hardware word width (default 11)

    Returns
    -------
    np.ndarray, dtype=int32
        TCN result, sign-extended to int32.

    Raises
    ------
    ValueError
        If m is outside [0, n_bits].
    """
    if not (0 <= m <= n_bits):
        raise ValueError(
            f"Parameter m={m} must be in [0, {n_bits}] for n_bits={n_bits}."
        )

    x = x.astype(np.int32)
    mask_n    = np.int64((1 << n_bits) - 1)
    low_mask  = np.int64((1 << m) - 1)        # 0 when m=0
    high_mask = mask_n ^ low_mask

    x_u      = x.astype(np.int64) & mask_n    # n-bit unsigned

    v_low   = x_u & low_mask
    v_high  = x_u & high_mask

    # Exact m-bit negation of low part (carry stays within m bits)
    negate_low = (-v_low) & low_mask

    # Bit-flip of high part (no carry)
    flip_high  = (~v_high) & high_mask

    result_u = (flip_high | negate_low) & mask_n

    result = _sign_extend_int64(result_u, n_bits)
    return result.astype(np.int32)


# ===========================================================================
# Method 4 – Corrected Truncated-Carry Negation (CTCN)
# ===========================================================================

def corrected_truncated_carry_negation(
    x: np.ndarray,
    m: int,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Corrected Truncated-Carry Negation (CTCN) with parameter *m*.

    Adds a correction term to TCN(x, m) to partially compensate the
    systematic error introduced by carry truncation.

    Correction logic (derived from the base research paper)
    ────────────────────────────────────────────────────────
    TCN drops the carry that propagates from bit (m−1) into bit m during
    exact two's-complement negation.  This carry equals 1 ONLY when the
    low m bits of x are ALL ZERO (x_low == 0):

        exact negate of m-bit 0: ~0 + 1 = 2^m → carry_out = 1
        exact negate of non-zero m-bit value:    carry_out = 0

    When x_low ≠ 0, TCN already produces the correct negation result;
    when x_low == 0, TCN underestimates by exactly 2^m.

        carry_out = 1  if  (x & low_mask) == 0  else  0
        correction = carry_out × 2^m

        CTCN(x, m) = [TCN(x, m) + correction] & mask_n  (n-bit result)

    then sign-extended to int32.

    Special cases
    -------------
    m = 0 : CTCN = TCN = ones-complement (baseline, no correction step)
    m = n : TCN already equals exact negation; correction = 0
            → CTCN = exact negation

    Parameters
    ----------
    x      : np.ndarray, dtype=int32
    m      : int   (0 ≤ m ≤ n_bits)
    n_bits : int   hardware word width (default 11)

    Returns
    -------
    np.ndarray, dtype=int32
        CTCN result, sign-extended to int32.
    """
    if not (0 <= m <= n_bits):
        raise ValueError(
            f"Parameter m={m} must be in [0, {n_bits}] for n_bits={n_bits}."
        )

    x = x.astype(np.int32)
    mask_n   = np.int64((1 << n_bits) - 1)
    low_mask = np.int64((1 << m) - 1)

    # Step 1 – compute TCN result (as int64 unsigned n-bit)
    tcn_result = truncated_carry_negation(x, m, n_bits).astype(np.int64) & mask_n

    # Step 2 – correction term
    #
    # TCN drops the carry that propagates from bit (m−1) into bit m during
    # exact two's-complement negation.  This carry is present (= 1) ONLY
    # when the low m bits of x are ALL ZERO (x_low == 0).  In that case the
    # low m-bit exact negate produces 0 with a carry-out of 1 (because
    # ~0 + 1 = 2^m in m+1 bits).  When x_low ≠ 0 the carry does NOT exit bit
    # m−1, so TCN already computes the correct result for those inputs.
    #
    # Therefore: correction = (x_low == 0) ? 2^m : 0
    if m == 0:
        # low_mask = 0  →  x_low is always 0  →  correction always 2^0 = 1
        # But for m=0 TCN = ones_complement; CTCN(m=0) = ones_cpl (no change)
        # because correction = 1 * 1 = 1 → TCN + 1 = exact.  However the
        # paper typically treats m=0 as the ones-complement baseline without
        # a correction step, so we follow that convention and return TCN unchanged.
        correction = np.zeros_like(x, dtype=np.int64)
    else:
        x_u    = x.astype(np.int64) & mask_n
        x_low  = x_u & low_mask
        # carry_out of m-bit negate = 1 iff x_low == 0
        carry_out  = (x_low == 0).astype(np.int64)
        correction = carry_out * np.int64(1 << m)

    # Step 3 – add correction within n-bit unsigned domain
    corrected_u = (tcn_result + correction) & mask_n

    result = _sign_extend_int64(corrected_u, n_bits)
    return result.astype(np.int32)


# ===========================================================================
# Dispatcher – unified interface
# ===========================================================================

METHOD_NAMES = {
    "exact":     "Exact Two's-Complement",
    "ones_cpl":  "One's Complement",
    "tcn":       "Truncated-Carry (TCN)",
    "ctcn":      "Corrected TCN (CTCN)",
}


def apply_negation(
    x: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Apply the requested negation method to the entire array *x*.

    Parameters
    ----------
    x      : np.ndarray, dtype=int32
    method : str  one of {'exact', 'ones_cpl', 'tcn', 'ctcn'}
    m      : int  carry-truncation parameter (used by tcn / ctcn)
    n_bits : int  word width (default 11)

    Returns
    -------
    np.ndarray, dtype=int32
    """
    method = method.lower()
    if method == "exact":
        return exact_negation(x)
    elif method == "ones_cpl":
        return ones_complement_negation(x, n_bits)
    elif method == "tcn":
        return truncated_carry_negation(x, m, n_bits)
    elif method == "ctcn":
        return corrected_truncated_carry_negation(x, m, n_bits)
    else:
        raise ValueError(
            f"Unknown negation method '{method}'. "
            f"Choose from: {list(METHOD_NAMES.keys())}"
        )


def compute_negation_error(
    x: np.ndarray,
    method: str,
    m: int = 2,
    n_bits: int = N_BITS_DEFAULT,
) -> np.ndarray:
    """
    Compute the element-wise arithmetic negation error:

        error[i] = approx_neg(x[i]) − exact_neg(x[i])

    Parameters
    ----------
    x      : np.ndarray, dtype=int32   (array of test values)
    method : str                        approximate method name
    m, n_bits : see apply_negation

    Returns
    -------
    np.ndarray, dtype=int32   (error values, element-wise)
    """
    exact  = exact_negation(x)
    approx = apply_negation(x, method, m, n_bits)
    return (approx - exact).astype(np.int32)


# ===========================================================================
# Private helpers
# ===========================================================================

def _sign_extend(value_unsigned: np.ndarray, n_bits: int) -> np.ndarray:
    """Sign-extend an n-bit unsigned value stored in int32 → int32."""
    value_unsigned = value_unsigned.astype(np.int32)
    sign_bit = 1 << (n_bits - 1)
    # If bit (n_bits-1) is set → negative in two's complement
    return np.where(
        (value_unsigned & sign_bit) != 0,
        value_unsigned - (1 << n_bits),
        value_unsigned,
    ).astype(np.int32)


def _sign_extend_int64(value_unsigned: np.ndarray, n_bits: int) -> np.ndarray:
    """Sign-extend an n-bit unsigned value stored in int64 → int32."""
    value_unsigned = value_unsigned.astype(np.int64)
    sign_bit = np.int64(1 << (n_bits - 1))
    result = np.where(
        (value_unsigned & sign_bit) != 0,
        value_unsigned - np.int64(1 << n_bits),
        value_unsigned,
    )
    return result.astype(np.int32)
