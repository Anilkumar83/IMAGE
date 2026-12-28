import React, { useState } from 'react';
import { Footer, Navbar } from './components/Layout';
import { DocumentationPage } from './pages/DocumentationPage';
import { ExperimentStudioPage } from './pages/ExperimentStudioPage';
import { HomePage } from './pages/HomePage';
import { MethodologyPage } from './pages/MethodologyPage';
import { OptimizationPage } from './pages/OptimizationPage';
import { ResultsPage } from './pages/ResultsPage';
import { VlsiExportCenterPage } from './pages/VlsiExportCenterPage';
import type {
  ActiveSource,
  ExperimentResult,
  MethodKey,
  OptimizationResult,
  PageKey,
} from './types/api';

export function App() {
  const [page, setPage] = useState<PageKey>('home');
  const [activeSource, setActiveSource] = useState<ActiveSource>({
    kind: 'sample',
    sampleName: 'benchmark_house.png',
    displayName: 'benchmark_house.png',
  });
  const [experimentResult, setExperimentResult] = useState<ExperimentResult | null>(null);
  const [optResult, setOptResult] = useState<OptimizationResult | null>(null);

  const [selectedMethod, setSelectedMethod] = useState<MethodKey>('ctcn');
  const [mTcn, setMTcn] = useState(2);
  const [mCtcn, setMCtcn] = useState(2);
  const [bitWidth, setBitWidth] = useState(11);
  const [maxDim, setMaxDim] = useState(400);
  const [borderPolicy, setBorderPolicy] = useState('reflect');
  const [normMode, setNormMode] = useState('normalize');

  return (
    <div className="min-h-screen flex flex-col bg-white text-neutral-950">
      <Navbar activePage={page} onNavigate={setPage} />
      <main className="flex-1">
        {page === 'home' && <HomePage onNavigate={setPage} />}
        {page === 'methodology' && <MethodologyPage />}
        {page === 'studio' && (
          <ExperimentStudioPage
            activeSource={activeSource}
            setActiveSource={setActiveSource}
            result={experimentResult}
            setResult={setExperimentResult}
            mTcn={mTcn}
            setMTcn={setMTcn}
            mCtcn={mCtcn}
            setMCtcn={setMCtcn}
            bitWidth={bitWidth}
            setBitWidth={setBitWidth}
            maxDim={maxDim}
            setMaxDim={setMaxDim}
            borderPolicy={borderPolicy}
            setBorderPolicy={setBorderPolicy}
            normMode={normMode}
            setNormMode={setNormMode}
            selectedMethod={selectedMethod}
            setSelectedMethod={setSelectedMethod}
            onNavigate={setPage}
          />
        )}
        {page === 'results' && <ResultsPage result={experimentResult} onNavigate={setPage} />}
        {page === 'optimization' && (
          <OptimizationPage
            activeSource={activeSource}
            bitWidth={bitWidth}
            maxDim={maxDim}
            borderPolicy={borderPolicy}
            normMode={normMode}
            optResult={optResult}
            setOptResult={setOptResult}
          />
        )}
        {page === 'export' && (
          <VlsiExportCenterPage
            activeSource={activeSource}
            defaultMethod={selectedMethod}
            defaultM={selectedMethod === 'tcn' ? mTcn : mCtcn}
            defaultBitWidth={bitWidth}
            defaultMaxDim={maxDim}
            defaultBorderPolicy={borderPolicy}
          />
        )}
        {page === 'docs' && <DocumentationPage />}
      </main>
      <Footer onNavigate={setPage} />
    </div>
  );
}

export default App;
