import React from 'react';
import { SectionHeader } from '../components/ui';

const TEN_FILES = [
  { name: 'hardware_config.json', mode: 'A · B · C', fmt: 'JSON', width: 'Config', desc: 'Selected architecture, word width, signedness, overflow/rounding rules, Sobel & magnitude conventions, provenance.' },
  { name: 'test_vectors.csv', mode: 'A · C', fmt: 'CSV', width: 'W-bit', desc: 'Standalone verification rows: vector_id, input_value/hex, bit_width, method, parameter_m, expected_exact/hex, expected_approximate/hex, expected_error.' },
  { name: 'input_vectors.hex', mode: 'A · C', fmt: 'HEX', width: 'W-bit s', desc: 'Fixed-width uppercase two’s-complement arithmetic inputs, one word per line ($readmemh-compatible).' },
  { name: 'intermediate_golden.csv', mode: 'A · C', fmt: 'CSV', width: 'Mixed', desc: 'Low/high bit splits, TCN raw, carry_out, correction_term, plus Sobel Gx/Gy/abs/raw_magnitude when image is present.' },
  { name: 'expected_outputs.hex', mode: 'A · C', fmt: 'HEX', width: 'W-bit s', desc: 'Expected signed two’s-complement arithmetic outputs aligned line-by-line with input_vectors.hex.' },
  { name: 'manifest.json', mode: 'A · B · C', fmt: 'JSON', width: 'Meta', desc: 'Dataset provenance: IDs, timestamps, dimensions, counts, file sizes, SHA-256 checksums, assumptions (zero local paths).' },
  { name: 'grayscale_pixels.hex', mode: 'B · C', fmt: 'HEX', width: '8-bit u', desc: 'Row-major 8-bit unsigned grayscale pixels (top-left to bottom-right), exact count = H × W.' },
  { name: 'image_config.json', mode: 'B · C', fmt: 'JSON', width: 'Meta', desc: 'Image width/height, pixel depth, color model, ordering, border policy, Sobel kernel, gradient & magnitude widths.' },
  { name: 'expected_gx_gy.hex', mode: 'B · C', fmt: 'HEX', width: '11-bit s', desc: 'Interleaved row-major gradients: line 2*i = Gx[i], line 2*i+1 = Gy[i] (3 uppercase hex digits, total 2 × H × W).' },
  { name: 'expected_edge_magnitude.hex', mode: 'B · C', fmt: 'HEX', width: '12-bit u', desc: 'Raw unnormalized L1 edge magnitude |Gx| + |Gy| in [0, 2040] (3 uppercase hex digits, total H × W).' },
];

const ENDPOINTS = [
  ['GET', '/api/health', 'Service health & supported architectures'],
  ['GET', '/api/samples', 'List built-in benchmark sample images'],
  ['POST', '/api/image/upload', 'Validate & store uploaded image (magic-byte + size + dim checks)'],
  ['POST', '/api/experiment/compare', 'Execute all 4 negation architectures on identical Sobel gradients'],
  ['GET', '/api/experiment/results/<id>', 'Retrieve stored experiment metadata & metrics'],
  ['POST', '/api/optimization/run', 'Run deterministic parameter sweep & Pareto analysis'],
  ['POST', '/api/export/arithmetic', 'Generate & validate Mode A arithmetic package (6 files)'],
  ['POST', '/api/export/full-image', 'Generate & validate Mode B full-image package (6 files)'],
  ['POST', '/api/export/combined', 'Generate & validate combined 10-file VLSI package'],
  ['GET', '/api/export/<id>/status|manifest|validation', 'Inspect export record, manifest, and validation report'],
  ['GET', '/api/export/<id>/download', 'Download validated ZIP archive (blocked if validation fails)'],
  ['GET', '/api/export/<id>/files/<filename>', 'Download individual verified file (path-traversal safe)'],
];

export function DocumentationPage() {
  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      <SectionHeader
        eyebrow="VLSI Integration Specification"
        title="Documentation & Ten-File Contract"
        description="Reference guide for external VLSI engineers importing generated packages into independent simulation and verification workflows."
      />

      {/* Ten Files */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950">Exact Ten Required VLSI Handoff Files</h3>
        <div className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-neutral-50 border-b border-neutral-200 font-mono text-neutral-500">
                <tr>
                  <th className="px-4 py-2.5">#</th>
                  <th className="px-4 py-2.5">Filename</th>
                  <th className="px-3 py-2.5">Modes</th>
                  <th className="px-3 py-2.5">Format</th>
                  <th className="px-3 py-2.5">Width</th>
                  <th className="px-4 py-2.5">Contract Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-200">
                {TEN_FILES.map((f, idx) => (
                  <tr key={f.name} className="hover:bg-neutral-50">
                    <td className="px-4 py-2.5 font-mono text-neutral-400">{String(idx + 1).padStart(2, '0')}</td>
                    <td className="px-4 py-2.5 font-mono font-medium text-neutral-950">{f.name}</td>
                    <td className="px-3 py-2.5 font-mono text-blue-700">{f.mode}</td>
                    <td className="px-3 py-2.5 font-mono">{f.fmt}</td>
                    <td className="px-3 py-2.5 font-mono">{f.width}</td>
                    <td className="px-4 py-2.5 text-neutral-600 leading-relaxed">{f.desc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Ordering diagram */}
      <section className="space-y-3">
        <h3 className="text-xl font-semibold text-neutral-950">Row-Major &amp; Interleaved HEX Ordering</h3>
        <pre className="eq-block text-xs leading-relaxed">{`Pixel index i = r * WIDTH + c   (r = 0..HEIGHT-1, c = 0..WIDTH-1)

grayscale_pixels.hex        : line i       -> pixel[i]   (8-bit unsigned,  2 hex digits, 00..FF)
expected_gx_gy.hex          : line 2*i     -> Gx[i]      (11-bit signed,   3 hex digits, mask 0x7FF)
                              line 2*i + 1 -> Gy[i]      (11-bit signed,   3 hex digits, mask 0x7FF)
expected_edge_magnitude.hex : line i       -> |Gx|+|Gy|  (12-bit unsigned, 3 hex digits, 000..7F8)`}</pre>
      </section>

      {/* REST API Table */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950">Backend REST API Reference</h3>
        <div className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-neutral-50 border-b border-neutral-200 font-mono text-neutral-500">
                <tr>
                  <th className="px-4 py-2.5">Method</th>
                  <th className="px-4 py-2.5">Endpoint</th>
                  <th className="px-4 py-2.5">Purpose</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-200">
                {ENDPOINTS.map(([m, ep, desc]) => (
                  <tr key={ep} className="hover:bg-neutral-50">
                    <td className="px-4 py-2.5 font-mono font-semibold text-blue-700">{m}</td>
                    <td className="px-4 py-2.5 font-mono text-neutral-950">{ep}</td>
                    <td className="px-4 py-2.5 text-neutral-600">{desc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
