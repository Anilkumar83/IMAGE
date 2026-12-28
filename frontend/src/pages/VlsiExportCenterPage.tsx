import React, { useState } from 'react';
import { Download, FileArchive, ShieldCheck, Lock, ChevronDown, ChevronUp } from 'lucide-react';
import { ErrorBanner, LoadingSpinner, SectionHeader, ValidationBadge } from '../components/ui';
import { formatBytes, generateExport, getExportFileUrl, getExportZipUrl } from '../services/api';
import type { ActiveSource, ExportMode, ExportRecord, MethodKey } from '../types/api';

const MODE_INFO: { key: ExportMode; title: string; count: string; desc: string }[] = [
  {
    key: 'arithmetic',
    title: 'Arithmetic Dataset (Mode A)',
    count: '6 files',
    desc: 'Standalone negation vectors, intermediates, signed two’s-complement HEX, config, and manifest.',
  },
  {
    key: 'full_image',
    title: 'Full-Image Dataset (Mode B)',
    count: '6 files',
    desc: '8-bit grayscale pixels, interleaved 11-bit Gx/Gy, raw 12-bit magnitudes, image config, and manifest.',
  },
  {
    key: 'combined',
    title: 'Combined Package (All 10)',
    count: '10 files + README',
    desc: 'Complete handoff ZIP containing all ten required VLSI reference files with SHA-256 verification.',
  },
];

export function VlsiExportCenterPage({
  activeSource,
  defaultMethod,
  defaultM,
  defaultBitWidth,
  defaultMaxDim,
  defaultBorderPolicy,
}: {
  activeSource: ActiveSource;
  defaultMethod: MethodKey;
  defaultM: number;
  defaultBitWidth: number;
  defaultMaxDim: number;
  defaultBorderPolicy: string;
}) {
  const [mode, setMode] = useState<ExportMode>('combined');
  const [method, setMethod] = useState<MethodKey>(defaultMethod);
  const [paramM, setParamM] = useState<number>(defaultM);
  const [bitWidth, setBitWidth] = useState<number>(defaultBitWidth);
  const [maxDim, setMaxDim] = useState<number>(defaultMaxDim);
  const [borderPolicy, setBorderPolicy] = useState<string>(defaultBorderPolicy);
  const [randomCount, setRandomCount] = useState<number>(256);
  const [randomSeed, setRandomSeed] = useState<number>(42);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exportRec, setExportRec] = useState<ExportRecord | null>(null);
  const [showInspector, setShowInspector] = useState<'none' | 'manifest' | 'validation'>('none');

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const rec = await generateExport(mode, {
        image_id: activeSource.kind === 'upload' ? activeSource.imageId : undefined,
        sample_name: activeSource.kind === 'sample' ? activeSource.sampleName : undefined,
        method,
        parameter_m: paramM,
        bit_width: bitWidth,
        max_dim: maxDim,
        border_policy: borderPolicy,
        random_count: randomCount,
        random_seed: randomSeed,
      });
      setExportRec(rec);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export generation failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <SectionHeader
        eyebrow="Flagship Deliverable"
        title="VLSI Export Center"
        description="Generate, automatically validate, inspect, and download the ten verified reference files packaged for external Vivado workflows. Downloads are strictly gated on passing mandatory validation."
      />

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      {/* Steps 1–3 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 surface-card p-5 space-y-4">
          <div className="text-xs font-mono uppercase tracking-wider text-neutral-500">
            Step 1 — Select Dataset Mode
          </div>
          <div className="space-y-2.5">
            {MODE_INFO.map((item) => (
              <button
                key={item.key}
                onClick={() => setMode(item.key)}
                className={`w-full text-left p-3.5 rounded-md border transition-colors ${
                  mode === item.key
                    ? 'border-neutral-950 bg-neutral-950 text-white'
                    : 'border-neutral-200 bg-white hover:border-neutral-400 text-neutral-900'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold">{item.title}</span>
                  <span className={`font-mono text-[11px] ${mode === item.key ? 'text-blue-300' : 'text-blue-700'}`}>
                    {item.count}
                  </span>
                </div>
                <p className={`text-xs mt-1 leading-relaxed ${mode === item.key ? 'text-neutral-300' : 'text-neutral-600'}`}>
                  {item.desc}
                </p>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 surface-card p-5 flex flex-col justify-between gap-5">
          <div className="space-y-4">
            <div className="text-xs font-mono uppercase tracking-wider text-neutral-500">
              Steps 2 &amp; 3 — Architecture &amp; Data Format Configuration
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {(
                [
                  ['exact', 'Exact'],
                  ['ones_cpl', "One's CPL"],
                  ['tcn', 'TCN'],
                  ['ctcn', 'CTCN'],
                ] as [MethodKey, string][]
              ).map(([k, label]) => (
                <button
                  key={k}
                  onClick={() => setMethod(k)}
                  className={`px-3 py-2 rounded-md border text-sm font-medium transition-colors ${
                    method === k
                      ? 'border-blue-700 bg-blue-50 text-blue-900'
                      : 'border-neutral-200 bg-white text-neutral-700 hover:bg-neutral-50'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Arithmetic Width (W)</label>
                <select
                  value={bitWidth}
                  onChange={(e) => {
                    const w = Number(e.target.value);
                    setBitWidth(w);
                    if (paramM > w) setParamM(w);
                  }}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm font-mono bg-white"
                >
                  <option value={11}>11-bit (Sobel)</option>
                  <option value={12}>12-bit</option>
                  <option value={16}>16-bit</option>
                  <option value={32}>32-bit (Standalone)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Parameter m</label>
                <input
                  type="number"
                  min={0}
                  max={bitWidth}
                  disabled={method === 'exact' || method === 'ones_cpl'}
                  value={method === 'exact' || method === 'ones_cpl' ? 0 : paramM}
                  onChange={(e) => setParamM(Number(e.target.value))}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm font-mono disabled:bg-neutral-100"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Border Policy</label>
                <select
                  value={borderPolicy}
                  onChange={(e) => setBorderPolicy(e.target.value)}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="reflect">reflect</option>
                  <option value="constant">constant</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Image Max Dim (px)</label>
                <select
                  value={maxDim}
                  onChange={(e) => setMaxDim(Number(e.target.value))}
                  disabled={mode === 'arithmetic'}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm font-mono bg-white disabled:bg-neutral-100"
                >
                  <option value={128}>128 px</option>
                  <option value={256}>256 px</option>
                  <option value={400}>400 px</option>
                  <option value={512}>512 px</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Random Vectors</label>
                <input
                  type="number"
                  min={16}
                  max={4096}
                  disabled={mode === 'full_image'}
                  value={randomCount}
                  onChange={(e) => setRandomCount(Number(e.target.value))}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm font-mono disabled:bg-neutral-100"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Random Seed</label>
                <input
                  type="number"
                  min={0}
                  value={randomSeed}
                  onChange={(e) => setRandomSeed(Number(e.target.value))}
                  className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm font-mono"
                />
              </div>
            </div>

            <div className="rounded-md bg-neutral-50 border border-neutral-200 px-3.5 py-2.5 text-xs font-mono text-neutral-600 grid grid-cols-1 sm:grid-cols-2 gap-1">
              <span>Encoding: uppercase fixed-width HEX</span>
              <span>Gx/Gy: interleaved 2 lines/px (11-bit s)</span>
              <span>Magnitude: raw 12-bit unsigned [0..2040]</span>
              <span>Source: {mode === 'arithmetic' ? 'Standalone generator' : activeSource.displayName}</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-neutral-200">
            <div>{loading && <LoadingSpinner label="Generating, validating & packaging ZIP…" />}</div>
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-950 text-white text-sm font-medium hover:bg-neutral-800 disabled:opacity-50"
            >
              <ShieldCheck className="w-4 h-4" />
              Step 4 — Generate &amp; Validate Package
            </button>
          </div>
        </div>
      </div>

      {/* Steps 5–6: Validation & Download */}
      {exportRec && (
        <div className="space-y-6">
          <div className="surface-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2.5">
                <span className="font-mono text-xs text-neutral-500">{exportRec.export_id}</span>
                <ValidationBadge status={exportRec.status} />
              </div>
              <div className="text-sm font-semibold text-neutral-950">
                {exportRec.validation.summary.passed_count} passed · {exportRec.validation.summary.warning_count} warnings ·{' '}
                {exportRec.validation.summary.failed_count} failed across {exportRec.files_summary.length} output files
              </div>
              <p className="text-xs text-neutral-500">
                Archive includes requested files, <code>validation_report.json</code>, and <code>README_VLSI_PACKAGE.md</code>.
              </p>
            </div>

            {exportRec.can_download && exportRec.zip_filename ? (
              <a
                href={getExportZipUrl(exportRec.export_id)}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-blue-700 text-white text-sm font-medium hover:bg-blue-800 shrink-0"
              >
                <FileArchive className="w-4 h-4" />
                Download ZIP ({formatBytes(exportRec.zip_size_bytes)})
              </a>
            ) : (
              <button
                disabled
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-200 text-neutral-500 text-sm font-medium cursor-not-allowed shrink-0"
              >
                <Lock className="w-4 h-4" />
                Blocked (Validation Failed)
              </button>
            )}
          </div>

          {/* File-level table */}
          <div className="surface-card overflow-hidden">
            <div className="px-5 py-3 border-b border-neutral-200 bg-neutral-50 text-sm font-semibold text-neutral-950">
              Step 5 &amp; 6 — File Verification &amp; Individual Downloads
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-neutral-200 text-neutral-500 font-mono bg-white">
                  <tr>
                    <th className="px-4 py-2.5">Filename</th>
                    <th className="px-3 py-2.5">Format</th>
                    <th className="px-3 py-2.5">Records</th>
                    <th className="px-3 py-2.5">Size</th>
                    <th className="px-3 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Download</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-neutral-200">
                  {exportRec.files_summary.map((f) => (
                    <tr key={f.filename} className="hover:bg-neutral-50">
                      <td className="px-4 py-2.5">
                        <div className="font-mono font-medium text-neutral-950">{f.filename}</div>
                        <div className="text-[11px] text-neutral-500">{f.description}</div>
                      </td>
                      <td className="px-3 py-2.5 font-mono">{f.format}</td>
                      <td className="px-3 py-2.5 font-mono">{f.record_count.toLocaleString()}</td>
                      <td className="px-3 py-2.5 font-mono">{formatBytes(f.size_bytes)}</td>
                      <td className="px-3 py-2.5">
                        <ValidationBadge status={f.validation_status} />
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        {exportRec.can_download ? (
                          <a
                            href={getExportFileUrl(exportRec.export_id, f.filename)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-neutral-300 bg-white text-neutral-800 hover:bg-neutral-100 font-medium"
                          >
                            <Download className="w-3.5 h-3.5" />
                            File
                          </a>
                        ) : (
                          <span className="text-neutral-400 font-mono">Locked</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Expandable Inspectors */}
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setShowInspector((v) => (v === 'manifest' ? 'none' : 'manifest'))}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-mono rounded-md border border-neutral-300 bg-white hover:bg-neutral-50"
            >
              {showInspector === 'manifest' ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              Inspect manifest.json
            </button>
            <button
              onClick={() => setShowInspector((v) => (v === 'validation' ? 'none' : 'validation'))}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-mono rounded-md border border-neutral-300 bg-white hover:bg-neutral-50"
            >
              {showInspector === 'validation' ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              Inspect validation_report.json
            </button>
          </div>

          {showInspector !== 'none' && (
            <pre className="eq-block max-h-96 text-[11px] leading-relaxed">
              {JSON.stringify(showInspector === 'manifest' ? exportRec.manifest : exportRec.validation, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
