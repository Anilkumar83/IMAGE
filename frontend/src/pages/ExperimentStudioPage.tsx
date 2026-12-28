import React, { useCallback, useEffect, useState } from 'react';
import { UploadCloud, Play, ArrowRight, CheckCircle2, FileCode2, Sliders } from 'lucide-react';
import { ErrorBanner, LoadingSpinner, MetricCard, SectionHeader } from '../components/ui';
import { fetchSamples, runComparison, uploadImage } from '../services/api';
import type { ActiveSource, ExperimentResult, MethodKey, PageKey, SampleImage } from '../types/api';

export function ExperimentStudioPage({
  activeSource,
  setActiveSource,
  result,
  setResult,
  mTcn,
  setMTcn,
  mCtcn,
  setMCtcn,
  bitWidth,
  setBitWidth,
  maxDim,
  setMaxDim,
  borderPolicy,
  setBorderPolicy,
  normMode,
  setNormMode,
  selectedMethod,
  setSelectedMethod,
  onNavigate,
}: {
  activeSource: ActiveSource;
  setActiveSource: (s: ActiveSource) => void;
  result: ExperimentResult | null;
  setResult: (r: ExperimentResult) => void;
  mTcn: number;
  setMTcn: (v: number) => void;
  mCtcn: number;
  setMCtcn: (v: number) => void;
  bitWidth: number;
  setBitWidth: (v: number) => void;
  maxDim: number;
  setMaxDim: (v: number) => void;
  borderPolicy: string;
  setBorderPolicy: (v: string) => void;
  normMode: string;
  setNormMode: (v: string) => void;
  selectedMethod: MethodKey;
  setSelectedMethod: (v: MethodKey) => void;
  onNavigate: (p: PageKey) => void;
}) {
  const [samples, setSamples] = useState<SampleImage[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wipePos, setWipePos] = useState(50);
  const [compareRight, setCompareRight] = useState<'ones_cpl' | 'tcn' | 'ctcn'>('tcn');

  useEffect(() => {
    fetchSamples().then(setSamples).catch(() => {});
  }, []);

  const executeRun = useCallback(
    async (srcOverride?: ActiveSource) => {
      const src = srcOverride || activeSource;
      setLoading(true);
      setError(null);
      try {
        const res = await runComparison({
          image_id: src.kind === 'upload' ? src.imageId : undefined,
          sample_name: src.kind === 'sample' ? src.sampleName : undefined,
          method: selectedMethod,
          m_tcn: mTcn,
          m_ctcn: mCtcn,
          bit_width: bitWidth,
          max_dim: maxDim,
          border_policy: borderPolicy,
          norm_mode: normMode,
        });
        setResult(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Experiment failed.');
      } finally {
        setLoading(false);
      }
    },
    [activeSource, bitWidth, borderPolicy, mCtcn, mTcn, maxDim, normMode, selectedMethod, setResult]
  );

  // Auto-run once on initial visit if no result yet
  useEffect(() => {
    if (!result && !loading) {
      executeRun();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFile = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const meta = await uploadImage(file);
      const next: ActiveSource = {
        kind: 'upload',
        imageId: meta.image_id,
        displayName: `${meta.safe_name} (${meta.original_width}×${meta.original_height})`,
      };
      setActiveSource(next);
      await executeRun(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Image upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f) handleFile(f);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <SectionHeader
          eyebrow="Interactive Laboratory"
          title="Experiment Studio"
          description="Upload an image or choose a benchmark sample, configure arithmetic precision and negation parameters, and execute all four architectures on identical Sobel gradients."
        />
        {result && (
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => onNavigate('results')}
              className="px-3.5 py-2 text-xs font-medium rounded-md border border-neutral-300 hover:bg-neutral-50 inline-flex items-center gap-1.5"
            >
              Metrics Dashboard
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigate('export')}
              className="px-3.5 py-2 text-xs font-medium rounded-md bg-blue-700 text-white hover:bg-blue-800 inline-flex items-center gap-1.5"
            >
              <FileCode2 className="w-3.5 h-3.5" />
              Export 10 Files
            </button>
          </div>
        )}
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      {/* Controls Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input image panel */}
        <div className="lg:col-span-5 surface-card p-5 space-y-4">
          <div className="text-xs font-mono uppercase tracking-wider text-neutral-500">1. Image Input</div>
          <label
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            className={`flex flex-col items-center justify-center p-6 rounded-lg border-2 border-dashed cursor-pointer transition-colors text-center ${
              dragOver ? 'border-blue-600 bg-blue-50/50' : 'border-neutral-300 hover:border-neutral-400 bg-neutral-50'
            }`}
          >
            <UploadCloud className="w-7 h-7 text-neutral-500 mb-2" />
            <span className="text-sm font-medium text-neutral-900">
              {uploading ? 'Validating & uploading…' : 'Drop image here or click to browse'}
            </span>
            <span className="text-xs text-neutral-500 mt-1">PNG, JPG, BMP, TIFF · Max 20 MB · Validated by content</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.bmp,.tif,.tiff"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </label>

          <div className="space-y-1.5">
            <label className="text-xs font-medium text-neutral-700">Or select a built-in benchmark sample</label>
            <select
              value={activeSource.kind === 'sample' ? activeSource.sampleName || 'benchmark_house.png' : ''}
              onChange={(e) => {
                if (!e.target.value) return;
                const next: ActiveSource = {
                  kind: 'sample',
                  sampleName: e.target.value,
                  displayName: e.target.value,
                };
                setActiveSource(next);
                executeRun(next);
              }}
              className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-700"
            >
              <option value="" disabled>
                Custom upload active
              </option>
              {samples.map((s) => (
                <option key={s.sample_name} value={s.sample_name}>
                  {s.sample_name} ({s.width}×{s.height})
                </option>
              ))}
            </select>
          </div>

          <div className="text-xs font-mono text-neutral-600 bg-neutral-50 border border-neutral-200 rounded px-3 py-2 truncate">
            Active: {activeSource.displayName}
          </div>
        </div>

        {/* Configuration panel */}
        <div className="lg:col-span-7 surface-card p-5 flex flex-col justify-between gap-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="text-xs font-mono uppercase tracking-wider text-neutral-500">
                2. Architecture &amp; Precision Parameters
              </div>
              <span className="inline-flex items-center gap-1 text-[11px] font-mono text-neutral-500">
                <Sliders className="w-3.5 h-3.5" />
                Signed 2&apos;s Complement
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Primary Focus Method</label>
                <select
                  value={selectedMethod}
                  onChange={(e) => setSelectedMethod(e.target.value as MethodKey)}
                  className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="exact">Exact Two&apos;s Complement</option>
                  <option value="ones_cpl">One&apos;s Complement</option>
                  <option value="tcn">TCN (m={mTcn})</option>
                  <option value="ctcn">CTCN (m={mCtcn})</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Max Dimension (px)</label>
                <select
                  value={maxDim}
                  onChange={(e) => setMaxDim(Number(e.target.value))}
                  className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm"
                >
                  <option value={256}>256 px</option>
                  <option value={400}>400 px (default)</option>
                  <option value={512}>512 px</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Border Policy</label>
                <select
                  value={borderPolicy}
                  onChange={(e) => setBorderPolicy(e.target.value)}
                  className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="reflect">reflect (default)</option>
                  <option value="constant">constant (zero-pad)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Display Normalization</label>
                <select
                  value={normMode}
                  onChange={(e) => setNormMode(e.target.value)}
                  className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="normalize">Shared global max</option>
                  <option value="clip">Clip [0..255]</option>
                  <option value="shift8">Shift &gt;&gt; 3 (÷8)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-neutral-700 mb-1">Arithmetic Width (W)</label>
                <select
                  value={bitWidth}
                  onChange={(e) => {
                    const w = Number(e.target.value);
                    setBitWidth(w);
                    if (mTcn > w) setMTcn(w);
                    if (mCtcn > w) setMCtcn(w);
                  }}
                  className="w-full rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm font-mono"
                >
                  <option value={11}>11-bit (Sobel standard)</option>
                  <option value={12}>12-bit</option>
                  <option value={16}>16-bit</option>
                </select>
              </div>
              <div className="flex flex-col justify-end">
                <div className="text-[11px] font-mono text-neutral-500 mb-1">Range</div>
                <div className="px-3 py-2 rounded-md border border-neutral-200 bg-neutral-50 text-xs font-mono text-neutral-700">
                  [−{1 << (bitWidth - 1)}, +{(1 << (bitWidth - 1)) - 1}]
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 pt-1">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium text-neutral-700">TCN Parameter m</span>
                  <span className="font-mono font-semibold text-blue-700">m = {mTcn}</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={bitWidth}
                  value={mTcn}
                  onChange={(e) => setMTcn(Number(e.target.value))}
                  className="w-full accent-blue-700"
                />
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium text-neutral-700">CTCN Parameter m</span>
                  <span className="font-mono font-semibold text-blue-700">m = {mCtcn}</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={bitWidth}
                  value={mCtcn}
                  onChange={(e) => setMCtcn(Number(e.target.value))}
                  className="w-full accent-blue-700"
                />
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-neutral-200">
            <div>{loading ? <LoadingSpinner label="Executing all 4 negation pipelines…" /> : result && (
              <span className="inline-flex items-center gap-1.5 text-xs font-mono text-emerald-800">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Completed in {result.processing_time_ms} ms · ID: {result.experiment_id}
              </span>
            )}</div>
            <button
              onClick={() => executeRun()}
              disabled={loading || uploading}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-950 text-white text-sm font-medium hover:bg-neutral-800 disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              Run Experiment
            </button>
          </div>
        </div>
      </div>

      {/* Results Display */}
      {result && (
        <div className="space-y-8">
          {/* Quick Metrics Bar */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              label="Processed Dimensions"
              value={`${result.image_info.processed_width}×${result.image_info.processed_height}`}
              sublabel={result.image_info.was_resized ? `Resized from ${result.image_info.original_width}×${result.image_info.original_height} (${result.image_info.resample_method})` : 'Native resolution (no resize)'}
            />
            <MetricCard
              label="Sobel Gx Range"
              value={`[${result.sobel_info.statistics.gx_min}, ${result.sobel_info.statistics.gx_max}]`}
              sublabel={`${result.sobel_info.statistics.negative_gx_count.toLocaleString()} negative gradients`}
              badge={result.sobel_info.range_verification.within_signed_width ? <span className="text-[11px] font-mono text-emerald-700">11-bit OK</span> : undefined}
            />
            <MetricCard
              label="Sobel Gy Range"
              value={`[${result.sobel_info.statistics.gy_min}, ${result.sobel_info.statistics.gy_max}]`}
              sublabel={`${result.sobel_info.statistics.negative_gy_count.toLocaleString()} negative gradients`}
            />
            <MetricCard
              label="Shared Global Max"
              value={String(result.configuration.shared_global_max)}
              sublabel={`Normalization: ${result.configuration.norm_mode}`}
            />
          </div>

          {/* Interactive Wipe Comparison Slider (MVP WOW feature) */}
          <div className="surface-card p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-semibold text-neutral-950">Interactive Exact vs. Approximate Wipe Compare</h3>
                <p className="text-xs text-neutral-500">Drag the slider to visually inspect pixel-level edge differences against Exact Two&apos;s Complement.</p>
              </div>
              <div className="flex items-center gap-1.5">
                {(['ones_cpl', 'tcn', 'ctcn'] as const).map((k) => (
                  <button
                    key={k}
                    onClick={() => setCompareRight(k)}
                    className={`px-3 py-1 text-xs font-mono rounded border transition-colors ${
                      compareRight === k ? 'bg-neutral-950 text-white border-neutral-950' : 'bg-white text-neutral-700 border-neutral-300 hover:bg-neutral-50'
                    }`}
                  >
                    {k === 'ones_cpl' ? "One's" : k === 'tcn' ? `TCN(m=${mTcn})` : `CTCN(m=${mCtcn})`}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
              <div className="lg:col-span-7 relative select-none overflow-hidden rounded-md border border-neutral-200 bg-neutral-950 aspect-[4/3] max-h-[420px] w-full flex items-center justify-center">
                <img
                  src={result.images[compareRight]}
                  alt={compareRight}
                  className="absolute inset-0 w-full h-full object-contain"
                />
                <div
                  className="absolute inset-0 overflow-hidden"
                  style={{ clipPath: `inset(0 ${100 - wipePos}% 0 0)` }}
                >
                  <img
                    src={result.images.exact}
                    alt="Exact reference"
                    className="w-full h-full object-contain"
                  />
                </div>
                <div
                  className="absolute top-0 bottom-0 w-0.5 bg-blue-500 pointer-events-none"
                  style={{ left: `${wipePos}%` }}
                />
                <span className="absolute top-2 left-2 px-2 py-0.5 rounded bg-black/75 text-white font-mono text-[11px]">
                  Exact (Ref)
                </span>
                <span className="absolute top-2 right-2 px-2 py-0.5 rounded bg-blue-700/90 text-white font-mono text-[11px]">
                  {compareRight === 'ones_cpl' ? "One's Complement" : compareRight === 'tcn' ? `TCN (m=${mTcn})` : `CTCN (m=${mCtcn})`}
                </span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={wipePos}
                  onChange={(e) => setWipePos(Number(e.target.value))}
                  aria-label="Comparison wipe slider"
                  className="absolute bottom-3 left-4 right-4 accent-blue-600 cursor-ew-resize"
                />
              </div>

              <div className="lg:col-span-5 space-y-3">
                <div className="text-xs font-mono uppercase tracking-wider text-neutral-500">
                  Difference Heatmap (|{compareRight} − Exact|)
                </div>
                <div className="rounded-md border border-neutral-200 overflow-hidden bg-neutral-950 aspect-[4/3] max-h-[280px] flex items-center justify-center">
                  <img src={result.images.diff[compareRight]} alt="Difference heatmap" className="w-full h-full object-contain" />
                </div>
                {(() => {
                  const row = result.comparison_table.find((r) => r.method === compareRight);
                  return row ? (
                    <div className="grid grid-cols-3 gap-2 text-center font-mono text-xs">
                      <div className="p-2 rounded bg-neutral-50 border border-neutral-200">
                        <div className="text-[10px] text-neutral-500">PSNR</div>
                        <div className="font-semibold text-neutral-950">{row.psnr_display.replace(' (Lossless)', '')}</div>
                      </div>
                      <div className="p-2 rounded bg-neutral-50 border border-neutral-200">
                        <div className="text-[10px] text-neutral-500">SSIM</div>
                        <div className="font-semibold text-neutral-950">{row.ssim.toFixed(4)}</div>
                      </div>
                      <div className="p-2 rounded bg-neutral-50 border border-neutral-200">
                        <div className="text-[10px] text-neutral-500">Max Diff</div>
                        <div className="font-semibold text-neutral-950">{row.max_pixel_diff}</div>
                      </div>
                    </div>
                  ) : null;
                })()}
              </div>
            </div>
          </div>

          {/* Complete Visual Pipeline Gallery */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-neutral-950">Complete Pipeline &amp; Four Architecture Outputs</h3>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                { title: 'Original Input', tag: 'RGB', src: result.images.original },
                { title: 'Grayscale (8-bit)', tag: 'uint8', src: result.images.grayscale },
                { title: 'Sobel Gx', tag: 'signed 11-bit', src: result.images.gx },
                { title: 'Sobel Gy', tag: 'signed 11-bit', src: result.images.gy },
                { title: 'Exact Negation', tag: 'Reference', src: result.images.exact },
                { title: "One's Complement", tag: 'm=0', src: result.images.ones_cpl },
                { title: `TCN (m=${result.configuration.m_tcn})`, tag: 'Approx', src: result.images.tcn },
                { title: `CTCN (m=${result.configuration.m_ctcn})`, tag: 'Corrected', src: result.images.ctcn },
              ].map((img) => (
                <figure key={img.title} className="surface-card overflow-hidden">
                  <div className="px-3 py-2 border-b border-neutral-200 flex items-center justify-between gap-2 bg-neutral-50">
                    <figcaption className="text-xs font-medium text-neutral-900 truncate">{img.title}</figcaption>
                    <span className="font-mono text-[10px] text-neutral-500 shrink-0">{img.tag}</span>
                  </div>
                  <div className="bg-neutral-950 aspect-square max-h-60 flex items-center justify-center p-1">
                    <img src={img.src} alt={img.title} className="max-w-full max-h-full object-contain" />
                  </div>
                </figure>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
