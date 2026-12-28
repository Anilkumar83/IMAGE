# Image Edge Detection Using Approximate Negation Methods
### Phase 1 – Complete Python Software Implementation

---

## Project Overview

This project implements and evaluates **approximate negation circuits** for image edge detection, based on the research paper *"Analytical Error Evaluation and Hardware Implementation of Approximate Negation Circuits for Image Edge Detection"*.

Four negation methods are implemented and compared:

| Method | Formula | Description |
|---|---|---|
| **Exact** | −x = ~x + 1 | Reference two's-complement |
| **One's Complement** | −x ≈ ~x | Drop the +1 carry |
| **TCN (m)** | Truncated-Carry | Carry limited to m LSBs |
| **CTCN (m)** | Corrected TCN | TCN + correction logic |

---

## Folder Structure

```
project_root/
├── main.py                    # Main pipeline entry point
├── requirements.txt
├── README.md
├── src/
│   ├── image_input.py         # Step 1: image loading & preprocessing
│   ├── sobel_gradient.py      # Step 2: Gx/Gy Sobel computation
│   ├── negation_methods.py    # Step 3: all 4 negation algorithms
│   ├── edge_magnitude.py      # Step 4: |Gx|+|Gy| edge magnitude
│   ├── evaluation.py          # Step 6: error & image quality metrics
│   ├── proposed_improvement.py # Step 7: m-sweep & best config
│   ├── visualization.py       # Figures & comparison grids
│   └── results_export.py      # CSV export & summary tables
├── tests/
│   └── test_negation_methods.py  # Unit tests
├── sample_images/             # Input images (PNG/JPG)
└── output/
    ├── images/                # Edge images, comparisons
    ├── csv/                   # Result tables
    └── graphs/                # Plots (error vs m, PSNR, etc.)
```

---

## Installation

```bash
# Clone or download the project, then:
pip install -r requirements.txt
```

**Python 3.10+ required.**

---

## Usage

### Run with the default synthetic test image
```bash
python main.py
```

### Run with your own image
```bash
python main.py --image sample_images/your_image.png
```

### Full options
```bash
python main.py \
  --image sample_images/house.jpg \
  --max_dim 512 \
  --m_tcn 2 \
  --m_ctcn 2 \
  --n_bits 11 \
  --norm normalize \
  --no_display    # skip interactive figures, save to files only
```

| Argument | Default | Description |
|---|---|---|
| `--image` | auto | Path to PNG/JPG input image |
| `--max_dim` | 512 | Resize if largest dimension > this |
| `--m_tcn` | 2 | TCN carry-truncation parameter m |
| `--m_ctcn` | 2 | CTCN carry-truncation parameter m |
| `--n_bits` | 11 | Hardware word width (11 covers ±1020) |
| `--norm` | normalize | Edge image scaling: `normalize` or `clip` |
| `--no_display` | off | Suppress interactive figures |
| `--no_verify` | off | Skip negation verification table |

---

## Running Unit Tests

```bash
python -m pytest tests/test_negation_methods.py tests/test_phase1_comprehensive.py -v
```

## Running Benchmark & Hardware Reference Export

```bash
python main.py --no_display --benchmark
```

This generates:
- `output/images/` — Edge maps, gradients, comparison grids, difference maps
- `output/graphs/` — `mean_abs_error_vs_m.png`, `mred_vs_m.png`, `psnr_vs_m.png`, `ssim_vs_m.png`, `quality_vs_complexity.png`, `pareto_front.png`
- `output/csv/` — `summary_results.csv`, `arithmetic_error_metrics.csv`, `image_quality_metrics.csv`, `gradient_statistics.csv`, `m_sweep_results.csv`, `best_configuration.csv`, `benchmark_summary.csv`
- `output/experiments/` — Non-destructive experiment metadata, configuration, and execution logs
- `output/hardware_reference/` — `$readmemh`-compatible `.hex` files, `test_vectors.csv`, `intermediate_golden.csv`, `hardware_config.json`, `manifest.json`
- `docs/phase1/` — Complete repository audit, mathematical audit, bit-width analysis, and verification reports

---

## Pipeline Steps

```
Input Image (PNG/JPG)
      │
      ▼
[Step 1] Load → Grayscale (8-bit) → Resize
      │
      ▼
[Step 2] Sobel Gx, Gy  (signed int32, range ≈ ±1020)
      │
      ▼
[Step 3] Apply negation method to get |Gx|, |Gy|
      │  (4 methods: Exact, Ones, TCN(m), CTCN(m))
      ▼
[Step 4] Edge Magnitude = |Gx| + |Gy|  → Normalize to [0, 255]
      │
      ▼
[Step 5] Save & display edge images for all methods
      │
      ▼
[Step 6] Performance Evaluation
      │  • Arithmetic error: MAE, MSE, MRED, error rate
      │  • Image quality: PSNR, SSIM, pixel diff
      ▼
[Step 7] Proposed Improvement
         • Sweep m = 0,1,2,3,4,5 for TCN and CTCN
         • Plot error vs m, PSNR vs m, quality vs complexity
         • Select best configuration (highest PSNR/cost ratio)
```

---

## Negation Methods – Mathematical Definitions

### Exact Two's-Complement
$$-x = \tilde{x} + 1$$

### One's Complement (Approximate)
$$-x \approx \tilde{x}$$  
Error: exactly −1 for all non-zero inputs.

### Truncated-Carry Negation (TCN, parameter m)
Carry chain limited to the m least-significant bits:
- Low m bits: exact m-bit negation
- High (n−m) bits: bit-flip only (no carry)

For m=0: reduces to one's complement  
For m=n: equals exact negation

### Corrected TCN (CTCN, parameter m)
$$\text{CTCN}(x, m) = \text{TCN}(x, m) + c_{out} \cdot 2^m$$

where $c_{out} = 1$ if the low $m$ bits of $x$ are all zero ($x_{\text{low}} = 0$) for $1 \le m < W$ (exact carry-out condition from two's-complement negation of the lower $m$ bits). Confirm against the original IEEE paper PDF before external hardware sign-off.

---

## Platform v2.0.0 Quickstart (React + Flask + 10 Validated VLSI Files)

```powershell
# 1. Run backend & scientific tests
python -m pytest tests/test_negation_methods.py tests/test_phase1_comprehensive.py backend/tests/test_backend_suite.py -v

# 2. Build React + TypeScript frontend (served directly by Flask)
cd frontend
npm install
npm run build
cd ..

# 3. Start platform on http://127.0.0.1:5000
python backend/app.py
```

Full documentation is in `documentation/`, and a pre-generated validated 10-file VLSI reference package is in `examples/validated_vlsi_package/`.

---

## Output Files

| File | Description |
|---|---|
| `output/images/step1_input.png` | Original + grayscale |
| `output/images/step2_gradients.png` | Gx, Gy heat maps |
| `output/images/edge_exact_negation.png` | Reference edge image |
| `output/images/edge_ones_complement.png` | One's complement edges |
| `output/images/edge_tcn_m2.png` | TCN(m=2) edges |
| `output/images/edge_ctcn_m2.png` | CTCN(m=2) edges |
| `output/images/step5_comparison_grid.png` | All methods side-by-side |
| `output/images/step6_difference_images.png` | Error maps |
| `output/images/step7_comparison_with_best.png` | Including best config |
| `output/csv/arithmetic_error_metrics.csv` | Arithmetic errors |
| `output/csv/image_quality_metrics.csv` | PSNR, SSIM, MSE |
| `output/csv/summary_results.csv` | Consolidated summary |
| `output/csv/m_sweep_results.csv` | Full m-sweep data |
| `output/csv/best_configuration.csv` | Best m selection |
| `output/graphs/mean_abs_error_vs_m.png` | MAE vs m plot |
| `output/graphs/psnr_vs_m.png` | PSNR vs m plot |
| `output/graphs/quality_vs_complexity.png` | Quality vs hardware cost |

---

## Notes on Hardware Complexity Proxy

The "estimated logic cost" used in Step 7 is a **software-level relative count**:
```
logic_cost = m + 1   (m = carry bits; +1 for correction logic)
```
This is normalised to [0, 1] by dividing by (n_bits + 1).

> ⚠️ This proxy does **not** represent actual ASIC gate area, power, or timing.  
> Hardware teams must perform synthesis with proper technology libraries.

---

## Phase 2 (Future)
The verified algorithms in this Phase 1 software implementation will be translated to synthesizable Verilog RTL for hardware implementation, FPGA evaluation, and ASIC/VLSI physical design.

