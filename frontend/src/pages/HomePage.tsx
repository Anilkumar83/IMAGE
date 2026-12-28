import React, { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { ArrowRight, CheckCircle2, FileCode2, Layers, SlidersHorizontal, ShieldCheck } from 'lucide-react';
import type { PageKey } from '../types/api';

const ARCHITECTURES = [
  {
    code: '00',
    key: 'EXACT',
    title: 'Exact Two’s Complement',
    eq: 'Y = (~X + 1) mod 2^W',
    desc: 'Full carry-propagation reference baseline establishing zero-error arithmetic and golden edge maps.',
    tag: 'Reference',
  },
  {
    code: '01',
    key: 'ONES',
    title: 'One’s Complement',
    eq: 'Y = (~X) mod 2^W',
    desc: 'Eliminates carry propagation completely using bitwise inversion, introducing −1 LSB error for X ≠ −2^(W−1).',
    tag: 'Zero-Carry',
  },
  {
    code: '10',
    key: 'TCN(m)',
    title: 'Truncated Carry Negation',
    eq: 'low[m−1:0] = −X_low · high = ~X_high',
    desc: 'Confines carry propagation strictly to the m least-significant bits while inverting upper bits independently.',
    tag: 'Configurable m',
  },
  {
    code: '11',
    key: 'CTCN(m)',
    title: 'Corrected TCN',
    eq: 'Y = (TCN(X,m) + c_out · 2^m) mod 2^W',
    desc: 'Restores the carry-out dropped at bit m−1 via NOR prediction (x_low == 0) for 1 ≤ m < W.',
    tag: 'Error-Corrected',
  },
];

const PIPELINE_STEPS = [
  { label: 'Input Image', sub: 'PNG · JPG · BMP · TIFF' },
  { label: 'Grayscale 8-bit', sub: 'BT.601 · Row-major' },
  { label: 'Sobel Gx / Gy', sub: '11-bit signed [−1020, +1020]' },
  { label: '4 Negation Units', sub: 'Exact · 1s · TCN · CTCN' },
  { label: 'Raw |Gx| + |Gy|', sub: '12-bit unsigned [0, 2040]' },
  { label: '10 VLSI Files', sub: 'Validated · SHA-256 ZIP' },
];

export function HomePage({ onNavigate }: { onNavigate: (page: PageKey) => void }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const ctx = gsap.context(() => {
      gsap.from('.hero-anim', {
        y: 18,
        opacity: 0,
        duration: 0.65,
        stagger: 0.08,
        ease: 'power2.out',
        clearProps: 'transform,opacity',
      });
    }, containerRef);
    return () => ctx.revert();
  }, []);

  return (
    <div ref={containerRef}>
      {/* Hero */}
      <section className="lab-grid-bg border-b border-neutral-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24">
          <div className="max-w-3xl">
            <div className="hero-anim inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-neutral-200 text-xs font-mono text-neutral-700 mb-6">
              <span className="w-2 h-2 rounded-full bg-emerald-600" />
              Scientific Software Platform · Schema v2.0.0
            </div>
            <h1 className="hero-anim text-4xl sm:text-5xl lg:text-[56px] font-semibold tracking-tight text-neutral-950 leading-[1.08]">
              Approximate Negation Based Image Edge Detection
            </h1>
            <p className="hero-anim mt-5 text-base sm:text-lg text-neutral-600 leading-relaxed max-w-2xl">
              An interactive scientific platform for evaluating multiple arithmetic negation
              architectures and generating verified, checksum-tracked hardware reference datasets
              for external VLSI teams.
            </p>
            <div className="hero-anim mt-8 flex flex-wrap items-center gap-3">
              <button
                onClick={() => onNavigate('studio')}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-neutral-950 text-white text-sm font-medium hover:bg-neutral-800 transition-colors"
              >
                Open Experiment Studio
                <ArrowRight className="w-4 h-4" />
              </button>
              <button
                onClick={() => onNavigate('export')}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-white border border-neutral-300 text-neutral-900 text-sm font-medium hover:bg-neutral-50 transition-colors"
              >
                <FileCode2 className="w-4 h-4 text-blue-700" />
                VLSI Export Center (10 Files)
              </button>
            </div>
          </div>

          {/* Technical Pipeline Schematic */}
          <div className="hero-anim mt-14 surface-card p-5 sm:p-6">
            <div className="flex items-center justify-between gap-4 mb-4">
              <span className="font-mono text-xs uppercase tracking-wider text-neutral-500">
                Single-Source-of-Truth Scientific Processing Pipeline
              </span>
              <span className="font-mono text-[11px] text-neutral-500 hidden sm:inline">
                Identical Python engine powers UI visuals &amp; VLSI reference exports
              </span>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
              {PIPELINE_STEPS.map((step, i) => (
                <div key={step.label} className="relative flex flex-col justify-between p-3.5 rounded-md bg-neutral-50 border border-neutral-200">
                  <div className="font-mono text-[11px] text-blue-700 mb-2">0{i + 1}</div>
                  <div className="text-sm font-semibold text-neutral-950 leading-snug">{step.label}</div>
                  <div className="mt-1 font-mono text-[11px] text-neutral-500">{step.sub}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Four Architectures */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-20">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
          <div className="max-w-2xl">
            <div className="font-mono text-xs uppercase tracking-widest text-blue-700 mb-2">
              Arithmetic Architectures
            </div>
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-neutral-950">
              Four Negation Models Under Identical Conditions
            </h2>
          </div>
          <button
            onClick={() => onNavigate('methodology')}
            className="text-sm font-medium text-blue-700 hover:underline inline-flex items-center gap-1"
          >
            View mathematical specification
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {ARCHITECTURES.map((arch) => (
            <div key={arch.key} className="surface-card p-5 flex flex-col justify-between gap-4 hover:border-neutral-400">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="font-mono text-xs px-2 py-0.5 rounded bg-neutral-100 text-neutral-700">
                    {arch.key}
                  </span>
                  <span className="text-[11px] font-medium text-neutral-500">{arch.tag}</span>
                </div>
                <h3 className="text-base font-semibold text-neutral-950">{arch.title}</h3>
                <div className="mt-2.5 font-mono text-xs bg-neutral-50 border border-neutral-200 rounded px-2.5 py-2 text-neutral-900">
                  {arch.eq}
                </div>
                <p className="mt-3 text-xs text-neutral-600 leading-relaxed">{arch.desc}</p>
              </div>
              <div className="font-mono text-[11px] text-neutral-400">ARCH_CODE: 2&apos;b{arch.code}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Capabilities */}
      <section className="border-t border-neutral-200 bg-neutral-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: Layers,
                title: 'Interactive Experiment Studio',
                body: 'Upload PNG, JPG, BMP, or TIFF images and inspect Sobel Gx/Gy heatmaps, four edge maps, difference maps, and interactive comparison sliders.',
                page: 'studio' as PageKey,
              },
              {
                icon: SlidersHorizontal,
                title: 'Deterministic Optimization',
                body: 'Sweep parameter m across configurable ranges with Pareto-front visualization, explicit PSNR/SSIM constraints, and deterministic tie-breaking.',
                page: 'optimization' as PageKey,
              },
              {
                icon: ShieldCheck,
                title: 'Automated Validation Gate',
                body: 'Every export passes scalar arithmetic verification, range checks, JSON/CSV/HEX format checks, SHA-256 verification, and cross-file validation.',
                page: 'export' as PageKey,
              },
              {
                icon: CheckCircle2,
                title: 'Ten VLSI Handoff Files',
                body: 'Download verified arithmetic and full-image HEX/CSV/JSON artifacts packaged cleanly in a checksummed ZIP ready for external Vivado workflows.',
                page: 'docs' as PageKey,
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.title}
                  onClick={() => onNavigate(item.page)}
                  className="surface-card p-5 text-left hover:border-neutral-400 transition-colors flex flex-col gap-3"
                >
                  <Icon className="w-5 h-5 text-blue-700" />
                  <div className="text-sm font-semibold text-neutral-950">{item.title}</div>
                  <p className="text-xs text-neutral-600 leading-relaxed">{item.body}</p>
                </button>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
