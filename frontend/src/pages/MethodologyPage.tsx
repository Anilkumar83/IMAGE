import React from 'react';
import { AlertCircle } from 'lucide-react';
import { SectionHeader } from '../components/ui';

export function MethodologyPage() {
  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      <SectionHeader
        eyebrow="Mathematical Specification"
        title="Methodology & Scientific Basis"
        description="Complete formal definitions of the Sobel gradient pipeline, four negation architectures, numerical widths, evaluation metrics, and deterministic VLSI handoff contracts."
      />

      {/* Base paper transparency notice */}
      <div className="flex items-start gap-3 p-4 rounded-lg border border-amber-200 bg-amber-50 text-amber-950 text-sm">
        <AlertCircle className="w-5 h-5 shrink-0 text-amber-700 mt-0.5" />
        <div className="space-y-1">
          <div className="font-semibold">Scientific Source Verification Note (CTCN Carry Condition)</div>
          <p className="text-xs leading-relaxed text-amber-900">
            The original IEEE base paper PDF is not included in this repository. Under standard two&apos;s-complement
            binary arithmetic, <code>(-X_low) mod 2^m = (~X_low) + 1</code> generates a carry out of bit{' '}
            <code>m − 1</code> if and only if <code>X_low == 0</code>. An older repository README stated{' '}
            <code>x_low != 0</code>. This platform implements the mathematically derived <code>x_low == 0</code>{' '}
            condition and flags the original paper text check explicitly before any external hardware sign-off.
          </p>
        </div>
      </div>

      {/* 1. Sobel */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950 border-b border-neutral-200 pb-2">
          1. Sobel 3×3 Gradient Operator (2D Correlation Convention)
        </h3>
        <p className="text-sm text-neutral-700 leading-relaxed">
          Unflipped 2D correlation is used across both Python evaluation and exported hardware reference files so
          gradient signs directly match a standard row-major 3×3 sliding pixel window.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="surface-card p-4">
            <div className="font-mono text-xs text-neutral-500 mb-2">Horizontal Kernel (Gx)</div>
            <pre className="eq-block">{`[ -1   0   1 ]
[ -2   0   2 ]
[ -1   0   1 ]

Gx = (p02 + 2·p12 + p22) - (p00 + 2·p10 + p20)`}</pre>
          </div>
          <div className="surface-card p-4">
            <div className="font-mono text-xs text-neutral-500 mb-2">Vertical Kernel (Gy)</div>
            <pre className="eq-block">{`[ -1  -2  -1 ]
[  0   0   0 ]
[  1   2   1 ]

Gy = (p20 + 2·p21 + p22) - (p00 + 2·p01 + p02)`}</pre>
          </div>
        </div>
        <p className="text-xs font-mono text-neutral-600">
          8-bit pixels [0, 255] ⇒ theoretical Gx, Gy ∈ [−1020, +1020] ⇒ fits in 11-bit signed two&apos;s complement [−1024, +1023].
        </p>
      </section>

      {/* 2. Four Negation Models */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950 border-b border-neutral-200 pb-2">
          2. Four Negation Architectures (Word Width W)
        </h3>
        <div className="space-y-3">
          <div className="surface-card p-4 space-y-2">
            <div className="text-sm font-semibold">2.1 Exact Two&apos;s-Complement Negation</div>
            <div className="eq-block">Y_exact,u = (~X_u + 1) mod 2^W</div>
            <p className="text-xs text-neutral-600">
              For the most-negative W-bit signed value X = −2^(W−1) (e.g., −1024 for W = 11), its W-bit wrapped pattern
              is 0x400, which equals +1024 when reinterpreted as an 11-bit unsigned magnitude.
            </p>
          </div>
          <div className="surface-card p-4 space-y-2">
            <div className="text-sm font-semibold">2.2 One&apos;s-Complement Negation</div>
            <div className="eq-block">Y_ones,u = (~X_u) mod 2^W    |    signed error = −1 LSB for all X ≠ −2^(W−1)</div>
            <p className="text-xs text-neutral-600">
              Drops the +1 carry addition completely. Pure bitwise inversion with zero carry chain.
            </p>
          </div>
          <div className="surface-card p-4 space-y-2">
            <div className="text-sm font-semibold">2.3 Truncated Carry Negation (TCN, parameter m ∈ [0, W])</div>
            <div className="eq-block">
              low_mask = 2^m − 1 ;  high_mask = (2^W − 1) ^ low_mask{'\n'}
              Y_TCN,u = ((~X_high) &amp; high_mask) | ((−X_low) &amp; low_mask)
            </div>
            <p className="text-xs text-neutral-600">
              Exact when X_low ≠ 0; underestimates exact negation by −2^m whenever X_low == 0. Reduces to One&apos;s Complement at m = 0 and Exact at m = W.
            </p>
          </div>
          <div className="surface-card p-4 space-y-2">
            <div className="text-sm font-semibold">2.4 Corrected Truncated Carry Negation (CTCN, parameter m ∈ [0, W])</div>
            <div className="eq-block">
              c_out = 1 if (X_u &amp; (2^m − 1)) == 0 else 0    (for 1 ≤ m &lt; W){'\n'}
              Y_CTCN,u = (Y_TCN,u + c_out · 2^m) mod 2^W
            </div>
            <p className="text-xs text-neutral-600">
              m = 0 defaults to the uncorrected One&apos;s Complement baseline; m = W matches Exact negation. Under the exact carry predictor, CTCN(m ≥ 1) cancels the dropped carry error mathematically.
            </p>
          </div>
        </div>
      </section>

      {/* 3. Edge Magnitude & Normalization */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950 border-b border-neutral-200 pb-2">
          3. Edge Magnitude vs. Display Normalization
        </h3>
        <div className="eq-block">
          |G|_approx = G if G ≥ 0 else negate_approx(G)   ∈ [0, 1020] (11-bit unsigned){'\n'}
          M_raw      = |Gx|_approx + |Gy|_approx          ∈ [0, 2040] (12-bit unsigned)
        </div>
        <p className="text-sm text-neutral-700 leading-relaxed">
          Raw mathematical magnitudes (<code>expected_edge_magnitude.hex</code>) are strictly separated from 8-bit
          display normalization (<code>normalize</code> using one shared <code>global_max</code> across all methods,{' '}
          <code>clip</code> saturating at 255, or <code>shift8</code> right-shifting by 3 bits so 2040 → 255). On
          low-contrast images with small <code>global_max</code> (such as <code>texture_benchmark.png</code> where{' '}
          <code>max = 36</code>), linear display normalization amplifies small raw differences proportionally.
        </p>
      </section>

      {/* 4. Metrics & Optimization */}
      <section className="space-y-4">
        <h3 className="text-xl font-semibold text-neutral-950 border-b border-neutral-200 pb-2">
          4. Evaluation Metrics &amp; Deterministic Selection Rule
        </h3>
        <div className="overflow-x-auto surface-card">
          <table className="w-full text-sm text-left">
            <thead className="bg-neutral-50 border-b border-neutral-200 text-xs uppercase font-mono text-neutral-500">
              <tr>
                <th className="px-4 py-2.5">Level</th>
                <th className="px-4 py-2.5">Metric</th>
                <th className="px-4 py-2.5">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-200 text-xs">
              <tr>
                <td className="px-4 py-2.5 font-mono">Arithmetic</td>
                <td className="px-4 py-2.5 font-medium">MAE, MSE, Error Rate, MRE, MRED</td>
                <td className="px-4 py-2.5 text-neutral-600">Measured directly on negative gradients vs exact W-bit negation; zero references explicitly excluded &amp; counted.</td>
              </tr>
              <tr>
                <td className="px-4 py-2.5 font-mono">Image Quality</td>
                <td className="px-4 py-2.5 font-medium">MSE, MAE, PSNR (dB), SSIM, Max Diff, Edge F1</td>
                <td className="px-4 py-2.5 text-neutral-600">MSE = 0 reported as lossless (<code>psnr_db = null</code>, <code>∞ (Lossless)</code>) — never bare JSON Infinity.</td>
              </tr>
              <tr>
                <td className="px-4 py-2.5 font-mono">Optimization</td>
                <td className="px-4 py-2.5 font-medium">Complexity Proxy (Not FPGA Area)</td>
                <td className="px-4 py-2.5 text-neutral-600">Minimum proxy among Pareto-optimal configs meeting PSNR &amp; SSIM thresholds; deterministic 6-level tie-break.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
