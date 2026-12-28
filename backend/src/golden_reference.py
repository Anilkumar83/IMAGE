"""Authoritative deterministic Golden Reference Generator for both:
  - Dataset A: Standalone arithmetic vectors (negation verification)
  - Dataset B: Full-image Sobel + negation + raw magnitude dataset
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from backend.config import DEFAULT_MAG_WIDTH, DEFAULT_PIXEL_WIDTH, DEFAULT_RANDOM_SEED, DEFAULT_WORD_WIDTH
from backend.src.edge_magnitude import compute_raw_edge_magnitude
from backend.src.grayscale import compute_array_sha256
from backend.src.negation_methods import (
    compute_negation_intermediates,
    to_unsigned_bits,
)
from backend.src.sobel_gradient import compute_sobel_gradients


@dataclass
class ArithmeticGoldenDataset:
    bit_width: int
    method: str
    parameter_m: int
    random_seed: int
    vector_count: int
    input_signed: np.ndarray
    input_unsigned: np.ndarray
    x_low: np.ndarray
    x_high: np.ndarray
    tcn_raw_signed: np.ndarray
    carry_out: np.ndarray
    correction_term: np.ndarray
    exact_signed: np.ndarray
    approx_signed: np.ndarray
    approx_unsigned: np.ndarray
    error_signed: np.ndarray


@dataclass
class FullImageGoldenDataset:
    image_id: str
    width: int
    height: int
    pixel_width: int
    gradient_width: int
    magnitude_width: int
    method: str
    parameter_m: int
    border_policy: str
    gray_pixels: np.ndarray
    gx_signed: np.ndarray
    gy_signed: np.ndarray
    abs_gx: np.ndarray
    abs_gy: np.ndarray
    raw_magnitude: np.ndarray
    gray_sha256: str


def build_arithmetic_golden(
    method: str = "ctcn",
    m: int = 2,
    bit_width: int = DEFAULT_WORD_WIDTH,
    random_count: int = 256,
    seed: int = DEFAULT_RANDOM_SEED,
    include_exhaustive_small: bool = True,
) -> ArithmeticGoldenDataset:
    """Deterministically generate standalone arithmetic verification vectors."""
    half = 1 << (bit_width - 1)
    if include_exhaustive_small and bit_width <= 11:
        # Include key directed boundaries first, then full exhaustive sweep OR directed+random
        directed = [
            0, 1, -1, 2, -2, 3, -3, 4, -4, 7, -7, 8, -8,
            15, -15, 16, -16, 31, -31, 32, -32, 127, -127,
            255, -255, 511, -511, 512, -512,
        ]
        if half >= 1024:
            directed.extend([1020, -1020, 1023, -1023, -1024])
        else:
            directed.extend([half - 1, -half + 1, -half])
        directed = [v for v in directed if -half <= v < half]
        # Deterministic unique ordering + random vectors
        rng = np.random.default_rng(seed)
        rand_vals = rng.integers(-half, half, size=random_count, dtype=np.int32).tolist()
        all_vals = np.array(directed + rand_vals, dtype=np.int32)
    else:
        directed = [0, 1, -1, 2, -2, 4, -4, 8, -8, 16, -16, 127, -127, 255, -255, half - 1, -half + 1, -half]
        rng = np.random.default_rng(seed)
        rand_vals = rng.integers(-half, half, size=random_count, dtype=np.int32).tolist()
        all_vals = np.array(directed + rand_vals, dtype=np.int32)

    inter = compute_negation_intermediates(all_vals, method=method, bit_width=bit_width, m=m)
    eff_m = int(m) if method in ("tcn", "ctcn") else 0

    return ArithmeticGoldenDataset(
        bit_width=int(bit_width),
        method=method.lower(),
        parameter_m=eff_m,
        random_seed=int(seed),
        vector_count=int(len(all_vals)),
        input_signed=inter["input_signed"],
        input_unsigned=inter["input_unsigned"],
        x_low=inter["x_low"],
        x_high=inter["x_high"],
        tcn_raw_signed=inter["tcn_raw_signed"],
        carry_out=inter["carry_out"],
        correction_term=inter["correction_term"],
        exact_signed=inter["exact_signed"],
        approx_signed=inter["approx_signed"],
        approx_unsigned=inter["approx_unsigned"],
        error_signed=inter["error_signed"],
    )


def build_full_image_golden(
    gray: np.ndarray,
    image_id: str,
    method: str = "ctcn",
    m: int = 2,
    border_policy: str = "reflect",
    gradient_width: int = DEFAULT_WORD_WIDTH,
    magnitude_width: int = DEFAULT_MAG_WIDTH,
) -> FullImageGoldenDataset:
    """Deterministically generate full-image Sobel + raw edge magnitude golden dataset."""
    gx, gy = compute_sobel_gradients(gray, border_mode=border_policy, use_correlation=True)
    abs_gx, abs_gy, raw_mag = compute_raw_edge_magnitude(
        gx, gy, method=method, m=m, bit_width=gradient_width
    )
    eff_m = int(m) if method in ("tcn", "ctcn") else 0
    return FullImageGoldenDataset(
        image_id=image_id,
        width=int(gray.shape[1]),
        height=int(gray.shape[0]),
        pixel_width=DEFAULT_PIXEL_WIDTH,
        gradient_width=int(gradient_width),
        magnitude_width=int(magnitude_width),
        method=method.lower(),
        parameter_m=eff_m,
        border_policy=border_policy,
        gray_pixels=gray.copy(),
        gx_signed=gx,
        gy_signed=gy,
        abs_gx=abs_gx,
        abs_gy=abs_gy,
        raw_magnitude=raw_mag,
        gray_sha256=compute_array_sha256(gray),
    )


def compute_image_intermediate_rows(
    full_img: FullImageGoldenDataset,
    max_rows: int | None = None,
) -> dict[str, np.ndarray]:
    """Flatten image-domain golden intermediate arrays matching row-major order."""
    gx_flat = full_img.gx_signed.ravel()
    gy_flat = full_img.gy_signed.ravel()
    abs_gx_flat = full_img.abs_gx.ravel()
    abs_gy_flat = full_img.abs_gy.ravel()
    mag_flat = full_img.raw_magnitude.ravel()
    if max_rows is not None:
        gx_flat = gx_flat[:max_rows]
        gy_flat = gy_flat[:max_rows]
        abs_gx_flat = abs_gx_flat[:max_rows]
        abs_gy_flat = abs_gy_flat[:max_rows]
        mag_flat = mag_flat[:max_rows]

    neg_inter_gx = compute_negation_intermediates(
        gx_flat, method=full_img.method, bit_width=full_img.gradient_width, m=full_img.parameter_m
    )
    return {
        "gx_signed": gx_flat,
        "gy_signed": gy_flat,
        "abs_gx": abs_gx_flat,
        "abs_gy": abs_gy_flat,
        "raw_magnitude": mag_flat,
        "gx_carry_out": neg_inter_gx["carry_out"],
        "gx_neg_approx": neg_inter_gx["approx_signed"],
        "gx_neg_exact": neg_inter_gx["exact_signed"],
        "gx_unsigned": to_unsigned_bits(gx_flat, full_img.gradient_width),
        "gy_unsigned": to_unsigned_bits(gy_flat, full_img.gradient_width),
    }
