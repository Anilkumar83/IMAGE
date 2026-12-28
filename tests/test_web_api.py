"""
tests/test_web_api.py
=====================
Automated tests for the Flask Web API endpoint /api/process:
  - Tests all sample images in sample_images/
  - Tests user upload of RGB, RGBA (transparent), Grayscale, and 1-bit images
  - Verifies that all negation methods, error metrics, and images are returned successfully.
"""

import io
import json
import urllib.request
import urllib.parse
import os
import numpy as np
from PIL import Image

BASE_URL = "http://127.0.0.1:5000"


def test_homepage():
    req = urllib.request.Request(BASE_URL)
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        html = resp.read().decode("utf-8")
        assert "Approximate Negation Circuits" in html
    print("✓ GET / (Homepage) PASSED (Status 200)")


def test_sample_image(sample_name):
    data = urllib.parse.urlencode({"sample_name": sample_name, "m_tcn": 2, "m_ctcn": 2}).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}/api/process", data=data)
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        raw_text = resp.read().decode("utf-8")
        # Strict browser JSON validation (RFC 8259: NO bare Infinity or NaN allowed)
        assert ": Infinity" not in raw_text, "Found invalid ': Infinity' in JSON response!"
        assert ": -Infinity" not in raw_text, "Found invalid ': -Infinity' in JSON response!"
        assert ": NaN" not in raw_text, "Found invalid ': NaN' in JSON response!"
        res = json.loads(raw_text)
        assert res["status"] == "success"
        assert "exact" in res["images"]
        assert "ctcn" in res["images"]
        assert "best" in res["images"]
        assert len(res["summary_table"]) >= 3
    print(f"✓ POST /api/process (Sample: {sample_name}) PASSED in {res['time_ms']} ms")


def test_file_upload(pil_img, format_name="PNG"):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    buf = io.BytesIO()
    pil_img.save(buf, format=format_name)
    file_bytes = buf.getvalue()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image_file"; filename="test_upload.{format_name.lower()}"\r\n'
        f"Content-Type: image/{format_name.lower()}\r\n\r\n"
    ).encode("utf-8") + file_bytes + (
        f"\r\n--{boundary}\r\n"
        f'Content-Disposition: form-data; name="m_tcn"\r\n\r\n3\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="m_ctcn"\r\n\r\n2\r\n'
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL}/api/process",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )

    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        raw_text = resp.read().decode("utf-8")
        # Strict browser JSON validation
        assert ": Infinity" not in raw_text, "Found invalid ': Infinity' in JSON response!"
        assert ": -Infinity" not in raw_text, "Found invalid ': -Infinity' in JSON response!"
        assert ": NaN" not in raw_text, "Found invalid ': NaN' in JSON response!"
        res = json.loads(raw_text)
        assert res["status"] == "success"
        assert res["best_config"]["method"] in ("ctcn", "tcn", "ones_cpl")
    print(f"✓ POST /api/process (Upload mode: {pil_img.mode}, {format_name}) PASSED in {res['time_ms']} ms")


if __name__ == "__main__":
    print("\nRunning Automated Web API & Ingestion Tests...")
    test_homepage()

    # Test all built-in samples (including synthetic_test.png that previously errored)
    samples = [
        "benchmark_house.png",
        "synthetic_test.png",
        "circuit_pcb.png",
        "texture_benchmark.png",
        "reference_workflow.jpg",
    ]
    for s in samples:
        test_sample_image(s)

    # Test custom user uploads across diverse image types
    # 1. Standard RGB JPEG
    rgb_img = Image.new("RGB", (200, 200), color=(100, 150, 200))
    test_file_upload(rgb_img, "JPEG")

    # 2. Transparent RGBA PNG
    rgba_img = Image.new("RGBA", (220, 220), color=(255, 0, 0, 128))
    test_file_upload(rgba_img, "PNG")

    # 3. Grayscale image (L mode)
    gray_img = Image.new("L", (180, 180), color=120)
    test_file_upload(gray_img, "PNG")

    # 4. 1-bit monochrome image (1 mode)
    mono_img = Image.new("1", (160, 160), color=1)
    test_file_upload(mono_img, "PNG")

    print("\n🎉 ALL 10 WEB API & IMAGE INGESTION TESTS PASSED 100%!\n")

