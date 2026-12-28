"""Format validators for JSON, CSV, and fixed-width uppercase HEX files."""

from __future__ import annotations

import csv
import json
import os
import re

from backend.exporters.hex_utils import hex_digit_count


_HEX_RE = re.compile(r"^[0-9A-F]+$")


def validate_json_file(path: str, required_keys: list[str] | None = None) -> dict:
    if not os.path.isfile(path):
        return {"ok": False, "error": "File missing."}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return {"ok": False, "error": f"Invalid JSON: {exc}"}
    if required_keys:
        missing = [k for k in required_keys if k not in data]
        if missing:
            return {"ok": False, "error": f"Missing required keys: {missing}"}
    return {"ok": True, "data": data}


def validate_csv_file(path: str, expected_headers: list[str]) -> dict:
    if not os.path.isfile(path):
        return {"ok": False, "error": "File missing.", "row_count": 0}
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            headers = next(reader, None)
            if headers != expected_headers:
                return {"ok": False, "error": f"Header mismatch: got {headers}, expected {expected_headers}", "row_count": 0}
            rows = list(reader)
            for idx, r in enumerate(rows):
                if len(r) != len(expected_headers):
                    return {"ok": False, "error": f"Row {idx} column count {len(r)} != {len(expected_headers)}", "row_count": len(rows)}
            return {"ok": True, "row_count": len(rows), "rows": rows}
    except Exception as exc:
        return {"ok": False, "error": f"Invalid CSV: {exc}", "row_count": 0}


def validate_hex_file(path: str, bit_width: int, expected_count: int | None = None) -> dict:
    if not os.path.isfile(path):
        return {"ok": False, "error": "File missing.", "line_count": 0}
    digits = hex_digit_count(bit_width)
    max_val = (1 << bit_width) - 1
    values = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        for idx, line in enumerate(lines):
            if not line or not _HEX_RE.match(line):
                return {"ok": False, "error": f"Invalid hex token at line {idx + 1}: {line!r}", "line_count": len(lines)}
            if len(line) != digits:
                return {"ok": False, "error": f"Line {idx + 1} width {len(line)} != expected {digits} hex digits", "line_count": len(lines)}
            v = int(line, 16)
            if v > max_val:
                return {"ok": False, "error": f"Line {idx + 1} value 0x{line} exceeds {bit_width}-bit max", "line_count": len(lines)}
            values.append(v)
        if expected_count is not None and len(values) != expected_count:
            return {"ok": False, "error": f"Line count {len(values)} != expected {expected_count}", "line_count": len(values)}
        return {"ok": True, "line_count": len(values), "values": values}
    except Exception as exc:
        return {"ok": False, "error": f"HEX read failed: {exc}", "line_count": 0}
