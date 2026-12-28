"""Central configuration for the scientific software platform and VLSI exporter."""

from __future__ import annotations

import os
from dataclasses import dataclass

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
GENERATED_DIR = os.path.join(BACKEND_DIR, "generated")
EXPERIMENTS_DIR = os.path.join(GENERATED_DIR, "experiments")
EXPORTS_DIR = os.path.join(GENERATED_DIR, "exports")
UPLOADS_DIR = os.path.join(GENERATED_DIR, "uploads")
SAMPLE_DATA_DIR = os.path.join(REPO_ROOT, "sample_images")
FRONTEND_DIST_DIR = os.path.join(REPO_ROOT, "frontend", "dist")

PROJECT_NAME = "Approximate Negation Based Image Edge Detection Using Multiple Arithmetic Architectures"
SOFTWARE_VERSION = "2.0.0"
EXPORT_SCHEMA_VERSION = "2.0.0"

SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
SUPPORTED_PIL_FORMATS = {"PNG", "JPEG", "BMP", "TIFF"}

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_IMAGE_DIMENSION = 2048           # hard decode limit
DEFAULT_MAX_DIM = 400                # default processing max side (reproducible)
MIN_IMAGE_DIMENSION = 3              # minimum 3x3 Sobel window

DEFAULT_WORD_WIDTH = 11
DEFAULT_PIXEL_WIDTH = 8
DEFAULT_MAG_WIDTH = 12
DEFAULT_M_TCN = 2
DEFAULT_M_CTCN = 2
DEFAULT_BORDER_POLICY = "reflect"
DEFAULT_NORM_MODE = "normalize"
DEFAULT_RANDOM_SEED = 42

ARCHITECTURE_NAMES = {
    "exact": "Exact Two's-Complement Negation",
    "ones_cpl": "One's Complement Negation",
    "tcn": "Truncated Carry Negation (TCN)",
    "ctcn": "Corrected Truncated Carry Negation (CTCN)",
}

REQUIRED_TEN_FILES = [
    "hardware_config.json",
    "test_vectors.csv",
    "input_vectors.hex",
    "intermediate_golden.csv",
    "expected_outputs.hex",
    "manifest.json",
    "grayscale_pixels.hex",
    "image_config.json",
    "expected_gx_gy.hex",
    "expected_edge_magnitude.hex",
]

ARITHMETIC_MODE_FILES = [
    "hardware_config.json",
    "test_vectors.csv",
    "input_vectors.hex",
    "intermediate_golden.csv",
    "expected_outputs.hex",
    "manifest.json",
]

FULL_IMAGE_MODE_FILES = [
    "hardware_config.json",
    "manifest.json",
    "grayscale_pixels.hex",
    "image_config.json",
    "expected_gx_gy.hex",
    "expected_edge_magnitude.hex",
]


@dataclass(frozen=True)
class PlatformConfig:
    max_upload_bytes: int = MAX_UPLOAD_BYTES
    max_image_dimension: int = MAX_IMAGE_DIMENSION
    default_max_dim: int = DEFAULT_MAX_DIM
    default_word_width: int = DEFAULT_WORD_WIDTH
    default_pixel_width: int = DEFAULT_PIXEL_WIDTH
    default_mag_width: int = DEFAULT_MAG_WIDTH


def ensure_runtime_dirs() -> None:
    """Create runtime storage directories if missing."""
    for directory in (GENERATED_DIR, EXPERIMENTS_DIR, EXPORTS_DIR, UPLOADS_DIR):
        os.makedirs(directory, exist_ok=True)
