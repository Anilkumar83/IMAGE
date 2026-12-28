# Export and Validation Guide

## Generating a Package via Website
Open **VLSI Export** → choose Mode A (`arithmetic`), Mode B (`full_image`), or Combined (all 10 files) → select architecture & parameters → click **Generate & Validate Package** → inspect individual `PASS`/`WARNING`/`FAIL` badges and JSON inspectors → download individual files or the combined ZIP.

## Generating via Python CLI
```python
from PIL import Image
from backend.services.export_service import generate_vlsi_export

pil = Image.open("sample_images/benchmark_house.png")
rec = generate_vlsi_export(
    export_mode="combined",
    method="ctcn",
    parameter_m=2,
    bit_width=11,
    pil_img=pil,
    image_id="sample_benchmark_house",
    max_dim=256,
    random_count=256,
    random_seed=42,
)
print(rec["status"], rec["zip_filename"])
```

## Automated Validation Gate
Every export runs arithmetic range/boundary/scalar-reference checks, image dimension/Sobel/magnitude checks, JSON/CSV/HEX format checks, manifest SHA-256 checks, and cross-file consistency checks. If any mandatory check fails, `can_download` is `false`, no ZIP is served, and `/download` returns HTTP `409 Conflict`.
