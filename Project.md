Worked for 52s

### Complete project roadmap — Software → Hardware → FPGA → VLSI

Now we have a much clearer picture of the actual implementation status. We should stop treating this as a project that needs to be built from scratch. You already have substantial software, RTL, verification, and deployment work completed.

Our objective is to turn the existing implementation into a complete, research-grade Approximate Negation Based Image Edge Detection System, with a professional interactive website and a properly verified hardware implementation.

I will use the codebase inventory you supplied as our current baseline. I have not independently opened your local C: drive files, so we will verify individual source files before modifying them.

### 1\. Final project vision

Project: Approximate Negation Based Image Edge Detection and Hardware Optimization Platform

The project will have four connected layers:

* Software research engine: Image processing, four negation architectures, mathematical evaluation and parameter optimization.

* Hardware implementation: Synthesizable Verilog modules for Sobel, approximate negation, magnitude and streaming.

* Hardware verification and optimization: Python/RTL co-verification, FPGA synthesis, timing and power analysis.

* Interactive research platform: A responsive website where users upload images, compare algorithms, explore hardware architectures and inspect implementation results.

### Final system architecture

USER INTERFACE

Image upload · Algorithm selection · Configuration · Results dashboard

PYTHON ENGINE

Sobel · Negation · Evaluation · Optimization

HARDWARE ENGINE

RTL · Simulation · FPGA synthesis

VERIFICATION & COMPARISON

Python golden reference · RTL results · Error analysis · PPA comparison

RESEARCH RESULTS

Edge images · Accuracy · Area · Delay · Power · Reports

### 2\. Divide the entire project into phases

We will use milestone-based development. A phase is completed only when its deliverables and tests pass.

Phase 0 — Existing project audit

Reported complete

* Review every existing Python module.

* Review all 11 RTL modules.

* Review all testbenches and simulation scripts.

* Check current Git history and deployment.

* Identify duplicate, incomplete and inconsistent implementations.

Phase 1 — Software research engine

Enhancement required

* Validate all four mathematical negation methods.

* Verify Sobel gradients and signed arithmetic.

* Improve image processing and evaluation.

* Improve parameter optimization.

* Add reproducible experiment management.

* Generate complete software reports.

Phase 2 — Software-to-hardware bridge

Enhancement required

* Export hardware configurations.

* Export pixel and gradient vectors.

* Export golden reference outputs.

* Export expected magnitude and edge maps.

* Add automated Python/RTL comparison.

* Define a fixed hardware data-exchange format.

Phase 3 — RTL design and verification

Base implementation reported complete

* Verify existing 11-bit negation modules.

* Verify Sobel hardware.

* Verify absolute-value selection.

* Verify magnitude and normalization.

* Verify streaming pixel interface.

* Verify complete top-level image pipeline.

Phase 4 — FPGA synthesis and implementation

Not implemented

* Select FPGA device and constraints.

* Synthesize all four architectures.

* Generate utilization reports.

* Perform placement and routing.

* Analyze timing and power.

* Compare hardware configurations.

Phase 5 — ASIC/VLSI implementation

Future milestone

* Prepare technology-mapped synthesis.

* Generate standard-cell reports.

* Perform floorplanning.

* Clock-tree synthesis where required.

* Place and route.

* Analyze timing, power and area.

* Generate final physical-design deliverables.

Phase 6 — Professional interactive website

Upgrade required

* Research dashboard.

* Image processing workspace.

* Architecture comparison.

* Parameter optimization.

* Hardware verification dashboard.

* FPGA PPA reports.

* Downloadable experiment reports.

Phase 7 — Final integration and release

Future milestone

* End-to-end validation.

* Documentation.

* Reproducible benchmark suite.

* Deployment.

* Final demonstration and research report.

Development priority: Phase 1 → Phase 2 → Phase 3 verification → Phase 4. The website can be developed alongside these milestones, but it must display real experiment results rather than fabricated hardware data.

### 3\. Phase 1 — Software research engine

This is our immediate priority.

Your existing Python implementation is already substantial. We should upgrade it instead of rewriting everything.

### 3.1 Existing modules and required upgrades

| File                    | Required improvement                                                    |
| ----------------------- | ----------------------------------------------------------------------- |
| image_input.py          | Robust image loading, validation, resizing and metadata                 |
| sobel_gradient.py       | Exact gradient calculations, boundary handling and bit-width validation |
| negation_methods.py     | Mathematical validation of all four architectures                       |
| edge_magnitude.py       | Signed-to-unsigned conversion, magnitude and overflow validation        |
| evaluation.py           | Complete arithmetic and image-quality metrics                           |
| proposed_improvement.py | Better parameter optimization and multi-objective ranking               |
| visualization.py        | High-quality comparison plots                                           |
| results_export.py       | Structured experiment results and hardware exports                      |

### New software modules

```text
src/
│
├── image_input.py
├── sobel_gradient.py
├── negation_methods.py
├── edge_magnitude.py
├── evaluation.py
├── proposed_improvement.py
├── visualization.py
├── results_export.py
│
├── hardware_export.py          NEW
├── hardware_validation.py      NEW
├── hardware_config.py          NEW
├── experiment_manager.py       NEW
├── benchmark_suite.py          NEW
├── reproducibility.py          NEW
├── statistical_analysis.py     NEW
└── report_generator.py         NEW
```

### Upgraded software features

Feature 1 — Four-architecture comparison

Compare:

* Exact two's-complement negation.

* One's-complement negation.

* Truncated Carry Negation (TCN).

* Corrected Truncated Carry Negation (CTCN).

Every method must use the same input image, dimensions, normalization policy and evaluation reference.

Feature 2 — Advanced parameter optimization

Your current sweep covers a limited set of values. Extend it to all valid intermediate values for the configured width.

For 11-bit gradients:

m \\in \\{1,2,\\ldots,10\\}

Evaluate each configuration using:

* PSNR.

* SSIM.

* MAE.

* MSE.

* MRED.

* Relative complexity estimate.

Do not treat the existing `logic_cost` proxy as actual hardware area.

Add a Pareto-front analysis so configurations that balance quality and estimated complexity can be identified without hiding trade-offs.

Feature 3 — Benchmark suite

Add a consistent benchmark collection:

| Category  | Image                  |
| --------- | ---------------------- |
| Natural   | benchmark_house.png    |
| Texture   | texture_benchmark.png  |
| Hardware  | circuit_pcb.png        |
| Synthetic | synthetic_test.png     |
| Reference | reference_workflow.jpg |

Add optional standard test images later, with their sources and licenses recorded.

Feature 4 — Reproducible experiments

Every experiment should save:

* Experiment ID.

* Image filename and SHA-256.

* Software version / Git commit.

* Gradient width.

* Selected architecture.

* Parameter .

* Normalization mode.

* Random seed, where applicable.

* Metrics and execution time.

* Configuration JSON.

This is important for research reproducibility.

### 3.2 Software outputs that must be generated

This is the most important deliverable of Phase 1.

Final software output structure

```text
output/
│
├── images/
│   ├── input_image.png
│   ├── grayscale.png
│   ├── gradient_gx.png
│   ├── gradient_gy.png
│   ├── exact_edges.png
│   ├── ones_edges.png
│   ├── tcn_edges.png
│   └── ctcn_edges.png
│
├── graphs/
│   ├── quality_comparison.png
│   ├── arithmetic_error.png
│   ├── psnr_vs_m.png
│   ├── ssim_vs_m.png
│   ├── complexity_vs_quality.png
│   └── pareto_front.png
│
├── csv/
│   ├── summary_results.csv
│   ├── arithmetic_error_metrics.csv
│   ├── image_quality_metrics.csv
│   ├── gradient_statistics.csv
│   ├── m_sweep_results.csv
│   └── best_configuration.csv
│
├── experiments/
│   ├── experiment_metadata.json
│   ├── configuration.json
│   └── execution_log.json
│
└── hardware_reference/
    ├── manifest.json
    ├── hardware_config.json
    ├── pixels.hex
    ├── gradients_gx.hex
    ├── gradients_gy.hex
    ├── negation_inputs.hex
    ├── negation_expected.hex
    ├── magnitude_expected.hex
    ├── edge_expected.hex
    ├── intermediate_golden.csv
    └── test_vectors.csv
```

### 4\. Phase 2 — The software-to-hardware interface

This is where we need to be particularly careful.

Your existing hardware already includes a streaming `edge_detector_top.v`, with pixel input, Sobel processing, absolute-value selection, magnitude and normalization.

That means we need two types of software reference data.

### 4.1 Dataset A — Block-level arithmetic verification

This dataset tests individual hardware blocks.

| Python output           | Hardware input           |
| ----------------------- | ------------------------ |
| Signed                  | Negation input           |
| Signed                  | Negation input           |
| Selected architecture   | method_sel               |
| Parameter               | TCN/CTCN configuration   |
| Expected negation       | Expected RTL output      |
| Expected absolute value | Absolute-value reference |

The RTL should be checked against Python for every tested gradient value.

### 4.2 Dataset B — Full image-stream verification

This dataset tests the complete `edge_detector_top.v`.

| Python output           | Hardware use                      |
| ----------------------- | --------------------------------- |
| Grayscale image         | Pixel stream input                |
| Image width             | Frame configuration, if supported |
| Image height            | Frame configuration, if supported |
| Pixel ordering          | Streaming order                   |
| Expected                | Intermediate reference            |
| Expected                | Intermediate reference            |
| Expected edge magnitude | Final arithmetic reference        |
| Expected edge image     | Final normalized output reference |

The distinction matters:

* For the individual negation modules, provide gradients.

* For the complete streaming edge detector, provide grayscale pixels.

Do not feed Sobel gradients into the full top-level design if that top-level already computes Sobel internally.

### 4.3 Important bit-width contract

Your current reported implementation uses:

| Signal            | Width   | Format             |
| ----------------- | ------- | ------------------ |
| Input pixel       | 8 bits  | Unsigned           |
| Sobel             | 11 bits | Signed             |
| Sobel             | 11 bits | Signed             |
| Negation input    | 11 bits | Signed bit pattern |
| Absolute gradient | 11 bits | Unsigned           |
| Magnitude         | 12 bits | Unsigned           |
| Normalized pixel  | 8 bits  | Unsigned           |

The 32-bit RTL experiment should be maintained as a separate configurable arithmetic experiment, not silently mixed into the 11-bit image-processing pipeline.

There is one subtle issue: the 11-bit signed range is to , and the Sobel range you reported is to . The most-negative value is therefore outside the observed Sobel range but must still be tested in standalone negation verification.

### 4.4 Exact hardware verification outputs

We should have a fixed comparison report:

```text
HARDWARE VERIFICATION REPORT

Configuration:
    Width       : 11
    Architecture: Exact / Ones / TCN / CTCN
    M           : Selected parameter

Verification:
    Total vectors
    Passed vectors
    Failed vectors
    Mismatch percentage
    Maximum absolute error
    Mean absolute error

Image verification:
    Gx comparison
    Gy comparison
    Magnitude comparison
    Final edge image comparison

Status:
    PASS / FAIL
```

For the negation blocks, the goal is zero mismatches against the same bit-exact mathematical reference. Approximation error relative to exact negation is a separate research metric and must not be confused with RTL implementation errors.

### 4.5 Phase 2 acceptance criteria

* Python outputs are deterministic.

* Every exported vector has a defined width and signed interpretation.

* Input and expected-output files have matching vector counts.

* No overflow or sign-extension ambiguity.

* The RTL testbench can read the exported files.

* The comparison script identifies the exact mismatching vector.

* The manifest identifies the configuration and source experiment.

Only after these criteria pass should we freeze the software reference.

### 5\. Phase 3 — Hardware implementation and verification

Based on your inventory, you already have these hardware modules:

```text
hardware/
│
├── rtl/
│   ├── neg_exact.v
│   ├── neg_ones_cpl.v
│   ├── neg_tcn.v
│   ├── neg_ctcn.v
│   │
│   ├── sobel_gx.v
│   ├── sobel_gy.v
│   ├── abs_val.v
│   ├── edge_magnitude.v
│   ├── norm_output.v
│   │
│   ├── pixel_interface.v
│   └── edge_detector_top.v
│
├── tb/
├── sim/
└── verification/
```

We should not replace these modules without first comparing their actual implementation to the paper and the Python golden model.

### Hardware verification milestones

| Milestone | Verification                     |
| --------- | -------------------------------- |
| H1        | Four negation architectures      |
| H2        | Sobel                            |
| H3        | Sobel                            |
| H4        | Absolute-value selector          |
| H5        | Edge magnitude                   |
| H6        | Output normalization             |
| H7        | Pixel interface and line buffers |
| H8        | Complete top-level design        |
| H9        | Python-to-RTL co-simulation      |

Your inventory reports exhaustive verification of 2,048 possible 11-bit input patterns for the negation modules. Preserve that result and rerun it against the frozen Python reference after the CTCN equation has been finalized.

### Additional hardware features to add

* Parameterized support.

* Consistent reset and initialization behavior.

* Clear valid/ready or documented streaming timing.

* Frame boundary handling.

* Overflow assertions.

* Latency measurement.

* Self-checking testbenches.

* Automated simulation reports.

For the final image pipeline, the same pixel ordering, border policy and normalization rules must be used in Python and RTL.

### 6\. Phase 4 — FPGA synthesis and hardware performance

This phase is not complete according to your inventory.

Here we move beyond functional correctness and establish actual hardware performance.

### Required reports

| Metric              | What it tells us                     |
| ------------------- | ------------------------------------ |
| LUTs                | Combinational FPGA logic utilization |
| Flip-flops          | Sequential storage utilization       |
| DSPs                | Dedicated arithmetic resources       |
| BRAM                | Memory usage                         |
| Maximum frequency   | Timing capability                    |
| Critical path delay | Longest timing path                  |
| Dynamic power       | Switching-related power estimate     |
| Static power        | Device leakage estimate              |

### Experiments to perform

* Synthesize the exact architecture.

* Synthesize the one's-complement architecture.

* Synthesize TCN across different values.

* Synthesize CTCN across different values.

* Compare all architectures under identical constraints.

* Repeat for the complete image-processing top-level.

Record FPGA part number, Vivado version, clock constraint, tool settings and report provenance.

Do not compare a standalone negator against a complete Sobel pipeline as though they were equivalent hardware.

### 7\. Phase 5 — ASIC/VLSI implementation

This is a separate stage from FPGA synthesis.

The eventual flow will be:

1. RTL source and testbenches

2. Technology-independent synthesis checks

3. Technology-mapped synthesis

4. Standard-cell area analysis

5. Floorplanning

6. Placement

7. Clock-tree synthesis

8. Routing

9. Static timing analysis

10. Power analysis and physical verification

11. Final layout / GDSII

Possible tools, depending on access and technology:

* Yosys for open-source synthesis.

* OpenROAD for an open-source physical-design flow.

* SkyWater SKY130 or GF180MCU PDKs for suitable educational ASIC experiments.

* Commercial tools if your institution has licensed access.

An FPGA utilization report is not an ASIC standard-cell area report. We will keep these results separate.

### 8\. Phase 6 — Professional website redesign

Now for the UI.

I recommend retaining Flask and the existing Python engine initially. We should not introduce an entirely new backend merely for appearance.

The existing Flask API can serve the research engine. Build a modern React frontend around it, provided the existing API contracts are documented and stable.

White background · Black typography · Minimal scientific interface · Responsive layout.

### Recommended frontend stack

| Technology         | Purpose                                |
| ------------------ | -------------------------------------- |
| React + TypeScript | Main frontend                          |
| Vite               | Development and bundling               |
| Tailwind CSS       | Styling and responsive layout          |
| GSAP               | Advanced page and component animation  |
| ScrollTrigger      | Scroll-based storytelling              |
| Framer Motion      | Interface transitions and interactions |
| Lucide React       | Consistent icons                       |
| Recharts           | Metrics and analytical charts          |
| React Three Fiber  | Optional interactive 3D architecture   |
| React Dropzone     | Image upload                           |
| Zustand            | Shared application state               |
| TanStack Query     | API requests and caching               |

We should use GSAP for meaningful transitions, not animate every element. Avoid using both GSAP and Framer Motion for the same component.

### Website pages and features

01 — Landing page

Public

![Transluce:An independent research lab developing open, scalable AI-driven tools for understanding and steering AI systems transparently and reliably. - MOGE](https://images.openai.com/static-rsc-4/lq0qZ9_NPbTASl0-PWCc2UKt5dNt0PYdA81UYzuUSwI4dXA13kPsSN1jo-BsaNDRtcqN9T82TSsWOgZfO-4oGnQh1T8eeXZnoksi3kp04nLDuk-zG4EgKYb6NYO-Jy-C0PY6jBhzmqXBOdtVgoOq8DcIpbls6lK3v0MSZjGI19g7nktc9Na7qEYKBP7prCSd?purpose=fullsize)

* Project introduction.

* Research objective.

* Animated architecture overview.

* Four architecture highlights.

* Explore project CTA.

02 — Image processing studio

![Image Pipeline Lab (Beta)](https://images.openai.com/static-rsc-4/mw7ufyGecVSrlp3iBeiNNEPx2DAefx61gXspm2SqYlAC9ENG7j6jW9Qg2vro3sDV8sqQwXEXDiAYiBgMPYzOaIl3__KmYcMGmBddVYqjvlV7FnHRxp_-0hdyOsVxigSYOFajwsjt2grYtjCUMEihaGq6cihfhtR3d9Q790oce7nOqNo7FhUbbTJxEX8mKkoW?purpose=fullsize)

* Drag-and-drop image upload.

* Image preview.

* Architecture selection.

* Parameter control.

* Normalization options.

* Before/after comparison.

* Export processed images.

03 — Architecture laboratory

![Celus 使用 AI 实现电路板设计的自动化 - 智源社区](https://images.openai.com/st