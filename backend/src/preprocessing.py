"""Image preprocessing: RGB normalization, deterministic resizing, and metadata."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import numpy as np
from PIL import Image

from backend.config import DEFAULT_MAX_DIM, MIN_IMAGE_DIMENSION


SUPPORTED_MODES = {"1", "L", "LA", "P", "RGB", "RGBA", "CMYK", "I", "F", "I;16"}


@dataclass(frozen=True)
class PreprocessResult:
    rgb: np.ndarray
    original_width: int
    original_height: int
    processed_width: int
    processed_height: int
    was_resized: bool
    resample_method: str
    max_dim_applied: int | None

    def metadata_dict(self) -> dict:
        return {
            "original_width": self.original_width,
            "original_height": self.original_height,
            "processed_width": self.processed_width,
            "processed_height": self.processed_height,
            "was_resized": self.was_resized,
            "resample_method": self.resample_method,
            "max_dim_applied": self.max_dim_applied,
        }


def convert_to_rgb(pil_img: Image.Image) -> np.ndarray:
    """Convert any supported PIL Image mode to deterministic 8-bit RGB array."""
    mode = pil_img.mode
    if mode not in SUPPORTED_MODES:
        raise ValueError(f"Unsupported image color mode '{mode}'.")

    if mode in ("RGBA", "LA") or (mode == "P" and "transparency" in pil_img.info):
        rgba = pil_img.convert("RGBA")
        white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        rgb_img = Image.alpha_composite(white_bg, rgba).convert("RGB")
    elif mode in ("I", "F", "I;16"):
        arr = np.asarray(pil_img, dtype=np.float64)
        vmin, vmax = float(arr.min()), float(arr.max())
        if vmax > vmin:
            scaled = np.round((arr - vmin) / (vmax - vmin) * 255.0).astype(np.uint8)
        else:
            scaled = np.zeros_like(arr, dtype=np.uint8)
        rgb_img = Image.fromarray(scaled, mode="L").convert("RGB")
    elif mode != "RGB":
        rgb_img = pil_img.convert("RGB")
    else:
        rgb_img = pil_img

    return np.array(rgb_img, dtype=np.uint8)


def preprocess_image(
    pil_img: Image.Image,
    max_dim: int | None = DEFAULT_MAX_DIM,
) -> PreprocessResult:
    """Normalize color mode to RGB and optionally resize preserving aspect ratio."""
    orig_w, orig_h = pil_img.size
    rgb = convert_to_rgb(pil_img)

    if max_dim is None or max_dim <= 0 or max(orig_w, orig_h) <= max_dim:
        return PreprocessResult(
            rgb=rgb,
            original_width=int(orig_w),
            original_height=int(orig_h),
            processed_width=int(rgb.shape[1]),
            processed_height=int(rgb.shape[0]),
            was_resized=False,
            resample_method="none",
            max_dim_applied=max_dim,
        )

    if max_dim < MIN_IMAGE_DIMENSION:
        raise ValueError(f"max_dim must be >= {MIN_IMAGE_DIMENSION}, got {max_dim}.")

    scale = float(max_dim) / float(max(orig_w, orig_h))
    new_w = max(MIN_IMAGE_DIMENSION, int(round(orig_w * scale)))
    new_h = max(MIN_IMAGE_DIMENSION, int(round(orig_h * scale)))

    resized_img = Image.fromarray(rgb, mode="RGB").resize((new_w, new_h), Image.Resampling.LANCZOS)
    resized_rgb = np.array(resized_img, dtype=np.uint8)

    return PreprocessResult(
        rgb=resized_rgb,
        original_width=int(orig_w),
        original_height=int(orig_h),
        processed_width=int(resized_rgb.shape[1]),
        processed_height=int(resized_rgb.shape[0]),
        was_resized=True,
        resample_method="LANCZOS",
        max_dim_applied=int(max_dim),
    )
