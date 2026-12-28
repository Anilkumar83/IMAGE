import React, { useState } from 'react';
import { Play, Download, Award, Info } from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import { ErrorBanner, LoadingSpinner, SectionHeader } from '../components/ui';
import { downloadCsv, runOptimization } from '../services/api';
import type { ActiveSource, MethodKey, OptimizationResult } from '../types/api';

export function OptimizationPage({
  activeSource,
  bitWidth,
  maxDim,
  borderPolicy,
  normMode,
  optResult,
  setOptResult,
}: {
  activeSource: ActiveSource;
  bitWidth: number;
  maxDim: number;
  borderPolicy: string;
  normMode: string;
  optResult: OptimizationResult | null;
  setOptResult: (r: OptimizationResult) => void;
}) {
  const [mMin, setMMin] = useState(0);
  const [mMax, setMMax] = useState(bitWidth);
  const [psnrThr, setPsnrThr] = useState(30);
  const [ssimThr, setSsimThr] = useState(0.95);
  const [methods, setMethods] = useState<MethodKey[]>(['ones_cpl', 'tcn', 'ctcn']);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleMethod = (m: MethodKey) => {
    setMethods((prev) =>
      prev.includes(m) ? (prev.length > 1 ? prev.filter((x) => x !== m) : prev) : [...prev, m]
    );
  };

  const handleRun = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await runOptimization({
        image_id: activeSource.kind === 'upload' ? activeSource.imageId : undefined,
        sample_name: activeSource.kind === 'sample' ? activeSource.sampleName : undefined,
        methods,
        m_min: mMin,
        m_max: Math.min(mMax, bitWidth),
        bit_width: bitWidth,
        max_dim: maxDim,
        border_policy: borderPolicy,
        norm_mode: normMode,
        psnr_threshold: psnrThr,
        ssim_threshold: ssimThr,
      });
      setOptResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Optimization sweep failed.');
    } finally {
      setLoading(false);
    }
  };

  const lineData = (() => {
    if (!optResult) return [];
    const ms = Array.from(new Set(optResult.records.map((r) => r.m))).sort((a, b) => a - b);
    const onesRow = optResult.records.find((r) => r.method === 'ones_cpl');
    return ms.map((m) => {
      const tcn = optResult.records.find((r) => r.method === 'tcn' && r.m === m);
      const ctcn = optResult.records.find((r) => r.method === 'ctcn' && r.m === m);
      return {
        m,
        tcn_mae: tcn?.arith_mae ?? null,
        ctcn_mae: ctcn?.arith_mae ?? null,
        ones_mae: onesRow?.arith_mae ?? null,
        tcn_ssim: tcn?.ssim ?? null,
        ctcn_ssim: ctcn?.ssim ?? null,
        ones_ssim: onesRow?.ssim ?? null,
      };
    });
  })();

  const finitePsnrMax = optResult
    ? Math.max(
        60,
        ...optResult.records.filter((r) => r.psnr_db !== null).map((r) => r.psnr_db as number)
      )
    : 60;
  const losslessPlotY = Math.round(finitePsnrMax + 5);

  const scatterFor = (meth: MethodKey) =>
    (optResult?.records || [])
      .filter((r) => r.method === meth)
      .map((r) => ({
        x: r.complexity_proxy,
        y: r.is_lossless ? losslessPlotY : (r.psnr_db ?? 0),
        label: `${meth}(m=${r.m}) ${r.is_lossless ? '∞' : `${r.psnr_db?.toFixed(1)} dB`}`,
      }));

  const exportCsv = () => {
    if (!optResult) return;
    downloadCsv(
      `optimization_sweep_${optResult.image_info.image_id}.csv`,
      [
        'method', 'm', 'arith_mae', 'arith_mred', 'arith_error_rate',
        'mae_img', 'mse_img', 'psnr', 'ssim', 'max_pixel_diff',
        'complexity_proxy', 'is_pareto_optimal', 'meets_constraints',
      ],
      optResult.records.map((r) => [
        r.method, r.m, r.arith_mae, r.arith_mred, r.arith_error_rate,
        r.mae_img, r.mse_img, r.is_lossless ? 'inf' : r.psnr_db,
        r.ssim, r.max_pixel_diff, r.complexity_proxy,
        r.is_pareto_optimal, r.meets_constraints,
      ])
    );
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <SectionHeader
          eyebrow="Parameter Sweep"
          title="Parameter Optimization & Pareto Analysis"
          description="Sweep carry-truncation parameter m under explicit quality constraints with deterministic tie-breaking. Algorithmic complexity proxy is NOT measured FPGA/ASIC area."
        />
        {optResult && (
          <button
            onClick={exportCsv}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md border border-neutral-300 bg-white text-sm font-medium hover:bg-neutral-50 shrink-0"
          >
            <Download className="w-4 h-4" />
            Export Sweep CSV
          </button>
        )}
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      {/* Sweep Controls */}
      <div className="surface-card p-5 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="lg:col-span-2">
            <div className="text-xs font-medium text-neutral-700 mb-2">Included Methods</div>
            <div className="flex flex-wrap gap-2">
              {(['ones_cpl', 'tcn', 'ctcn'] as MethodKey[]).map((m) => (
                <button
                  key={m}
                  onClick={() => toggleMethod(m)}
                  className={`px-3 py-1.5 rounded text-xs font-mono border transition-colors ${
                    methods.includes(m)
                      ? 'bg-neutral-950 text-white border-neutral-950'
                      : 'bg-white text-neutral-600 border-neutral-300 hover:bg-neutral-50'
                  }`}
                >
                  {m === 'ones_cpl' ? "One's CPL" : m.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-neutral-700 mb-1">m Range (min – max)</label>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={0}
                max={bitWidth}
                value={mMin}
                onChange={(e) => setMMin(Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-neutral-300 text-sm font-mono"
              />
              <span className="text-neutral-400">–</span>
              <input
                type="number"
                min={mMin}
                max={bitWidth}
                value={mMax}
                onChange={(e) => setMMax(Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-neutral-300 text-sm font-mono"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-neutral-700 mb-1">Min PSNR (dB)</label>
            <input
              type="number"
              min={0}
              max={120}
              step={1}
              value={psnrThr}
              onChange={(e) => setPsnrThr(Number(e.target.value))}
              className="w-full px-2.5 py-1.5 rounded border border-neutral-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-neutral-700 mb-1">Min SSIM</label>
            <input
              type="number"
              min={0}
              max={1}
              step={0.01}
              value={ssimThr}
              onChange={(e) => setSsimThr(Number(e.target.value))}
              className="w-full px-2.5 py-1.5 rounded border border-neutral-300 text-sm font-mono"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-neutral-200">
          <div className="text-xs font-mono text-neutral-500">
            Active Image: {activeSource.displayName} · {bitWidth}-bit · {normMode}
          </div>
          <div className="flex items-center gap-4">
            {loading && <LoadingSpinner label="Running sweep…" />}
            <button
              onClick={handleRun}
              disabled={loading}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-950 text-white text-sm font-medium hover:bg-neutral-800 disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              Run Optimization Sweep
            </button>
          </div>
        </div>
      </div>

      {optResult && (
        <div className="space-y-8">
          {/* Best Config Callout */}
          <div className="surface-card p-5 border-l-4 border-l-blue-700 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
            <div className="space-y-1.5 max-w-3xl">
              <div className="inline-flex items-center gap-1.5 font-mono text-xs text-blue-700 uppercase tracking-wider">
                <Award className="w-4 h-4" />
                Selected Optimal Configuration
              </div>
              <div className="text-xl font-semibold text-neutral-950">
                {optResult.best_configuration.method_label} — m = {optResult.best_configuration.m}
              </div>
              <p className="text-sm text-neutral-600">{optResult.best_configuration.selection_reason}</p>
              <p className="text-[11px] font-mono text-neutral-500">
                Tie-break: {optResult.tie_break_rule}
              </p>
            </div>
            <div className="grid grid-cols-3 gap-3 text-center font-mono text-xs shrink-0">
              <div className="px-4 py-2.5 rounded bg-neutral-50 border border-neutral-200">
                <div className="text-[10px] text-neutral-500">PSNR</div>
                <div className="text-sm font-semibold text-neutral-950">
                  {optResult.best_configuration.is_lossless ? '∞' : `${optResult.best_configuration.psnr_db?.toFixed(2)} dB`}
                </div>
              </div>
              <div className="px-4 py-2.5 rounded bg-neutral-50 border border-neutral-200">
                <div className="text-[10px] text-neutral-500">SSIM</div>
                <div className="text-sm font-semibold text-neutral-950">{optResult.best_configuration.ssim.toFixed(4)}</div>
              </div>
              <div className="px-4 py-2.5 rounded bg-neutral-50 border border-neutral-200">
                <div className="text-[10px] text-neutral-500">Cost Proxy</div>
                <div className="text-sm font-semibold text-neutral-950">{optResult.best_configuration.complexity_proxy}</div>
              </div>
            </div>
          </div>

          {/* Disclaimer */}
          <div className="flex items-start gap-2.5 p-3 rounded-md bg-neutral-50 border border-neutral-200 text-xs text-neutral-600">
            <Info className="w-4 h-4 shrink-0 text-neutral-500 mt-0.5" />
            <span>{optResult.cost_disclaimer} Lossless (MSE=0) points are plotted at y = {losslessPlotY} dB for visual clarity only.</span>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="surface-card p-5 space-y-2">
              <div className="text-sm font-semibold text-neutral-950">Arithmetic MAE vs. Truncation Parameter m</div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={lineData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                    <XAxis dataKey="m" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Line type="monotone" dataKey="ones_mae" name="One's CPL" stroke="#b91c1c" strokeDasharray="4 4" dot={false} />
                    <Line type="monotone" dataKey="tcn_mae" name="TCN" stroke="#d97706" strokeWidth={2} />
                    <Line type="monotone" dataKey="ctcn_mae" name="CTCN" stroke="#1d4ed8" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="surface-card p-5 space-y-2">
              <div className="text-sm font-semibold text-neutral-950">Quality (PSNR dB) vs. Complexity Proxy</div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                    <XAxis type="number" dataKey="x" name="Complexity Proxy" tick={{ fontSize: 11 }} />
                    <YAxis type="number" dataKey="y" name="PSNR (dB)" tick={{ fontSize: 11 }} />
                    <ZAxis range={[60, 60]} />
                    <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Scatter name="One's CPL" data={scatterFor('ones_cpl')} fill="#b91c1c" />
                    <Scatter name="TCN" data={scatterFor('tcn')} fill="#d97706" />
                    <Scatter name="CTCN" data={scatterFor('ctcn')} fill="#1d4ed8" />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Results Table */}
          <div className="surface-card overflow-hidden">
            <div className="px-5 py-3 border-b border-neutral-200 bg-neutral-50 flex items-center justify-between text-xs font-mono text-neutral-600">
              <span className="font-sans text-sm font-semibold text-neutral-950">Full Sweep Matrix ({optResult.records.length} configurations)</span>
              <span>{optResult.processing_time_ms} ms</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-mono text-left">
                <thead className="border-b border-neutral-200 text-neutral-500 bg-white">
                  <tr>
                    <th className="px-4 py-2">Method</th>
                    <th className="px-3 py-2">m</th>
                    <th className="px-3 py-2">Arith MAE</th>
                    <th className="px-3 py-2">PSNR</th>
                    <th className="px-3 py-2">SSIM</th>
                    <th className="px-3 py-2">Max Diff</th>
                    <th className="px-3 py-2">Proxy</th>
                    <th className="px-3 py-2">Pareto</th>
                    <th className="px-3 py-2">Valid</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-neutral-200">
                  {optResult.records.map((r) => {
                    const isBest =
                      r.method === optResult.best_configuration.method &&
                      r.m === optResult.best_configuration.m;
                    return (
                      <tr key={`${r.method}_${r.m}`} className={isBest ? 'bg-blue-50/60' : 'hover:bg-neutral-50'}>
                        <td className="px-4 py-2 font-sans font-medium text-neutral-950">{r.method_label}</td>
                        <td className="px-3 py-2">{r.m}</td>
                        <td className="px-3 py-2">{r.arith_mae.toFixed(4)}</td>
                        <td className="px-3 py-2 font-semibold">{r.psnr_display}</td>
                        <td className="px-3 py-2">{r.ssim.toFixed(4)}</td>
                        <td className="px-3 py-2">{r.max_pixel_diff}</td>
                        <td className="px-3 py-2">{r.complexity_proxy}</td>
                        <td className="px-3 py-2">{r.is_pareto_optimal ? 'YES' : '—'}</td>
                        <td className="px-3 py-2">{r.meets_constraints ? 'PASS' : 'NO'}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
