"""Validated image loading module (content, format, size, and dimension checks)."""

from __future__ import annotations

import hashlib
import io
import os
from dataclasses import asdict, dataclass
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.config import (
    MAX_IMAGE_DIMENSION,
    MAX_UPLOAD_BYTES,
    MIN_IMAGE_DIMENSION,
    SUPPORTED_EXTENSIONS,
    SUPPORTED_PIL_FORMATS,
)


class ImageValidationError(ValueError):
    """Raised when an uploaded or supplied image fails validation."""


@dataclass(frozen=True)
class LoadedImageInfo:
    safe_name: str
    original_format: str
    original_mode: str
    original_width: int
    original_height: int
    file_size_bytes: int
    sha256: str

    def to_dict(self) -> dict:
        return asdict(self)


def compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "uploaded_image.png")
    cleaned = "".join(ch if (ch.isalnum() or ch in "._-") else "_" for ch in base).strip("._")
    return cleaned[:120] or "uploaded_image.png"


def load_image_from_bytes(
    raw_bytes: bytes,
    filename: str = "upload.png",
    max_bytes: int = MAX_UPLOAD_BYTES,
    max_dim_limit: int = MAX_IMAGE_DIMENSION,
) -> tuple[Image.Image, LoadedImageInfo]:
    """Validate raw image bytes strictly (content, format, size, dimensions) and decode."""
    if not raw_bytes:
        raise ImageValidationError("Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise ImageValidationError(
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB."
        )

    safe_name = _sanitize_filename(filename)
    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ImageValidationError(
            f"Unsupported file extension '{ext or '(none)'}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    # First pass: inspect header without trusting extension
    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            fmt = (probe.format or "").upper()
            if fmt not in SUPPORTED_PIL_FORMATS:
                raise ImageValidationError(
                    f"File content format '{fmt or 'UNKNOWN'}' is not supported. "
                    f"Expected one of: {', '.join(sorted(SUPPORTED_PIL_FORMATS))}."
                )
            probe.verify()
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ImageValidationError(f"Corrupted or invalid image content: {exc}") from exc

    # Second pass: decode full pixel buffer and validate dimensions
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.load()
        img = ImageOps.exif_transpose(img)
    except Exception as exc:
        raise ImageValidationError(f"Failed to decode image pixels: {exc}") from exc

    width, height = img.size
    if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
        raise ImageValidationError(
            f"Image dimensions ({width}x{height}) are too small; minimum is {MIN_IMAGE_DIMENSION}x{MIN_IMAGE_DIMENSION} for 3x3 Sobel."
        )
    if width > max_dim_limit or height > max_dim_limit:
        raise ImageValidationError(
            f"Image dimensions ({width}x{height}) exceed safety limit of {max_dim_limit}px per side."
        )

    info = LoadedImageInfo(
        safe_name=safe_name,
        original_format=str(fmt),
        original_mode=str(img.mode),
        original_width=int(width),
        original_height=int(height),
        file_size_bytes=len(raw_bytes),
        sha256=compute_bytes_sha256(raw_bytes),
    )
    return img, info


def load_image_from_path(
    file_path: str,
    max_bytes: int = MAX_UPLOAD_BYTES,
    max_dim_limit: int = MAX_IMAGE_DIMENSION,
) -> tuple[Image.Image, LoadedImageInfo]:
    """Load and validate an image from disk."""
    if not os.path.isfile(file_path):
        raise ImageValidationError(f"Image file not found: '{os.path.basename(file_path)}'.")
    with open(file_path, "rb") as f:
        data = f.read()
    return load_image_from_bytes(
        raw_bytes=data,
        filename=os.path.basename(file_path),
        max_bytes=max_bytes,
        max_dim_limit=max_dim_limit,
    )
