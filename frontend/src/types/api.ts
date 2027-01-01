export type MethodKey = 'exact' | 'ones_cpl' | 'tcn' | 'ctcn';
export type ExportMode = 'arithmetic' | 'full_image' | 'combined';
export type PageKey =
  | 'home'
  | 'methodology'
  | 'studio'
  | 'results'
  | 'optimization'
  | 'export'
  | 'docs';

export interface SampleImage {
  sample_name: string;
  width: number;
  height: number;
  size_bytes: number;
}

export interface ComparisonRow {
  method: MethodKey;
  method_label: string;
  parameter_m: number;
  arith_mae: number;
  arith_mse: number;
  arith_mred: number;
  arith_error_rate: number;
  arith_max_error: number;
  mae_img: number;
  mse_img: number;
  psnr_db: number | null;
  is_lossless: boolean;
  psnr_display: string;
  ssim: number;
  max_pixel_diff: number;
  edge_f1: number;
  raw_mag_mae: number | null;
  raw_mag_max_diff: number | null;
  raw_changed_pixels: number;
  raw_changed_pct: number;
  display_changed_pixels: number;
  display_changed_pct: number;
}

export interface ExperimentResult {
  experiment_id: string;
  timestamp_utc: string;
  software_version: string;
  processing_time_ms: number;
  image_info: {
    image_id: string;
    safe_name: string;
    original_format: string;
    original_mode: string;
    original_width: number;
    original_height: number;
    processed_width: number;
    processed_height: number;
    was_resized: boolean;
    resample_method: string;
    sha256: string;
    grayscale_stats: {
      pixel_count: number;
      min_pixel: number;
      max_pixel: number;
      mean_pixel: number;
      std_pixel: number;
    };
  };
  configuration: {
    selected_method: MethodKey;
    m_tcn: number;
    m_ctcn: number;
    max_dim: number | null;
    border_policy: string;
    norm_mode: string;
    bit_width: number;
    pixel_width: number;
    magnitude_width: number;
    shared_global_max: number;
  };
  sobel_info: {
    statistics: {
      gx_min: number;
      gx_max: number;
      gy_min: number;
      gy_max: number;
      negative_gx_count: number;
      negative_gy_count: number;
      positive_gx_count: number;
      positive_gy_count: number;
      required_signed_bits: number;
      kernel_convention: string;
    };
    range_verification: {
      within_theoretical_sobel_range: boolean;
      within_signed_width: boolean;
      signed_min: number;
      signed_max: number;
    };
  };
  comparison_table: ComparisonRow[];
  images: {
    original: string;
    grayscale: string;
    gx: string;
    gy: string;
    exact: string;
    ones_cpl: string;
    tcn: string;
    ctcn: string;
    diff: {
      ones_cpl: string;
      tcn: string;
      ctcn: string;
    };
    raw_diff: {
      ones_cpl: string;
      tcn: string;
      ctcn: string;
    };
    overlay: {
      ones_cpl: string;
      tcn: string;
      ctcn: string;
    };
  };
}

export interface SweepRecord {
  method: MethodKey;
  method_label: string;
  m: number;
  arith_mae: number;
  arith_mse: number;
  arith_mred: number;
  arith_error_rate: number;
  arith_max_error: number;
  mae_img: number;
  mse_img: number;
  psnr_db: number | null;
  is_lossless: boolean;
  psnr_display: string;
  ssim: number;
  edge_f1: number;
  max_pixel_diff: number;
  raw_mag_mae: number | null;
  raw_mag_max_diff: number | null;
  complexity_proxy: number;
  complexity_normalized: number;
  meets_constraints: boolean;
  is_pareto_optimal: boolean;
}

export interface OptimizationResult {
  records: SweepRecord[];
  best_configuration: SweepRecord & { selection_reason: string };
  constraints: {
    psnr_threshold_db: number;
    ssim_threshold: number;
    m_min: number;
    m_max: number;
    bit_width: number;
    norm_mode: string;
  };
  tie_break_rule: string;
  cost_disclaimer: string;
  processing_time_ms: number;
  image_info: {
    image_id: string;
    safe_name: string;
    processed_width: number;
    processed_height: number;
  };
}

export interface ExportFileSummary {
  filename: string;
  size_bytes: number;
  record_count: number;
  format: string;
  bit_width: number | null;
  signedness: string | null;
  description: string;
  validation_status: 'PASS' | 'WARNING' | 'FAIL';
  error?: string | null;
}

export interface ValidationCheck {
  name: string;
  status: 'PASS' | 'WARNING' | 'FAIL';
  detail: string;
}

export interface ExportRecord {
  export_id: string;
  export_mode: ExportMode;
  status: 'PASS' | 'WARNING' | 'FAIL';
  can_download: boolean;
  zip_filename: string | null;
  zip_size_bytes: number;
  files_summary: ExportFileSummary[];
  manifest: Record<string, unknown>;
  validation: {
    export_id: string;
    export_mode: ExportMode;
    validation_status: 'PASS' | 'WARNING' | 'FAIL';
    can_download: boolean;
    validated_at_utc: string;
    summary: {
      passed_count: number;
      failed_count: number;
      warning_count: number;
      file_count: number;
    };
    passed_checks: ValidationCheck[];
    failed_checks: ValidationCheck[];
    warnings: ValidationCheck[];
  };
}

export interface ActiveSource {
  kind: 'sample' | 'upload';
  sampleName?: string;
  imageId?: string;
  displayName: string;
}
