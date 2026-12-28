import React, { useState } from 'react';
import { Menu, X, Cpu } from 'lucide-react';
import type { PageKey } from '../types/api';

const NAV_ITEMS: { key: PageKey; label: string }[] = [
  { key: 'home', label: 'Home' },
  { key: 'methodology', label: 'Methodology' },
  { key: 'studio', label: 'Experiment Studio' },
  { key: 'results', label: 'Results' },
  { key: 'optimization', label: 'Optimization' },
  { key: 'export', label: 'VLSI Export' },
  { key: 'docs', label: 'Documentation' },
];

export function Navbar({
  activePage,
  onNavigate,
}: {
  activePage: PageKey;
  onNavigate: (page: PageKey) => void;
}) {
  const [open, setOpen] = useState(false);

  const handleNav = (key: PageKey) => {
    onNavigate(key);
    setOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-neutral-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <button
          onClick={() => handleNav('home')}
          className="flex items-center gap-2.5 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 rounded-md"
        >
          <span className="w-8 h-8 rounded-md bg-neutral-950 text-white flex items-center justify-center shrink-0">
            <Cpu className="w-4 h-4" />
          </span>
          <div className="leading-tight">
            <div className="text-sm font-semibold text-neutral-950 tracking-tight">ApproxNeg Lab</div>
            <div className="text-[11px] font-mono text-neutral-500 hidden sm:block">Edge Detection · VLSI Handoff</div>
          </div>
        </button>

        <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const active = activePage === item.key;
            return (
              <button
                key={item.key}
                onClick={() => handleNav(item.key)}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 ${
                  active
                    ? 'bg-neutral-950 text-white font-medium'
                    : 'text-neutral-600 hover:text-neutral-950 hover:bg-neutral-100'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        <button
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle navigation menu"
          className="lg:hidden p-2 rounded-md border border-neutral-200 text-neutral-700 hover:bg-neutral-50"
        >
          {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {open && (
        <nav aria-label="Mobile" className="lg:hidden border-t border-neutral-200 bg-white px-4 py-3 flex flex-col gap-1">
          {NAV_ITEMS.map((item) => {
            const active = activePage === item.key;
            return (
              <button
                key={item.key}
                onClick={() => handleNav(item.key)}
                className={`w-full text-left px-3 py-2 text-sm rounded-md ${
                  active ? 'bg-neutral-950 text-white font-medium' : 'text-neutral-700 hover:bg-neutral-100'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>
      )}
    </header>
  );
}

export function Footer({ onNavigate }: { onNavigate: (page: PageKey) => void }) {
  return (
    <footer className="border-t border-neutral-200 bg-neutral-50 mt-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 grid grid-cols-1 md:grid-cols-3 gap-8 text-sm">
        <div>
          <div className="font-semibold text-neutral-950 mb-2">
            Approximate Negation Based Image Edge Detection
          </div>
          <p className="text-neutral-600 text-xs leading-relaxed">
            Interactive scientific software platform and deterministic VLSI reference data generator.
            Delivers the ten verified handoff files for external hardware teams. No FPGA/ASIC area,
            power, or timing claims are made by this platform.
          </p>
        </div>
        <div>
          <div className="font-mono text-xs uppercase tracking-wider text-neutral-500 mb-2">Workspace</div>
          <div className="flex flex-col items-start gap-1.5 text-xs">
            <button onClick={() => onNavigate('studio')} className="text-neutral-700 hover:text-blue-700">Experiment Studio</button>
            <button onClick={() => onNavigate('results')} className="text-neutral-700 hover:text-blue-700">Results &amp; Comparison</button>
            <button onClick={() => onNavigate('optimization')} className="text-neutral-700 hover:text-blue-700">Parameter Optimization</button>
            <button onClick={() => onNavigate('export')} className="text-neutral-700 hover:text-blue-700">VLSI Export Center</button>
          </div>
        </div>
        <div>
          <div className="font-mono text-xs uppercase tracking-wider text-neutral-500 mb-2">Scientific Scope</div>
          <ul className="text-xs text-neutral-600 space-y-1 font-mono">
            <li>Datapath: 8-bit px → 11-bit Gx/Gy → 12-bit |G|</li>
            <li>Architectures: Exact · One's · TCN · CTCN</li>
            <li>Schema: v2.0.0 · 10 Validated Handoff Files</li>
            <li>API: Flask REST + RFC 8259 Strict JSON</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-neutral-200 py-4 text-center text-xs text-neutral-500 font-mono">
        Research Software Platform · Python Scientific Engine + React/TypeScript · Verified Data Handoff Only
      </div>
    </footer>
  );
}
