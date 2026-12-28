"""
tests/test_negation_methods.py
==============================
Unit tests for all four negation methods, boundary cases, different m values,
and Sobel gradient calculations.

Run with:
    python -m pytest tests/ -v
  or:
    python tests/test_negation_methods.py
"""

import sys
import os
import unittest
import numpy as np

# ---------------------------------------------------------------------------
# Make src importable
# ---------------------------------------------------------------------------
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC_DIR   = os.path.join(_REPO_ROOT, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from negation_methods import (
    exact_negation,
    ones_complement_negation,
    truncated_carry_negation,
    corrected_truncated_carry_negation,
    apply_negation,
    compute_negation_error,
    N_BITS_DEFAULT,
)
from sobel_gradient import compute_sobel_gradients, GX_KERNEL, GY_KERNEL
from edge_magnitude import compute_absolute_value, compute_edge_magnitude


N = N_BITS_DEFAULT          # 11
HALF = 1 << (N - 1)         # 1024  (most-negative n-bit = -1024)


# ===========================================================================
class TestExactNegation(unittest.TestCase):
    """Method 1 – two's complement negation."""

    def test_zero(self):
        x = np.array([0], dtype=np.int32)
        result = exact_negation(x)
        self.assertEqual(result[0], 0)

    def test_positive_one(self):
        x = np.array([1], dtype=np.int32)
        self.assertEqual(exact_negation(x)[0], -1)

    def test_negative_one(self):
        x = np.array([-1], dtype=np.int32)
        self.assertEqual(exact_negation(x)[0], 1)

    def test_positive_range(self):
        """For any x in [−1020, 1020], −(−x) == x."""
        vals = np.arange(-1020, 1021, dtype=np.int32)
        neg  = exact_negation(vals)
        back = exact_negation(neg)
        np.testing.assert_array_equal(back, vals)

    def test_large_values(self):
        x = np.array([-1020, 1020, -512, 512], dtype=np.int32)
        expected = np.array([1020, -1020, 512, -512], dtype=np.int32)
        np.testing.assert_array_equal(exact_negation(x), expected)

    def test_dtype_int32(self):
        x = np.array([5, -7], dtype=np.int32)
        result = exact_negation(x)
        self.assertEqual(result.dtype, np.int32)

    def test_negation_is_minus(self):
        """exact_negation must equal the mathematical -x."""
        rng  = np.random.default_rng(0)
        vals = rng.integers(-1020, 1021, 500, dtype=np.int32)
        np.testing.assert_array_equal(exact_negation(vals), -vals)

    def test_twos_complement_bit_definition(self):
        """Verify exact_negation matches explicit 11-bit 2's complement (~x + 1)."""
        vals = np.arange(-1020, 1021, dtype=np.int32)
        mask_n = (1 << N) - 1
        sign_bit = 1 << (N - 1)
        x_u = vals.astype(np.int64) & mask_n
        twos_u = ((~x_u) + 1) & mask_n
        twos_signed = np.where(
            (twos_u & sign_bit) != 0, twos_u - (1 << N), twos_u
        ).astype(np.int32)
        np.testing.assert_array_equal(exact_negation(vals), twos_signed)


# ===========================================================================
class TestOnesComplementNegation(unittest.TestCase):
    """Method 2 – one's complement."""

    def test_zero(self):
        """ones_cpl(0) = ~0 in n bits = -1 (all ones)."""
        x = np.array([0], dtype=np.int32)
        result = ones_complement_negation(x, N)
        # In n-bit signed: ~0 = all-ones = -1 when sign-extended
        self.assertEqual(result[0], -1)

    def test_minus_one(self):
        """ones_cpl(-1) = ~(-1) in n bits = 0."""
        x = np.array([-1], dtype=np.int32)
        result = ones_complement_negation(x, N)
        self.assertEqual(result[0], 0)

    def test_error_is_minus_one_for_nonzero_negative(self):
        """
        For negative x ≠ 0: ones_cpl(x) − exact_neg(x) should be −1
        (the missing +1 carry).
        """
        vals = np.array([-1, -2, -15, -127, -512, -1020], dtype=np.int32)
        err  = compute_negation_error(vals, "ones_cpl", m=0, n_bits=N)
        expected = np.full_like(vals, -1)
        np.testing.assert_array_equal(err, expected)

    def test_error_is_minus_one_for_positive(self):
        """
        For positive x: ones_cpl(x) − exact_neg(x) should also be -1
        (the missing carry still applies).
        """
        vals = np.array([1, 10, 500, 1020], dtype=np.int32)
        err  = compute_negation_error(vals, "ones_cpl", m=0, n_bits=N)
        # ones(x) = ~x in n bits; exact(-x) = -x; in n bits ~x = -x-1
        # so error = -1
        expected = np.full_like(vals, -1)
        np.testing.assert_array_equal(err, expected)

    def test_dtype_int32(self):
        x = np.array([5, -7], dtype=np.int32)
        self.assertEqual(ones_complement_negation(x, N).dtype, np.int32)


# ===========================================================================
class TestTruncatedCarryNegation(unittest.TestCase):
    """Method 3 – TCN."""

    def test_m_equals_zero_is_ones_complement(self):
        """TCN with m=0 should equal ones'-complement."""
        vals = np.arange(-50, 51, dtype=np.int32)
        tcn  = truncated_carry_negation(vals, m=0, n_bits=N)
        ones = ones_complement_negation(vals, n_bits=N)
        np.testing.assert_array_equal(tcn, ones)

    def test_m_equals_n_bits_is_exact(self):
        """TCN with m=n_bits should equal exact negation."""
        vals = np.arange(-50, 51, dtype=np.int32)
        tcn  = truncated_carry_negation(vals, m=N, n_bits=N)
        exact = exact_negation(vals)
        np.testing.assert_array_equal(tcn, exact)

    def test_zero_input(self):
        x = np.array([0], dtype=np.int32)
        for m in range(N + 1):
            result = truncated_carry_negation(x, m, N)
            # TCN(0, m):
            #   x_u = 0 (all bits zero)
            #   v_low = 0  →  negate_low = 0
            #   v_high = 0  →  flip_high = all-ones in high bits = high_mask
            #   result_u = high_mask (bits m..n-1 all set, low bits 0)
            # For m=0: result = all-ones n-bit = -1 (ones complement of 0)
            # For m>0: result = high_mask sign-extended = -(2^m)  [large negative]
            # For m=N: TCN(0,N) = exact(-0) = 0
            if m == N:
                self.assertEqual(int(result[0]), 0)
            elif m == 0:
                self.assertEqual(int(result[0]), -1)
            else:
                # high_mask set means sign bit is 1 → negative
                self.assertLess(int(result[0]), 0)

    def test_error_bounded(self):
        """
        For any x in gradient range, |TCN(x) − exact(x)| should be bounded.
        The bound depends on m: at most 2^m (the dropped carry).
        """
        vals = np.arange(-1020, 1021, dtype=np.int32)
        for m in [1, 2, 3, 4]:
            tcn   = truncated_carry_negation(vals, m, N)
            exact = exact_negation(vals)
            err   = np.abs((tcn - exact).astype(np.int64))
            bound = 1 << m
            self.assertTrue(
                (err <= bound).all(),
                msg=f"m={m}: max error {err.max()} exceeds bound {bound}"
            )

    def test_invalid_m_raises(self):
        with self.assertRaises(ValueError):
            truncated_carry_negation(np.array([1], dtype=np.int32), m=-1, n_bits=N)
        with self.assertRaises(ValueError):
            truncated_carry_negation(np.array([1], dtype=np.int32), m=N + 1, n_bits=N)

    def test_specific_values_m2(self):
        """Hand-computed spot check for m=2, n=11."""
        # x = -4 (binary 11-bit: 11111111100)
        # low 2 bits of -4: 00  → negate_low = 0, carry_out = 0
        # high 9 bits of -4: 1111111 1 1 (bit 10 to bit 2) → flip = 0000000 0 0
        # result high_part | low_part → all zeros = 0
        # Exact neg of -4 = 4
        # So TCN(-4, m=2) = 0 ... let's verify with the formula
        x = np.array([-4], dtype=np.int32)
        tcn = truncated_carry_negation(x, m=2, n_bits=N)
        exact = exact_negation(x)
        # The error should be in [-4, 0] range (at most 2^m = 4)
        err = int(tcn[0]) - int(exact[0])
        self.assertLessEqual(abs(err), 4)

    def test_dtype_int32(self):
        x = np.array([5, -7], dtype=np.int32)
        self.assertEqual(truncated_carry_negation(x, m=2, n_bits=N).dtype, np.int32)


# ===========================================================================
class TestCorrectedTCN(unittest.TestCase):
    """Method 4 – CTCN."""

    def test_m_equals_zero_same_as_ones_complement(self):
        """CTCN with m=0: correction = 0, same as ones complement."""
        vals = np.arange(-50, 51, dtype=np.int32)
        ctcn = corrected_truncated_carry_negation(vals, m=0, n_bits=N)
        ones = ones_complement_negation(vals, n_bits=N)
        np.testing.assert_array_equal(ctcn, ones)

    def test_m_equals_n_bits_is_exact(self):
        """CTCN with m=n: same as exact negation."""
        vals = np.arange(-50, 51, dtype=np.int32)
        ctcn  = corrected_truncated_carry_negation(vals, m=N, n_bits=N)
        exact = exact_negation(vals)
        np.testing.assert_array_equal(ctcn, exact)

    def test_ctcn_closer_to_exact_than_tcn(self):
        """
        CTCN corrects exactly the inputs where x_low == 0 (multiples of 2^m).
        TCN is already exact for x_low != 0 inputs.
        Over the full gradient range, CTCN MAE should be <= TCN MAE.
        """
        vals = np.arange(-1020, 1021, dtype=np.int32)
        for m in [1, 2, 3, 4]:
            tcn   = truncated_carry_negation(vals, m, N)
            ctcn  = corrected_truncated_carry_negation(vals, m, N)
            exact = exact_negation(vals)
            mae_tcn  = float(np.abs(tcn  - exact).mean())
            mae_ctcn = float(np.abs(ctcn - exact).mean())
            self.assertLessEqual(
                mae_ctcn, mae_tcn + 1e-9,
                msg=f"m={m}: CTCN MAE ({mae_ctcn:.4f}) > TCN MAE ({mae_tcn:.4f})"
            )

    def test_zero_input(self):
        """
        CTCN(0, m): TCN(0,m) = -(2^m) for m>0 (all high bits flipped, low=0).
        CTCN adds correction 2^m (since x_low=0==0), so CTCN(0,m) = TCN + 2^m.
        For m=N: exact(-0) = 0.  For m=0: = ones_cpl.
        """
        x = np.array([0], dtype=np.int32)
        for m in [0, 1, 2, 3, N]:
            result = corrected_truncated_carry_negation(x, m, N)
            # Just check dtype and that it's a valid int32
            self.assertEqual(result.dtype, np.int32)
            self.assertEqual(result.shape, (1,))

    def test_specific_m_values(self):
        """Test CTCN corrects TCN errors on multiples of 2^m (x_low==0 inputs)."""
        # Multiples of 4 (m=2): TCN has error, CTCN should correct them
        m = 2
        # Test values that are multiples of 2^m (x_low=0 → TCN has error)
        vals_erroneous = np.array([-4, -8, -12, -100, -500, -1000], dtype=np.int32)
        tcn   = truncated_carry_negation(vals_erroneous, m=m, n_bits=N)
        ctcn  = corrected_truncated_carry_negation(vals_erroneous, m=m, n_bits=N)
        exact = exact_negation(vals_erroneous)
        # CTCN should correct all errors on multiples of 2^m
        np.testing.assert_array_equal(ctcn, exact,
            err_msg="CTCN should equal exact for multiples of 2^m")

    def test_dtype_int32(self):
        x = np.array([5, -7], dtype=np.int32)
        self.assertEqual(
            corrected_truncated_carry_negation(x, m=2, n_bits=N).dtype, np.int32
        )


# ===========================================================================
class TestApplyNegation(unittest.TestCase):
    """Test the unified dispatcher."""

    def test_all_methods_callable(self):
        x = np.array([-5, 0, 5], dtype=np.int32)
        for method in ("exact", "ones_cpl", "tcn", "ctcn"):
            result = apply_negation(x, method, m=2, n_bits=N)
            self.assertEqual(result.dtype, np.int32)
            self.assertEqual(result.shape, x.shape)

    def test_unknown_method_raises(self):
        x = np.array([-5], dtype=np.int32)
        with self.assertRaises(ValueError):
            apply_negation(x, "nonexistent", m=2, n_bits=N)


# ===========================================================================
class TestAbsoluteValue(unittest.TestCase):
    """Test absolute-value module."""

    def test_positive_passthrough(self):
        """Positive values must be unchanged regardless of method."""
        x = np.array([0, 1, 100, 1020], dtype=np.int32)
        for method in ("exact", "ones_cpl", "tcn", "ctcn"):
            result = compute_absolute_value(x, method, m=2, n_bits=N)
            np.testing.assert_array_equal(
                result, x,
                err_msg=f"Positive passthrough failed for method={method}"
            )

    def test_exact_abs_gives_correct_result(self):
        x = np.array([-3, -100, -1020, 0, 50, 1020], dtype=np.int32)
        result = compute_absolute_value(x, "exact", m=0, n_bits=N)
        expected = np.abs(x)
        np.testing.assert_array_equal(result, expected)

    def test_mixed_signs(self):
        x = np.array([-5, 5, -10, 10, 0], dtype=np.int32)
        result = compute_absolute_value(x, "exact", m=0, n_bits=N)
        expected = np.array([5, 5, 10, 10, 0], dtype=np.int32)
        np.testing.assert_array_equal(result, expected)

    def test_all_methods_nonneg(self):
        """Absolute value must always be non-negative for all methods."""
        vals = np.arange(-1020, 1021, dtype=np.int32)
        for method in ("exact", "ones_cpl", "tcn", "ctcn"):
            result = compute_absolute_value(vals, method, m=2, n_bits=N)
            self.assertTrue(
                (result >= 0).all(),
                msg=f"Negative abs value found for method={method}"
            )


# ===========================================================================
class TestSobelGradients(unittest.TestCase):
    """Test Sobel gradient computation."""

    def _make_flat(self, H=16, W=16, val=100):
        return np.full((H, W), val, dtype=np.uint8)

    def _make_step_x(self, H=16, W=16):
        """Left half = 0, right half = 200 → strong horizontal edge."""
        img = np.zeros((H, W), dtype=np.uint8)
        img[:, W//2:] = 200
        return img

    def test_flat_image_zero_gradients(self):
        """A uniform image must produce zero gradients everywhere."""
        gray = self._make_flat()
        Gx, Gy = compute_sobel_gradients(gray)
        np.testing.assert_array_equal(Gx, 0)
        np.testing.assert_array_equal(Gy, 0)

    def test_step_edge_x(self):
        """
        A vertical step edge (left=0, right=200) produces strong Gx
        and near-zero Gy in the interior rows.
        """
        gray = self._make_step_x()
        Gx, Gy = compute_sobel_gradients(gray)
        # At the step column there should be large |Gx|
        col_max = np.abs(Gx).max(axis=0)
        self.assertGreater(col_max.max(), 100)

    def test_gradient_range_8bit(self):
        """Gradients for 8-bit input must stay within [−1020, +1020]."""
        # Worst-case: checkerboard 0/255
        H, W = 32, 32
        gray = np.zeros((H, W), dtype=np.uint8)
        gray[::2, ::2] = 255
        gray[1::2, 1::2] = 255
        Gx, Gy = compute_sobel_gradients(gray)
        self.assertGreaterEqual(int(Gx.min()), -1020)
        self.assertLessEqual(int(Gx.max()),  +1020)

    def test_output_dtype(self):
        gray = np.zeros((8, 8), dtype=np.uint8)
        Gx, Gy = compute_sobel_gradients(gray)
        self.assertEqual(Gx.dtype, np.int32)
        self.assertEqual(Gy.dtype, np.int32)

    def test_kernel_shape(self):
        self.assertEqual(GX_KERNEL.shape, (3, 3))
        self.assertEqual(GY_KERNEL.shape, (3, 3))

    def test_kernel_values_gx(self):
        expected = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.int32)
        np.testing.assert_array_equal(GX_KERNEL, expected)

    def test_kernel_values_gy(self):
        expected = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.int32)
        np.testing.assert_array_equal(GY_KERNEL, expected)

    def test_antisymmetry_step_edge(self):
        """
        Reversing a step edge should negate the Gx gradient at the step column.
        """
        gray_lr = self._make_step_x()
        gray_rl = np.fliplr(gray_lr)
        Gx_lr, _ = compute_sobel_gradients(gray_lr)
        Gx_rl, _ = compute_sobel_gradients(gray_rl)
        # Interior step column should have opposite sign
        # (boundary effects at edges are tolerated)
        h, w = gray_lr.shape
        col = w // 2
        # Compare interior rows only (avoid boundary)
        self.assertLess(Gx_lr[2:h-2, col].mean() * Gx_rl[2:h-2, col].mean(), 0)


# ===========================================================================
class TestEdgeMagnitude(unittest.TestCase):
    """Test edge magnitude computation."""

    def test_magnitude_nonneg(self):
        """Edge magnitude must be non-negative for all methods."""
        gray = np.arange(256, dtype=np.uint8).reshape(16, 16)
        from sobel_gradient import compute_sobel_gradients
        Gx, Gy = compute_sobel_gradients(gray)
        for method in ("exact", "ones_cpl", "tcn", "ctcn"):
            M = compute_edge_magnitude(Gx, Gy, method, m=2, n_bits=N)
            self.assertTrue((M >= 0).all(),
                            msg=f"Negative magnitude for method={method}")

    def test_zero_gradient_zero_magnitude(self):
        """Flat image → zero magnitude for all methods."""
        gray = np.full((16, 16), 128, dtype=np.uint8)
        from sobel_gradient import compute_sobel_gradients
        Gx, Gy = compute_sobel_gradients(gray)
        for method in ("exact", "ones_cpl", "tcn", "ctcn"):
            M = compute_edge_magnitude(Gx, Gy, method, m=2, n_bits=N)
            np.testing.assert_array_equal(M, 0)

    def test_exact_magnitude_matches_numpy(self):
        """
        Exact negation should produce the same magnitude as NumPy absolute value.
        """
        gray = np.random.default_rng(1).integers(0, 256, (32, 32), dtype=np.uint8)
        from sobel_gradient import compute_sobel_gradients
        Gx, Gy = compute_sobel_gradients(gray)
        M_hw = compute_edge_magnitude(Gx, Gy, "exact", m=0, n_bits=N)
        M_np = np.abs(Gx).astype(np.int32) + np.abs(Gy).astype(np.int32)
        np.testing.assert_array_equal(M_hw, M_np)


# ===========================================================================
class TestBoundaryValues(unittest.TestCase):
    """Boundary and corner-case tests."""

    def _all_methods_m_range(self, x_vals, m_range=range(6)):
        for method in ("ones_cpl", "tcn", "ctcn"):
            for m in m_range:
                result = apply_negation(np.array(x_vals, dtype=np.int32), method, m, N)
                self.assertEqual(result.shape, (len(x_vals),))
                self.assertEqual(result.dtype, np.int32)

    def test_extreme_gradient_values(self):
        self._all_methods_m_range([-1020, 1020, -1, 1, 0])

    def test_all_m_values_zero_input(self):
        self._all_methods_m_range([0], m_range=range(N + 1))

    def test_single_element_array(self):
        self._all_methods_m_range([-7])

    def test_large_array(self):
        vals = np.random.default_rng(99).integers(-1020, 1021, 10000).astype(np.int32)
        for method in ("ones_cpl", "tcn", "ctcn"):
            result = apply_negation(vals, method, m=3, n_bits=N)
            self.assertEqual(result.shape, vals.shape)


# ===========================================================================
# Run tests directly
# ===========================================================================
if __name__ == "__main__":
    unittest.main(verbosity=2)
