"""Full-image golden dataset validator (dimensions, Sobel ranges, magnitude bounds)."""

from __future__ import annotations

from backend.src.edge_magnitude import check_magnitude_range
from backend.src.golden_reference import FullImageGoldenDataset
from backend.src.sobel_gradient import verify_sobel_range


def validate_image_dataset(full_img: FullImageGoldenDataset) -> dict:
    checks = []
    errors = []
    warnings = []

    expected_pixels = full_img.width * full_img.height
    shape_ok = (
        full_img.gray_pixels.shape == (full_img.height, full_img.width)
        and full_img.gx_signed.shape == (full_img.height, full_img.width)
        and full_img.gy_signed.shape == (full_img.height, full_img.width)
        and full_img.raw_magnitude.shape == (full_img.height, full_img.width)
    )
    checks.append({"name": "image_array_dimensions", "status": "PASS" if shape_ok else "FAIL", "detail": f"{full_img.width}x{full_img.height} ({expected_pixels} pixels)"})
    if not shape_ok:
        errors.append("Dimension mismatch across grayscale, Gx, Gy, or magnitude arrays.")

    p_min, p_max = int(full_img.gray_pixels.min()), int(full_img.gray_pixels.max())
    p_ok = 0 <= p_min and p_max <= 255
    checks.append({"name": "grayscale_pixel_range", "status": "PASS" if p_ok else "FAIL", "detail": f"[{p_min}, {p_max}] within [0, 255]"})
    if not p_ok:
        errors.append("Grayscale pixels outside [0, 255].")

    s_chk = verify_sobel_range(full_img.gx_signed, full_img.gy_signed, full_img.gradient_width)
    s_ok = s_chk["within_theoretical_sobel_range"] and s_chk["within_signed_width"]
    checks.append({
        "name": "sobel_gradient_range",
        "status": "PASS" if s_ok else "FAIL",
        "detail": f"Gx=[{s_chk['gx_min']},{s_chk['gx_max']}], Gy=[{s_chk['gy_min']},{s_chk['gy_max']}]",
    })
    if not s_ok:
        errors.append("Sobel gradients exceeded theoretical 11-bit signed range [-1020, +1020].")

    m_chk = check_magnitude_range(full_img.raw_magnitude, full_img.magnitude_width)
    m_ok = m_chk["valid"] and (m_chk["max_value"] <= 2040)
    checks.append({
        "name": "raw_magnitude_range",
        "status": "PASS" if m_ok else "FAIL",
        "detail": f"[{m_chk['min_value']}, {m_chk['max_value']}] within [0, 2040] ({full_img.magnitude_width}-bit unsigned)",
    })
    if not m_ok:
        errors.append("Raw edge magnitude out of unsigned [0, 2040] range.")

    # Verify raw magnitude = abs_gx + abs_gy element-wise
    sum_ok = bool((full_img.raw_magnitude == (full_img.abs_gx + full_img.abs_gy)).all())
    checks.append({"name": "magnitude_equals_l1_sum", "status": "PASS" if sum_ok else "FAIL", "detail": "raw_magnitude == abs_gx + abs_gy"})
    if not sum_ok:
        errors.append("Raw magnitude does not equal abs_gx + abs_gy.")

    status = "FAIL" if errors else ("WARNING" if warnings else "PASS")
    return {"status": status, "checks": checks, "errors": errors, "warnings": warnings}
