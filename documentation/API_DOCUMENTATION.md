# API Documentation (`backend/app.py`)

Base URL (local dev): `http://127.0.0.1:5000` (proxied automatically by Vite on `:5173`).

All JSON responses follow strict **RFC 8259** (never emitting bare `Infinity` or `NaN`; lossless PSNR uses `"psnr_db": null, "is_lossless": true, "psnr_display": "∞ (Lossless)"`).

| Method | Endpoint | Body / Params | Response |
|---|---|---|---|
| `GET` | `/api/health` | — | Health, version, supported methods |
| `GET` | `/api/samples` | — | Built-in sample image metadata |
| `GET` | `/api/samples/<name>/preview` | — | Raw sample image file |
| `POST` | `/api/image/upload` | `multipart/form-data` `image_file` | `201` with `image_id`, dimensions, format, SHA-256 |
| `POST` | `/api/experiment/run` | JSON/form (`image_id` or `sample_name`, `method`, `m_tcn`, `m_ctcn`, `bit_width`, `max_dim`, `border_policy`, `norm_mode`) | Full 4-architecture results, base64 images, Sobel stats, metrics |
| `POST` | `/api/experiment/compare` | Same as `/run` | Same structured comparison payload |
| `GET` | `/api/experiment/results/<experiment_id>` | — | Stored experiment JSON (without image blobs) |
| `POST` | `/api/optimization/run` | JSON/form (`image_id`/`sample_name`, `methods`, `m_min`, `m_max`, `bit_width`, `psnr_threshold`, `ssim_threshold`) | Full sweep matrix, Pareto flags, deterministic `best_configuration` |
| `POST` | `/api/export/arithmetic` | JSON/form (`method`, `parameter_m`, `bit_width`, `random_count`, `random_seed`) | `201` Mode A package + validation report |
| `POST` | `/api/export/full-image` | JSON/form (+ `image_id`/`sample_name`, `max_dim`, `border_policy`) | `201` Mode B package + validation report |
| `POST` | `/api/export/combined` | JSON/form (all Mode A + B fields) | `201` all 10 files + validation report + ZIP |
| `GET` | `/api/export/<export_id>/status` | — | Complete export record & file summaries |
| `GET` | `/api/export/<export_id>/manifest` | — | `manifest.json` |
| `GET` | `/api/export/<export_id>/validation` | — | `validation_report.json` |
| `GET` | `/api/export/<export_id>/download` | — | ZIP archive (`409` if mandatory validation failed) |
| `GET` | `/api/export/<export_id>/files/<filename>` | — | Single allow-listed file (`404` on traversal) |
