# Benchmark Methodology

## Benchmark Collection (`sample_images/`)
| Category | File |
|---|---|
| Natural / Architectural | `benchmark_house.png` |
| Hardware / PCB | `circuit_pcb.png` |
| Reference Diagram | `reference_workflow.jpg` |
| Synthetic Geometry | `synthetic_test.png` |
| Continuous Texture | `texture_benchmark.png` |

## Execution Protocol
- Run via `python main.py --no_display --no_verify --benchmark`.
- All 5 images are processed with identical settings (`n_bits=11`, `m_tcn=2`, `m_ctcn=2`, `norm_mode=normalize`, `border_policy=reflect`).
- Results (15 rows: 3 approximate architectures × 5 images) are exported to `output/csv/benchmark_summary.csv`.
