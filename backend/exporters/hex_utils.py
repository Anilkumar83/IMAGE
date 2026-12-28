"""Shared fixed-width hexadecimal formatting helpers (two's-complement & unsigned)."""

from __future__ import annotations

import hashlib
import numpy as np


def hex_digit_count(bit_width: int) -> int:
    return (int(bit_width) + 3) // 4


def format_hex_line(value: int, bit_width: int) -> str:
    mask = (1 << int(bit_width)) - 1
    digits = hex_digit_count(bit_width)
    return format(int(value) & mask, f"0{digits}X")


def write_hex_array(path: str, values: np.ndarray, bit_width: int) -> int:
    flat = np.asarray(values, dtype=np.int64).ravel()
    mask = (1 << int(bit_width)) - 1
    digits = hex_digit_count(bit_width)
    fmt = f"0{digits}X"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for v in flat:
            f.write(format(int(v) & mask, fmt) + "\n")
    return int(flat.size)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
