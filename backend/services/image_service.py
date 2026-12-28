"""Image upload, storage, and sample library service (no raw filesystem paths exposed)."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

from PIL import Image

from backend.config import SAMPLE_DATA_DIR, UPLOADS_DIR, ensure_runtime_dirs
from backend.src.image_input import ImageValidationError, load_image_from_bytes, load_image_from_path


def list_sample_images() -> list[dict]:
    """Return safe metadata for available built-in sample images."""
    if not os.path.isdir(SAMPLE_DATA_DIR):
        return []
    samples = []
    for fname in sorted(os.listdir(SAMPLE_DATA_DIR)):
        if fname.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")):
            fpath = os.path.join(SAMPLE_DATA_DIR, fname)
            try:
                with Image.open(fpath) as im:
                    w, h = im.size
                samples.append({
                    "sample_name": fname,
                    "width": int(w),
                    "height": int(h),
                    "size_bytes": int(os.path.getsize(fpath)),
                })
            except Exception:
                continue
    return samples


def save_uploaded_image(raw_bytes: bytes, filename: str) -> dict:
    """Validate and persist an uploaded image under a generated safe image_id."""
    ensure_runtime_dirs()
    pil_img, info = load_image_from_bytes(raw_bytes, filename=filename)
    image_id = f"img_{uuid.uuid4().hex[:12]}"
    save_path = os.path.join(UPLOADS_DIR, f"{image_id}.png")
    pil_img.save(save_path, format="PNG")

    meta = {
        "image_id": image_id,
        "safe_name": info.safe_name,
        "original_format": info.original_format,
        "original_mode": info.original_mode,
        "original_width": info.original_width,
        "original_height": info.original_height,
        "file_size_bytes": info.file_size_bytes,
        "sha256": info.sha256,
        "uploaded_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    meta_path = os.path.join(UPLOADS_DIR, f"{image_id}.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return meta


def resolve_image_source(
    image_id: str | None = None,
    sample_name: str | None = None,
) -> tuple[Image.Image, dict]:
    """Safely resolve either a previously uploaded image_id or a sample image name."""
    ensure_runtime_dirs()
    if image_id:
        clean_id = os.path.basename(image_id).strip()
        if not clean_id.startswith("img_") or not clean_id.replace("_", "").isalnum():
            raise ImageValidationError("Invalid image_id format.")
        img_path = os.path.join(UPLOADS_DIR, f"{clean_id}.png")
        meta_path = os.path.join(UPLOADS_DIR, f"{clean_id}.json")
        if not os.path.isfile(img_path):
            raise ImageValidationError(f"Uploaded image '{clean_id}' not found.")
        pil_img, info = load_image_from_path(img_path)
        if os.path.isfile(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
        else:
            meta = {"image_id": clean_id, **info.to_dict()}
        return pil_img, meta

    target = os.path.basename(sample_name or "benchmark_house.png")
    sample_path = os.path.join(SAMPLE_DATA_DIR, target)
    if not os.path.isfile(sample_path):
        raise ImageValidationError(f"Sample image '{target}' not found.")
    pil_img, info = load_image_from_path(sample_path)
    return pil_img, {"image_id": f"sample_{os.path.splitext(target)[0]}", **info.to_dict()}
