"""Generate and verify the reference 10-file VLSI sample package."""

from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from PIL import Image
from backend.services.export_service import generate_vlsi_export


def main() -> None:
    sample_path = os.path.join(REPO_ROOT, "sample_images", "benchmark_house.png")
    out_dir = os.path.join(REPO_ROOT, "examples", "validated_vlsi_package")
    with Image.open(sample_path) as pil:
        rec = generate_vlsi_export(
            export_mode="combined",
            method="ctcn",
            parameter_m=2,
            bit_width=11,
            pil_img=pil.copy(),
            image_id="sample_benchmark_house",
            max_dim=256,
            border_policy="reflect",
            random_count=256,
            random_seed=42,
            output_dir_override=out_dir,
        )
    print(f"Export ID : {rec['export_id']}")
    print(f"Status    : {rec['status']}")
    print(f"ZIP       : {rec['zip_filename']} ({rec['zip_size_bytes']} bytes)")
    print(f"Files     : {len(rec['files_summary'])}")


if __name__ == "__main__":
    main()
