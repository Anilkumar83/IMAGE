import type {
  ExperimentResult,
  ExportMode,
  ExportRecord,
  MethodKey,
  OptimizationResult,
  SampleImage,
} from '../types/api';

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json();
  if (!res.ok || data.status === 'error') {
    throw new Error(data.message || `Request failed (${res.status})`);
  }
  return data as T;
}

export async function fetchSamples(): Promise<SampleImage[]> {
  const res = await fetch('/api/samples');
  const data = await parseJson<{ samples: SampleImage[] }>(res);
  return data.samples;
}

export async function uploadImage(file: File): Promise<{ image_id: string; safe_name: string; original_width: number; original_height: number }> {
  const fd = new FormData();
  fd.append('image_file', file);
  const res = await fetch('/api/image/upload', { method: 'POST', body: fd });
  const data = await parseJson<{ image: { image_id: string; safe_name: string; original_width: number; original_height: number } }>(res);
  return data.image;
}

export async function runComparison(params: {
  image_id?: string;
  sample_name?: string;
  method: MethodKey;
  m_tcn: number;
  m_ctcn: number;
  bit_width: number;
  max_dim: number;
  border_policy: string;
  norm_mode: string;
}): Promise<ExperimentResult> {
  const res = await fetch('/api/experiment/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  return parseJson<ExperimentResult>(res);
}

export async function runOptimization(params: {
  image_id?: string;
  sample_name?: string;
  methods: MethodKey[];
  m_min: number;
  m_max: number;
  bit_width: number;
  max_dim: number;
  border_policy: string;
  norm_mode: string;
  psnr_threshold: number;
  ssim_threshold: number;
}): Promise<OptimizationResult> {
  const res = await fetch('/api/optimization/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  return parseJson<OptimizationResult>(res);
}

export async function generateExport(
  mode: ExportMode,
  params: {
    image_id?: string;
    sample_name?: string;
    method: MethodKey;
    parameter_m: number;
    bit_width: number;
    max_dim: number;
    border_policy: string;
    random_count: number;
    random_seed: number;
  }
): Promise<ExportRecord> {
  const endpoint =
    mode === 'arithmetic'
      ? '/api/export/arithmetic'
      : mode === 'full_image'
      ? '/api/export/full-image'
      : '/api/export/combined';
  const res = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  return parseJson<ExportRecord>(res);
}

export function getExportZipUrl(exportId: string): string {
  return `/api/export/${encodeURIComponent(exportId)}/download`;
}

export function getExportFileUrl(exportId: string, filename: string): string {
  return `/api/export/${encodeURIComponent(exportId)}/files/${encodeURIComponent(filename)}`;
}

export function downloadCsv(filename: string, headers: string[], rows: (string | number | boolean | null | undefined)[][]) {
  const escape = (v: unknown) => {
    const s = v === null || v === undefined ? '' : String(v);
    return s.includes(',') || s.includes('"') || s.includes('\n') ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = [headers.join(','), ...rows.map((r) => r.map(escape).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
