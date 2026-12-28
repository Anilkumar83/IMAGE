"""Arithmetic golden dataset validator (independent scalar reference verification)."""

from __future__ import annotations

from backend.src.golden_reference import ArithmeticGoldenDataset
from backend.src.negation_methods import (
    ref_ctcn_scalar,
    ref_exact_scalar,
    ref_ones_scalar,
    ref_tcn_scalar,
)


def _scalar_ref(val: int, method: str, m: int, bit_width: int) -> int:
    if method == "exact":
        return ref_exact_scalar(val, bit_width)
    if method == "ones_cpl":
        return ref_ones_scalar(val, bit_width)
    if method == "tcn":
        return ref_tcn_scalar(val, m, bit_width)
    if method == "ctcn":
        return ref_ctcn_scalar(val, m, bit_width)
    raise ValueError(f"Unknown method '{method}'.")


def validate_arithmetic_dataset(arith: ArithmeticGoldenDataset) -> dict:
    """Validate range, carry flags, exact outputs, and approximate outputs independently."""
    checks = []
    errors = []
    warnings = []

    w = arith.bit_width
    s_min = -(1 << (w - 1))
    s_max = (1 << (w - 1)) - 1

    # Range check
    in_min = int(arith.input_signed.min())
    in_max = int(arith.input_signed.max())
    in_ok = (in_min >= s_min) and (in_max <= s_max)
    checks.append({"name": "arithmetic_input_range", "status": "PASS" if in_ok else "FAIL", "detail": f"[{in_min}, {in_max}] within [{s_min}, {s_max}]"})
    if not in_ok:
        errors.append(f"Input values out of {w}-bit signed range.")

    # Boundary coverage check
    in_set = set(int(v) for v in arith.input_signed.tolist())
    required_bounds = {0, 1, -1, s_max, s_min}
    bounds_ok = required_bounds.issubset(in_set)
    checks.append({"name": "arithmetic_boundary_coverage", "status": "PASS" if bounds_ok else "WARNING", "detail": f"Missing={sorted(required_bounds - in_set)}"})
    if not bounds_ok:
        warnings.append(f"Boundary values missing: {sorted(required_bounds - in_set)}")

    # Parameter validity check
    m_ok = 0 <= arith.parameter_m <= w
    checks.append({"name": "arithmetic_parameter_m_valid", "status": "PASS" if m_ok else "FAIL", "detail": f"m={arith.parameter_m}, valid=[0,{w}]"})
    if not m_ok:
        errors.append(f"Parameter m={arith.parameter_m} outside [0, {w}].")

    # Independent scalar reference comparison (all vectors)
    exact_mismatches = 0
    approx_mismatches = 0
    carry_mismatches = 0
    low_mask = (1 << arith.parameter_m) - 1

    for i in range(arith.vector_count):
        x = int(arith.input_signed[i])
        ref_ex = _scalar_ref(x, "exact", 0, w)
        ref_ap = _scalar_ref(x, arith.method, arith.parameter_m, w)
        if int(arith.exact_signed[i]) != ref_ex:
            exact_mismatches += 1
        if int(arith.approx_signed[i]) != ref_ap:
            approx_mismatches += 1
        if arith.method == "ctcn" and 1 <= arith.parameter_m < w:
            exp_carry = 1 if ((x & ((1 << w) - 1)) & low_mask) == 0 else 0
            if int(arith.carry_out[i]) != exp_carry:
                carry_mismatches += 1

    checks.append({"name": "independent_exact_match", "status": "PASS" if exact_mismatches == 0 else "FAIL", "detail": f"mismatches={exact_mismatches}/{arith.vector_count}"})
    checks.append({"name": "independent_approx_match", "status": "PASS" if approx_mismatches == 0 else "FAIL", "detail": f"mismatches={approx_mismatches}/{arith.vector_count}"})
    checks.append({"name": "carry_condition_match", "status": "PASS" if carry_mismatches == 0 else "FAIL", "detail": f"mismatches={carry_mismatches}/{arith.vector_count}"})
    if exact_mismatches:
        errors.append(f"{exact_mismatches} exact negation mismatches vs scalar reference.")
    if approx_mismatches:
        errors.append(f"{approx_mismatches} approximate negation mismatches vs scalar reference.")
    if carry_mismatches:
        errors.append(f"{carry_mismatches} carry_out flag mismatches.")

    status = "FAIL" if errors else ("WARNING" if warnings else "PASS")
    return {"status": status, "checks": checks, "errors": errors, "warnings": warnings}
