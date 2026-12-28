import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle } from 'lucide-react';

export function ValidationBadge({ status }: { status: 'PASS' | 'WARNING' | 'FAIL' | 'PENDING' }) {
  if (status === 'PASS') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono font-medium rounded border border-emerald-200 bg-emerald-50 text-emerald-800">
        <CheckCircle2 className="w-3.5 h-3.5" />
        PASS
      </span>
    );
  }
  if (status === 'WARNING') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono font-medium rounded border border-amber-200 bg-amber-50 text-amber-800">
        <AlertTriangle className="w-3.5 h-3.5" />
        WARNING
      </span>
    );
  }
  if (status === 'FAIL') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono font-medium rounded border border-red-200 bg-red-50 text-red-800">
        <XCircle className="w-3.5 h-3.5" />
        FAIL
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2 py-0.5 text-xs font-mono font-medium rounded border border-neutral-200 bg-neutral-100 text-neutral-600">
      PENDING
    </span>
  );
}

export function MetricCard({
  label,
  value,
  sublabel,
  badge,
}: {
  label: string;
  value: string;
  sublabel?: string;
  badge?: React.ReactNode;
}) {
  return (
    <div className="surface-card p-4 flex flex-col justify-between gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-neutral-500">{label}</span>
        {badge}
      </div>
      <div className="text-2xl font-semibold mono-num text-neutral-950 tracking-tight">{value}</div>
      {sublabel && <div className="text-xs text-neutral-500">{sublabel}</div>}
    </div>
  );
}

export function ErrorBanner({ message, onDismiss }: { message: string; onDismiss?: () => void }) {
  return (
    <div
      role="alert"
      className="flex items-start justify-between gap-3 p-4 rounded-lg border border-red-200 bg-red-50 text-red-900 text-sm"
    >
      <div className="flex items-start gap-2">
        <XCircle className="w-4 h-4 mt-0.5 shrink-0 text-red-600" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button onClick={onDismiss} className="text-xs font-medium text-red-700 hover:underline shrink-0">
          Dismiss
        </button>
      )}
    </div>
  );
}

export function SectionHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
}) {
  return (
    <div className="max-w-3xl">
      {eyebrow && (
        <div className="font-mono text-xs uppercase tracking-widest text-blue-700 mb-2">{eyebrow}</div>
      )}
      <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-neutral-950">{title}</h2>
      {description && <p className="mt-2 text-sm sm:text-base text-neutral-600 leading-relaxed">{description}</p>}
    </div>
  );
}

export function LoadingSpinner({ label }: { label: string }) {
  return (
    <div className="inline-flex items-center gap-2.5 text-sm text-neutral-600 font-medium">
      <span className="w-4 h-4 rounded-full border-2 border-neutral-300 border-t-blue-700 animate-spin" />
      <span>{label}</span>
    </div>
  );
}
