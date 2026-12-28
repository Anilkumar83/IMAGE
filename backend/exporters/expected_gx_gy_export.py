"""Exporter 9: expected_gx_gy.hex (interleaved 11-bit signed two's-complement Gx, Gy).

Record Ordering:
    For each pixel i in row-major order [0 .. H*W - 1]:
        line 2*i     = Gx[i] (3 uppercase hex digits, 11-bit two's complement, mask 0x7FF)
        line 2*i + 1 = Gy[i] (3 uppercase hex digits, 11-bit two's complement, mask 0x7FF)
    Total records = 2 * H * W.
"""

from __future__ import annotations

import numpy as np

from backend.exporters.hex_utils import write_hex_array
from backend.src.golden_reference import FullImageGoldenDataset


def export_expected_gx_gy_hex(output_path: str, full_img: FullImageGoldenDataset) -> int:
    gx_flat = full_img.gx_signed.ravel().astype(np.int64)
    gy_flat = full_img.gy_signed.ravel().astype(np.int64)
    interleaved = np.empty(gx_flat.size * 2, dtype=np.int64)
    interleaved[0::2] = gx_flat
    interleaved[1::2] = gy_flat
    return write_hex_array(output_path, interleaved, full_img.gradient_width)
