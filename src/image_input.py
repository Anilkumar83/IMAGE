"""
Module: image_input.py
======================
Handles image loading, validation, EXIF orientation correction, transparency
compositing, grayscale conversion, resizing, metadata extraction, and display.

Supported formats : PNG, JPG/JPEG, BMP, TIFF, WEBP, GIF
Output            : 8-bit grayscale NumPy array (dtype=uint8)
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import asdict, dataclass
import numpy as np
from PIL import Image, ImageOps
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec


SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp", ".gif")
DEFAULT_MAX_DIM = 512
DISPLAY_CMAP = "gray"


@dataclass(frozen=True)
class ImageMetadata:
    """Structured metadata recorded for every preprocessed input image."""
    filename: str
    file_path: str
    original_format: str
    original_mode: str
    original_height: int
    original_width: int
    processed_height: int
    processed_width: int
    pixel_min: int
    pixel_max: int
    dtype: str
    sha256: str
    was_resized: bool

    def to_dict(self) -> dict:
        return asdict(self)


def compute_array_sha256(arr: np.ndarray) -> str:
    """Return SHA-256 hex digest of a contiguous array's raw bytes and shape."""
    h = hashlib.sha256()
    h.update(str(arr.shape).encode("utf-8"))
    h.update(str(arr.dtype).encode("utf-8"))
    h.update(np.ascontiguousarray(arr).tobytes())
    return h.hexdigest()


def compute_file_sha256(file_path: str) -> str:
    """Return SHA-256 hex digest of a file on disk."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_image(image_path: str) -> Image.Image:
    """Load and validate an image from *image_path* as a PIL Image."""
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image not found: '{image_path}'")

    ext = os.path.splitext(image_path)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported image format '{ext}'. Supported: {SUPPORTED_EXTENSIONS}"
        )

    try:
        img = Image.open(image_path)
        img.load()
        if img.size[0] <= 0 or img.size[1] <= 0:
            raise ValueError(f"Invalid image dimensions: {img.size}")
        return img
    except ValueError:
        raise
    except Exception as exc:
        raise IOError(f"Could not open image '{image_path}': {exc}") from exc


def sanitize_input_image(pil_img: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """
    Normalize any PIL Image (RGBA, LA, P with transparency, CMYK, 1-bit, EXIF)
    into deterministic 8-bit RGB and 8-bit grayscale NumPy arrays.
    """
    try:
        pil_img = ImageOps.exif_transpose(pil_img)
    except Exception:
        pass

    if pil_img.mode in ("RGBA", "LA") or (
        pil_img.mode == "P" and "transparency" in pil_img.info
    ):
        pil_rgba = pil_img.convert("RGBA")
        bg = Image.new("RGBA", pil_rgba.size, (255, 255, 255, 255))
        rgb_img = Image.alpha_composite(bg, pil_rgba).convert("RGB")
    elif pil_img.mode != "RGB":
        rgb_img = pil_img.convert("RGB")
    else:
        rgb_img = pil_img

    gray_img = rgb_img.convert("L")
    return np.array(rgb_img, dtype=np.uint8), np.array(gray_img, dtype=np.uint8)


def to_grayscale(pil_image: Image.Image) -> np.ndarray:
    """Convert a PIL Image to an 8-bit grayscale NumPy array (uint8)."""
    _, gray = sanitize_input_image(pil_image)
    return gray


def resize_image(gray_array: np.ndarray, max_dim: int = DEFAULT_MAX_DIM) -> np.ndarray:
    """
    Resize *gray_array* so max(H, W) <= max_dim while preserving aspect ratio.
    Uses Lanczos resampling.
    """
    if gray_array.ndim != 2:
        raise ValueError(f"Expected 2-D grayscale array, got shape {gray_array.shape}")
    if max_dim <= 0:
        raise ValueError(f"max_dim must be positive, got {max_dim}")

    h, w = gray_array.shape
    if max(h, w) <= max_dim:
        return gray_array

    scale = max_dim / max(h, w)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))

    pil_img = Image.fromarray(gray_array, mode="L")
    resized = np.array(pil_img.resize((new_w, new_h), Image.LANCZOS), dtype=np.uint8)
    print(f"[image_input] Resized: ({h}×{w}) → ({new_h}×{new_w})")
    return resized


def process_input_image_with_metadata(
    image_path: str,
    max_dim: int = DEFAULT_MAX_DIM,
    display: bool = False,
    save_path: str | None = None,
) -> tuple[np.ndarray, np.ndarray, ImageMetadata]:
    """Load, sanitize, resize, and return (original_rgb, gray, ImageMetadata)."""
    pil_img = load_image(image_path)
    orig_format = str(pil_img.format or os.path.splitext(image_path)[1].lstrip(".").upper())
    orig_mode = str(pil_img.mode)
    orig_w, orig_h = pil_img.size

    orig_rgb_full, gray_full = sanitize_input_image(pil_img)
    gray = resize_image(gray_full, max_dim=max_dim)
    was_resized = gray.shape != gray_full.shape

    if was_resized:
        orig_rgb = np.array(
            Image.fromarray(orig_rgb_full).resize((gray.shape[1], gray.shape[0]), Image.LANCZOS),
            dtype=np.uint8,
        )
    else:
        orig_rgb = orig_rgb_full

    meta = ImageMetadata(
        filename=os.path.basename(image_path),
        file_path=os.path.abspath(image_path),
        original_format=orig_format,
        original_mode=orig_mode,
        original_height=int(orig_h),
        original_width=int(orig_w),
        processed_height=int(gray.shape[0]),
        processed_width=int(gray.shape[1]),
        pixel_min=int(gray.min()),
        pixel_max=int(gray.max()),
        dtype=str(gray.dtype),
        sha256=compute_file_sha256(image_path),
        was_resized=was_resized,
    )

    print(
        f"[image_input] Loaded  : '{meta.filename}'"
        f"  original={meta.original_height}×{meta.original_width} ({meta.original_format}/{meta.original_mode})"
        f"  processed={meta.processed_height}×{meta.processed_width}"
        f"  range=[{meta.pixel_min}, {meta.pixel_max}]"
    )

    if display or save_path:
        _display_input_images(orig_rgb, gray, save_path=save_path)

    return orig_rgb, gray, meta


def process_input_image(
    image_path: str,
    max_dim: int = DEFAULT_MAX_DIM,
    display: bool = True,
    save_path: str | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Backward-compatible wrapper returning (original_rgb, gray)."""
    orig_rgb, gray, _ = process_input_image_with_metadata(
        image_path=image_path,
        max_dim=max_dim,
        display=display,
        save_path=save_path,
    )
    return orig_rgb, gray


def _display_input_images(
    original_rgb: np.ndarray,
    gray: np.ndarray,
    save_path: str | None = None,
) -> None:
    """Display original (colour) and processed grayscale images side-by-side."""
    fig = plt.figure(figsize=(10, 4))
    gs = gridspec.GridSpec(1, 2, figure=fig)

    ax0 = fig.add_subplot(gs[0])
    ax0.imshow(original_rgb)
    ax0.set_title("Original Image", fontsize=13, fontweight="bold")
    ax0.axis("off")

    ax1 = fig.add_subplot(gs[1])
    ax1.imshow(gray, cmap=DISPLAY_CMAP, vmin=0, vmax=255)
    ax1.set_title(
        f"Grayscale (8-bit)\n{gray.shape[0]}×{gray.shape[1]} px",
        fontsize=13,
        fontweight="bold",
    )
    ax1.axis("off")

    fig.suptitle("Step 1 – Input Image Processing", fontsize=14, y=1.01)
    plt.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[image_input] Saved display figure → '{save_path}'")

    if matplotlib.get_backend().lower() != "agg":
        plt.show()
    plt.close(fig)


def get_image_stats(gray: np.ndarray) -> dict:
    """Return basic statistics about the grayscale image."""
    return {
        "height": int(gray.shape[0]),
        "width": int(gray.shape[1]),
        "min_pixel": int(gray.min()),
        "max_pixel": int(gray.max()),
        "mean_pixel": float(gray.mean()),
        "std_pixel": float(gray.std()),
        "dtype": str(gray.dtype),
        "sha256": compute_array_sha256(gray),
    }
