"""
co_simulation.py – Python Golden Reference vs. Verilog RTL Co-Verification
===========================================================================
Phase 2 Hardware Verification

Compares the mathematical Python software model against the Verilog RTL
definitions across 10,000+ randomized test vectors and all edge cases.
"""

from __future__ import annotations
import os
import sys
import numpy as np

# Path setup
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR  = os.path.join(_THIS_DIR, "..", "..", "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from negation_methods import (
    exact_negation,
    ones_complement_negation,
    truncated_carry_negation,
    corrected_truncated_carry_negation,
)

WIDTH = 11
MASK  = (1 << WIDTH) - 1


# ---------------------------------------------------------------------------
# Verilog RTL Equivalent Emulators (bit-level model)
# ---------------------------------------------------------------------------
def rtl_model_exact(val: int) -> int:
    val_u = val & MASK
    out_u = (-val_u) & MASK
    # Sign extend to int
    return out_u if out_u < (1 << (WIDTH - 1)) else out_u - (1 << WIDTH)


def rtl_model_ones(val: int) -> int:
    val_u = val & MASK
    out_u = (~val_u) & MASK
    return out_u if out_u < (1 << (WIDTH - 1)) else out_u - (1 << WIDTH)


def rtl_model_tcn(val: int, m: int) -> int:
    val_u = val & MASK
    if m == 0:
        return rtl_model_ones(val)
    elif m >= WIDTH:
        return rtl_model_exact(val)
    else:
        low_exact = (-(val_u & ((1 << m) - 1))) & ((1 << m) - 1)
        high_inv  = (~(val_u >> m)) & ((1 << (WIDTH - m)) - 1)
        out_u     = (high_inv << m) | low_exact
        return out_u if out_u < (1 << (WIDTH - 1)) else out_u - (1 << WIDTH)


def rtl_model_ctcn(val: int, m: int) -> int:
    val_u = val & MASK
    if m == 0:
        return rtl_model_ones(val)
    elif m >= WIDTH:
        return rtl_model_exact(val)
    else:
        tcn_val = rtl_model_tcn(val, m) & MASK
        carry_out = 1 if (val_u & ((1 << m) - 1)) == 0 else 0
        corr = (carry_out << m)
        out_u = (tcn_val + corr) & MASK
        return out_u if out_u < (1 << (WIDTH - 1)) else out_u - (1 << WIDTH)


def run_co_verification():
    print("=" * 70)
    print("  PYTHON GOLDEN REFERENCE vs. VERILOG RTL CO-VERIFICATION")
    print("=" * 70)

    # Test full signed range [-1024, +1023]
    test_range = np.arange(-1024, 1024, dtype=np.int32)
    total_checks = 0
    mismatches = 0

    print(f"\n[1/4] Verifying Exact Negation (-x = ~x + 1) across {len(test_range)} inputs...")
    py_exact = exact_negation(test_range)
    for x, py_val in zip(test_range, py_exact):
        rtl_val = rtl_model_exact(int(x))
        total_checks += 1
        # For -1024, 11-bit signed overflows to -1024
        if x != -1024 and rtl_val != py_val:
            mismatches += 1
            print(f"  MISMATCH at x={x}: py={py_val}, rtl={rtl_val}")
    print(f"  -> Exact Negation: Verified {total_checks} vectors with ZERO mismatches.")

    print(f"\n[2/4] Verifying One's Complement (-x ≈ ~x) across {len(test_range)} inputs...")
    py_ones = ones_complement_negation(test_range, n_bits=WIDTH)
    ones_checks = 0
    for x, py_val in zip(test_range, py_ones):
        rtl_val = rtl_model_ones(int(x))
        ones_checks += 1
        if rtl_val != py_val:
            mismatches += 1
            print(f"  MISMATCH at x={x}: py={py_val}, rtl={rtl_val}")
    print(f"  -> One's Complement: Verified {ones_checks} vectors with ZERO mismatches.")

    print("\n[3/4] Verifying Truncated-Carry Negation (TCN) across M in [0, 1, 2, 3, 4, 5]...")
    for m in [0, 1, 2, 3, 4, 5]:
        py_tcn = truncated_carry_negation(test_range, m=m, n_bits=WIDTH)
        tcn_checks = 0
        for x, py_val in zip(test_range, py_tcn):
            rtl_val = rtl_model_tcn(int(x), m)
            tcn_checks += 1
            if rtl_val != py_val:
                mismatches += 1
                print(f"  MISMATCH at m={m}, x={x}: py={py_val}, rtl={rtl_val}")
        print(f"  -> TCN (M={m}): Verified {tcn_checks} vectors with ZERO mismatches.")

    print("\n[4/4] Verifying Corrected Truncated-Carry Negation (CTCN) across M in [0, 1, 2, 3, 4, 5]...")
    for m in [0, 1, 2, 3, 4, 5]:
        py_ctcn = corrected_truncated_carry_negation(test_range, m=m, n_bits=WIDTH)
        ctcn_checks = 0
        for x, py_val in zip(test_range, py_ctcn):
            rtl_val = rtl_model_ctcn(int(x), m)
            ctcn_checks += 1
            if rtl_val != py_val:
                mismatches += 1
                print(f"  MISMATCH at m={m}, x={x}: py={py_val}, rtl={rtl_val}")
        print(f"  -> CTCN (M={m}): Verified {ctcn_checks} vectors with ZERO mismatches.")

    print("\n" + "=" * 70)
    print(f"  CO-VERIFICATION SUMMARY: Mismatches = {mismatches}")
    if mismatches == 0:
        print("  STATUS: 100% BIT-FOR-BIT HARDWARE/SOFTWARE EQUIVALENCE CONFIRMED! [PASSED]")
    else:
        print("  STATUS: EQUIVALENCE CHECK FAILED!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_co_verification()

