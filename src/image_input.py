"""
Module: image_input.py
======================
Handles image loading, grayscale conversion, resizing and display.

Supported formats : PNG, JPG/JPEG
Output            : 8-bit grayscale NumPy array (dtype=uint8)
"""

import os
import numpy as np
from PIL import Image
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif")
DEFAULT_MAX_DIM = 512          # pixels – resize if larger dimension exceeds this
DISPLAY_CMAP = "gray"


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def load_image(image_path: str) -> np.ndarray:
    """
    Load an image from *image_path* and return it as a **colour** PIL Image.

    Parameters
    ----------
    image_path : str
        Absolute or relative path to a PNG or JPG file.

    Returns
    -------
    PIL.Image.Image
        The loaded colour image.

    Raises
    ------
    FileNotFoundError
        If *image_path* does not exist.
    ValueError
        If the file extension is not supported.
    """
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image not found: '{image_path}'")

    ext = os.path.splitext(image_path)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported image format '{ext}'. "
            f"Supported: {SUPPORTED_EXTENSIONS}"
        )

    try:
        img = Image.open(image_path)
        img.load()          # force decode so errors surface here
        return img
    except Exception as exc:
        raise IOError(f"Could not open image '{image_path}': {exc}") from exc


def to_grayscale(pil_image: Image.Image) -> np.ndarray:
    """
    Convert a PIL Image to an 8-bit grayscale NumPy array using
    the ITU-R 601 luma formula applied internally by Pillow ('L' mode).

    Parameters
    ----------
    pil_image : PIL.Image.Image
        Input colour or grayscale image.

    Returns
    -------
    np.ndarray, shape (H, W), dtype=uint8
        8-bit grayscale pixel array.
    """
    gray_pil = pil_image.convert("L")       # Pillow uses 0.299R+0.587G+0.114B
    return np.array(gray_pil, dtype=np.uint8)


def resize_image(gray_array: np.ndarray, max_dim: int = DEFAULT_MAX_DIM) -> np.ndarray:
    """
    Resize *gray_array* so that its largest dimension does not exceed *max_dim*
    while preserving the aspect ratio.  Uses high-quality Lanczos resampling.

    If the image is already within *max_dim*, it is returned unchanged.

    Parameters
    ----------
    gray_array : np.ndarray, dtype=uint8
        Input 8-bit grayscale array of shape (H, W).
    max_dim : int
        Maximum allowed dimension (height or width) in pixels.

    Returns
    -------
    np.ndarray, dtype=uint8
        Possibly resized grayscale array.
    """
    h, w = gray_array.shape
    if max(h, w) <= max_dim:
        return gray_array

    scale = max_dim / max(h, w)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))

    pil_img = Image.fromarray(gray_array, mode="L")
    pil_resized = pil_img.resize((new_w, new_h), Image.LANCZOS)
    resized = np.array(pil_resized, dtype=np.uint8)

    print(f"[image_input] Resized: ({h}×{w}) → ({new_h}×{new_w})")
    return resized


def process_input_image(
    image_path: str,
    max_dim: int = DEFAULT_MAX_DIM,
    display: bool = True,
    save_path: str | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Full input pipeline: load → convert to grayscale → resize if needed.

    Parameters
    ----------
    image_path : str
        Path to the source image.
    max_dim : int
        Maximum dimension for resizing (default 512).
    display : bool
        Whether to show original + grayscale side-by-side with Matplotlib.
    save_path : str or None
        If given, save the display figure to this path.

    Returns
    -------
    original_rgb : np.ndarray, shape (H, W, 3), dtype=uint8
        Original RGB image array (for display only).
    gray : np.ndarray, shape (H', W'), dtype=uint8
        Processed 8-bit grayscale array ready for edge detection.
    """
    pil_color = load_image(image_path)

    # Keep an RGB copy for display
    original_rgb = np.array(pil_color.convert("RGB"), dtype=np.uint8)

    gray_full = to_grayscale(pil_color)
    gray = resize_image(gray_full, max_dim=max_dim)

    print(
        f"[image_input] Loaded  : '{os.path.basename(image_path)}'"
        f"  original size = {pil_color.size[1]}×{pil_color.size[0]}"
        f"  processed grayscale = {gray.shape[0]}×{gray.shape[1]}"
        f"  pixel range = [{gray.min()}, {gray.max()}]"
    )

    if display or save_path:
        _display_input_images(original_rgb, gray, save_path=save_path)

    return original_rgb, gray


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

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
    """
    Return basic statistics about the grayscale image.

    Parameters
    ----------
    gray : np.ndarray, dtype=uint8

    Returns
    -------
    dict with keys: height, width, min, max, mean, std
    """
    return {
        "height": gray.shape[0],
        "width": gray.shape[1],
        "min_pixel": int(gray.min()),
        "max_pixel": int(gray.max()),
        "mean_pixel": float(gray.mean()),
        "std_pixel": float(gray.std()),
    }

