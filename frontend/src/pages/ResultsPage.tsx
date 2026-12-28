import React from 'react';
import { Download, ArrowRight } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { MetricCard, SectionHeader } from '../components/ui';
import { downloadCsv } from '../services/api';
import type { ExperimentResult, PageKey } from '../types/api';

export function ResultsPage({
  result,
  onNavigate,
}: {
  result: ExperimentResult | null;
  onNavigate: (p: PageKey) => void;
}) {
  if (!result) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-24 text-center space-y-4">
        <h2 className="text-2xl font-semibold text-neutral-950">No Experiment Results Yet</h2>
        <p className="text-sm text-neutral-600">
          Run an image processing experiment in the Experiment Studio to populate live arithmetic error
          metrics, image quality comparisons, and interactive charts.
        </p>
        <button
          onClick={() => onNavigate('studio')}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-950 text-white text-sm font-medium hover:bg-neutral-800"
        >
          Go to Experiment Studio
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    );
  }

  const approxRows = result.comparison_table.filter((r) => r.method !== 'exact');
  const chartArith = approxRows.map((r) => ({
    name: r.method === 'ones_cpl' ? "One's" : r.method === 'tcn' ? `TCN(m=${r.parameter_m})` : `CTCN(m=${r.parameter_m})`,
    MAE: r.arith_mae,
    MRED: r.arith_mred,
  }));
  const chartImg = approxRows.map((r) => ({
    name: r.method === 'ones_cpl' ? "One's" : r.method === 'tcn' ? `TCN(m=${r.parameter_m})` : `CTCN(m=${r.parameter_m})`,
    RawMaxDiff: r.raw_mag_max_diff ?? 0,
    PixelMaxDiff: r.max_pixel_diff,
    SSIM: r.ssim,
  }));

  const exportCsv = () => {
    downloadCsv(
      `${result.experiment_id}_comparison.csv`,
      [
        'method',
        'parameter_m',
        'arith_mae',
        'arith_mse',
        'arith_mred',
        'arith_error_rate',
        'arith_max_error',
        'raw_mag_mae',
        'raw_mag_max_diff',
        'mae_img',
        'mse_img',
        'psnr_display',
        'ssim',
        'max_pixel_diff',
        'edge_f1',
      ],
      result.comparison_table.map((r) => [
        r.method,
        r.parameter_m,
        r.arith_mae,
        r.arith_mse,
        r.arith_mred,
        r.arith_error_rate,
        r.arith_max_error,
        r.raw_mag_mae,
        r.raw_mag_max_diff,
        r.mae_img,
        r.mse_img,
        r.is_lossless ? 'inf' : r.psnr_db,
        r.ssim,
        r.max_pixel_diff,
        r.edge_f1,
      ])
    );
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <SectionHeader
          eyebrow={`Experiment ${result.experiment_id}`}
          title="Results & Architecture Comparison"
          description="Live comparison generated exclusively by the Python scientific engine. Arithmetic error (negative gradients) and image-level quality (shared normalization) are reported separately."
        />
        <button
          onClick={exportCsv}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-md border border-neutral-300 bg-white text-sm font-medium hover:bg-neutral-50 shrink-0"
        >
          <Download className="w-4 h-4" />
          Download CSV
        </button>
      </div>

      {/* 4 Architecture Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {result.comparison_table.map((row) => (
          <MetricCard
            key={row.method}
            label={`${row.method.toUpperCase()} (m=${row.parameter_m})`}
            value={row.is_lossless ? '∞ dB' : `${row.psnr_db?.toFixed(2)} dB`}
            sublabel={`SSIM ${row.ssim.toFixed(4)} · Arith MAE ${row.arith_mae.toFixed(4)}`}
            badge={
              row.is_lossless ? (
                <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">
                  LOSSLESS
                </span>
              ) : undefined
            }
          />
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="surface-card p-5 space-y-3">
          <div className="text-sm font-semibold text-neutral-950">Arithmetic Error on Negative Gradients</div>
          <p className="text-xs text-neutral-500">Lower is closer to exact W-bit two&apos;s-complement negation.</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartArith}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="MAE" fill="#171717" radius={[3, 3, 0, 0]} />
                <Bar dataKey="MRED" fill="#1d4ed8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-card p-5 space-y-3">
          <div className="text-sm font-semibold text-neutral-950">Raw Magnitude Diff vs. Display Pixel Diff</div>
          <p className="text-xs text-neutral-500">
            Shows how shared normalization (global_max = {result.configuration.shared_global_max}) scales raw errors into 8-bit display pixels.
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartImg}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="RawMaxDiff" name="Raw Mag Max Diff" fill="#171717" radius={[3, 3, 0, 0]} />
                <Bar dataKey="PixelMaxDiff" name="8-bit Display Max Diff" fill="#b45309" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Full Comparison Table */}
      <div className="surface-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-neutral-200 bg-neutral-50 flex items-center justify-between">
          <span className="text-sm font-semibold text-neutral-950">Detailed Comparison Table</span>
          <span className="font-mono text-xs text-neutral-500">
            {result.image_info.processed_width}×{result.image_info.processed_height} · {result.configuration.bit_width}-bit · {result.configuration.border_policy}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono text-left">
            <thead className="border-b border-neutral-200 text-neutral-500 bg-white">
              <tr>
                <th className="px-4 py-2.5">Method</th>
                <th className="px-3 py-2.5">m</th>
                <th className="px-3 py-2.5">Arith MAE</th>
                <th className="px-3 py-2.5">Arith MRED</th>
                <th className="px-3 py-2.5">Err Rate</th>
                <th className="px-3 py-2.5">Raw Max Diff</th>
                <th className="px-3 py-2.5">Img MSE</th>
                <th className="px-3 py-2.5">PSNR</th>
                <th className="px-3 py-2.5">SSIM</th>
                <th className="px-3 py-2.5">Edge F1</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-200">
              {result.comparison_table.map((r) => (
                <tr key={r.method} className="hover:bg-neutral-50">
                  <td className="px-4 py-2.5 font-sans font-medium text-neutral-950">{r.method_label}</td>
                  <td className="px-3 py-2.5">{r.parameter_m}</td>
                  <td className="px-3 py-2.5">{r.arith_mae.toFixed(4)}</td>
                  <td className="px-3 py-2.5">{r.arith_mred.toFixed(4)}</td>
                  <td className="px-3 py-2.5">{(r.arith_error_rate * 100).toFixed(2)}%</td>
                  <td className="px-3 py-2.5">{r.raw_mag_max_diff ?? 0}</td>
                  <td className="px-3 py-2.5">{r.mse_img.toFixed(4)}</td>
                  <td className="px-3 py-2.5 font-semibold text-neutral-950">{r.psnr_display}</td>
                  <td className="px-3 py-2.5">{r.ssim.toFixed(4)}</td>
                  <td className="px-3 py-2.5">{r.edge_f1.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Metadata footer */}
      <div className="surface-card p-5 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono text-neutral-600">
        <div>
          <span className="text-neutral-400 block mb-0.5">Image SHA-256</span>
          <span className="text-neutral-900 break-all">{result.image_info.sha256.slice(0, 28)}…</span>
        </div>
        <div>
          <span className="text-neutral-400 block mb-0.5">Timestamp (UTC)</span>
          <span className="text-neutral-900">{result.timestamp_utc}</span>
        </div>
        <div>
          <span className="text-neutral-400 block mb-0.5">Software Version / Time</span>
          <span className="text-neutral-900">{result.software_version} · {result.processing_time_ms} ms</span>
        </div>
      </div>
    </div>
  );
}
