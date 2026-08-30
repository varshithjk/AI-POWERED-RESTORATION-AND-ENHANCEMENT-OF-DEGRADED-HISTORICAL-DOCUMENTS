import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Upload as UploadIcon,
  X,
  FileImage,
  AlertCircle,
  CheckCircle,
  ChevronRight,
  Loader2,
  Sparkles,
  Zap,
  Cpu,
  Dices,
  Sliders,
} from 'lucide-react';
import { documentsApi, restorationApi } from '@/api';
import { getApiError } from '@/api/client';
import type { Document, PreprocessingConfig, ModelName } from '@/types';

const DEFAULT_PREPROCESSING: PreprocessingConfig = {
  grayscale: true,
  noiseReduction: true,
  noiseMethod: 'median',
  contrastEnhancement: true,
  contrastMethod: 'CLAHE',
  claheClipLimit: 2.0,
  claheTileGridSize: 8,
  normalization: true,
  backgroundCorrection: true,
  tileSize: 512,
  tileOverlap: 64,
  batchSize: 4,
  seed: 42,
  clarityEnhancement: true,
};

const ALLOWED = ['image/jpeg', 'image/png', 'image/tiff', 'image/webp'];
const MAX_MB = 50;

type PerformancePreset = 'ultra_speed' | 'balanced' | 'high_accuracy';

export default function Upload() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [uploadedDoc, setUploadedDoc] = useState<Document | null>(null);
  const [model, setModel] = useState<ModelName>('rnet');
  const [preprocessing, setPreprocessing] = useState<PreprocessingConfig>(DEFAULT_PREPROCESSING);
  const [preset, setPreset] = useState<PerformancePreset>('ultra_speed');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [error, setError] = useState('');

  const handleFile = useCallback((f: File) => {
    if (!ALLOWED.includes(f.type)) {
      setError('Unsupported format. Please upload JPG, PNG, TIFF, or WEBP.');
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`File exceeds ${MAX_MB}MB limit.`);
      return;
    }
    setError('');
    setFile(f);
    setUploadedDoc(null);
    const url = URL.createObjectURL(f);
    setPreview(url);
  }, []);

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [handleFile]);

  const setPre = (key: keyof PreprocessingConfig) => (val: boolean | string | number) =>
    setPreprocessing((p) => ({ ...p, [key]: val }));

  const applyPreset = (p: PerformancePreset) => {
    setPreset(p);
    if (p === 'ultra_speed') {
      setPreprocessing((prev) => ({
        ...prev,
        tileSize: 512,
        tileOverlap: 64,
        batchSize: 4,
        noiseMethod: 'median',
        claheClipLimit: 2.0,
        clarityEnhancement: true,
      }));
    } else if (p === 'balanced') {
      setPreprocessing((prev) => ({
        ...prev,
        tileSize: 512,
        tileOverlap: 64,
        batchSize: 4,
        noiseMethod: 'bilateral',
        claheClipLimit: 2.2,
        clarityEnhancement: true,
      }));
    } else if (p === 'high_accuracy') {
      setPreprocessing((prev) => ({
        ...prev,
        tileSize: 512,
        tileOverlap: 96,
        batchSize: 4,
        noiseMethod: 'bilateral',
        claheClipLimit: 2.5,
        clarityEnhancement: true,
      }));
    }
  };

  const randomizeSeed = () => {
    const newSeed = Math.floor(Math.random() * 900000) + 100000;
    setPre('seed')(newSeed);
  };

  // 1-Click Upload & Start Restoration Workflow
  const handleStartRestoration = async () => {
    if (!file) return;
    setSubmitting(true);
    setError('');

    try {
      let docToUse = uploadedDoc;
      if (!docToUse) {
        setStatusMessage('Uploading and validating document…');
        const uploadRes = await documentsApi.upload(file);
        docToUse = uploadRes.data;
        setUploadedDoc(docToUse);
      }

      setStatusMessage('Accelerating neural pipeline & running inference…');
      let job;
      if (model === 'compare_all') {
        const res = await restorationApi.compareAll(docToUse.id, preprocessing);
        job = res.data[0];
      } else {
        const res = await restorationApi.start(docToUse.id, model, preprocessing);
        job = res.data;
      }

      navigate(`/restoration/${job.jobId}`);
    } catch (err: any) {
      setError(getApiError(err));
      setSubmitting(false);
      setStatusMessage('');
    }
  };

  return (
    <div className="p-8 max-w-3xl fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
        <h1 className="page-title">New Historical Document Restoration</h1>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
          <Zap className="w-3.5 h-3.5 text-emerald-600 fill-emerald-600" />
          <span>Hardware Acceleration (MPS/GPU) Enabled</span>
        </div>
      </div>
      <p className="text-sm text-ink-500 mb-8">
        Upload faded manuscripts, aged book pages, or historical archives for high-speed AI enhancement and text extraction.
      </p>

      {error && (
        <div className="error-box mb-6">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Step 1: File Select */}
      {!file ? (
        <div
          className="card border-2 border-dashed border-parchment-300 rounded-2xl p-12 text-center cursor-pointer hover:border-ink-400 hover:bg-parchment-50/50 transition-all shadow-xs"
          onDrop={onDrop}
          onDragOver={(e) => e.preventDefault()}
          onClick={() => document.getElementById('file-input')?.click()}
        >
          <div className="w-16 h-16 rounded-full bg-parchment-100 flex items-center justify-center mx-auto mb-4">
            <UploadIcon className="w-8 h-8 text-ink-700" />
          </div>
          <h2 className="font-semibold text-ink-900 text-base mb-1">Drag & drop or click to browse</h2>
          <p className="text-xs text-ink-400 mb-5">JPG, PNG, TIFF, WEBP · Max {MAX_MB}MB</p>
          <button className="btn-primary inline-flex text-xs py-2.5 px-5 shadow-sm" type="button">
            Browse Document Files
          </button>
          <input
            id="file-input"
            type="file"
            className="hidden"
            accept=".jpg,.jpeg,.png,.tiff,.tif,.webp"
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
          />
        </div>
      ) : (
        <div className="space-y-6">
          {/* File preview */}
          <div className="card p-4 flex items-center gap-4">
            {preview && (
              <img
                src={preview}
                alt="Document preview"
                className="w-20 h-20 object-cover rounded-lg border border-parchment-200 shrink-0"
              />
            )}
            <div className="flex-1 min-w-0">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-medium text-ink-900 text-sm truncate">{file.name}</div>
                  <div className="text-xs text-ink-400 mt-0.5">
                    {(file.size / 1024 / 1024).toFixed(2)} MB · {file.type || 'image'}
                  </div>
                  <div className="flex items-center gap-1 text-xs text-emerald-700 mt-1">
                    <CheckCircle className="w-3.5 h-3.5" />
                    Ready for 10x accelerated restoration & OCR
                  </div>
                </div>
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => { setFile(null); setPreview(null); setUploadedDoc(null); }}
                  className="p-1 rounded-md text-ink-400 hover:text-ink-700 hover:bg-parchment-100"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>

          {/* Speed & Quality Presets */}
          <div className="card">
            <div className="card-header flex items-center justify-between">
              <h2 className="section-title text-base flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-600" />
                Pipeline Speed & Accuracy Preset
              </h2>
            </div>
            <div className="card-body grid grid-cols-1 sm:grid-cols-3 gap-3">
              {[
                {
                  id: 'ultra_speed',
                  name: '⚡ Ultra Speed (10x)',
                  desc: 'Apple MPS/GPU Batched inference (1-2 sec runtime)',
                },
                {
                  id: 'balanced',
                  name: '⚖️ Balanced',
                  desc: 'High speed with bilateral noise suppression',
                },
                {
                  id: 'high_accuracy',
                  name: '🎯 Maximum Accuracy',
                  desc: 'Fine tile overlap blending + deep stroke refinement',
                },
              ].map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => applyPreset(p.id as PerformancePreset)}
                  disabled={submitting}
                  className={`flex flex-col p-3.5 rounded-lg border text-left transition-all ${
                    preset === p.id
                      ? 'border-ink-800 bg-ink-50/70 shadow-xs ring-1 ring-ink-800'
                      : 'border-parchment-200 bg-white hover:bg-parchment-50'
                  }`}
                >
                  <span className="font-semibold text-xs text-ink-900 mb-1">{p.name}</span>
                  <span className="text-[11px] text-ink-500 leading-snug">{p.desc}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Model selection */}
          <div className="card">
            <div className="card-header">
              <h2 className="section-title text-base">Restoration Model</h2>
            </div>
            <div className="card-body grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                { id: 'rnet', name: 'R-Net (Residual CNN)', desc: 'Best for faded ink, light text, & stroke contrast recovery' },
                { id: 'unet', name: 'U-Net (Encoder-Decoder)', desc: 'Best for document binarization & structural background cleanup' },
                { id: 'snet', name: 'S-Net (Stroke Refinement)', desc: 'Best for stroke sharpening, edge definition & artifact suppression' },
                { id: 'compare_all', name: 'Compare All Models', desc: 'Run R-Net, U-Net, and S-Net concurrently for comparison' },
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setModel(m.id as ModelName)}
                  disabled={submitting}
                  className={`flex flex-col p-3.5 rounded-lg border text-left transition-all ${
                    model === m.id
                      ? 'border-ink-800 bg-ink-50/70 shadow-xs ring-1 ring-ink-800'
                      : 'border-parchment-200 bg-white hover:bg-parchment-50'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold text-sm text-ink-900">{m.name}</span>
                    <div className={`w-2.5 h-2.5 rounded-full shrink-0 ${model === m.id ? 'bg-ink-800' : 'bg-parchment-300'}`} />
                  </div>
                  <span className="text-xs text-ink-500 leading-snug">{m.desc}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Preprocessing & Seed Options */}
          <div className="card">
            <div className="card-header flex items-center justify-between">
              <h2 className="section-title text-base">Pipeline & Seed Configuration</h2>
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="text-xs text-ink-600 hover:text-ink-900 font-medium flex items-center gap-1"
              >
                <Sliders className="w-3.5 h-3.5" />
                {showAdvanced ? 'Hide Advanced Settings' : 'Custom Options'}
              </button>
            </div>
            <div className="card-body space-y-4">
              {/* Seed Control */}
              <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-parchment-50 border border-parchment-200">
                <div>
                  <label className="text-xs font-semibold text-ink-800 block">
                    Deterministic Pipeline Seed
                  </label>
                  <span className="text-[11px] text-ink-500">
                    Guarantees 100% reproducible restoration & eliminates random artifacts
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    value={preprocessing.seed ?? 42}
                    onChange={(e) => setPre('seed')(parseInt(e.target.value) || 42)}
                    disabled={submitting}
                    className="w-24 px-2.5 py-1.5 text-xs font-mono rounded border border-parchment-300 bg-white text-ink-900 text-center focus:ring-1 focus:ring-ink-800"
                  />
                  <button
                    type="button"
                    onClick={randomizeSeed}
                    disabled={submitting}
                    title="Generate Random Seed"
                    className="p-1.5 rounded border border-parchment-300 bg-white hover:bg-parchment-100 text-ink-600"
                  >
                    <Dices className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Standard Options */}
              <div className="space-y-3">
                {[
                  { key: 'grayscale', label: 'Grayscale Normalization (Normalizes ink channels)' },
                  { key: 'noiseReduction', label: 'Adaptive Noise Suppression (Preserves sharp character edges)' },
                  { key: 'backgroundCorrection', label: 'Background Correction (Flattens non-uniform aged illumination)' },
                  { key: 'contrastEnhancement', label: 'CLAHE Contrast Enhancement (Maximizes ink/paper separation)' },
                  { key: 'clarityEnhancement', label: 'Adaptive Clarity Post-Processing (Deepens strokes for OCR)' },
                ].map(({ key, label }) => (
                  <label key={key} className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(preprocessing[key as keyof PreprocessingConfig])}
                      onChange={(e) => setPre(key as keyof PreprocessingConfig)(e.target.checked)}
                      disabled={submitting}
                      className="w-4 h-4 rounded accent-ink-800"
                    />
                    <span className="text-sm text-ink-700">{label}</span>
                  </label>
                ))}
              </div>

              {showAdvanced && (
                <div className="pt-3 border-t border-parchment-200 grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="label text-xs font-medium">Parallel Batch Size (Tiles)</label>
                    <select
                      value={preprocessing.batchSize ?? 4}
                      onChange={(e) => setPre('batchSize')(Number(e.target.value))}
                      disabled={submitting}
                      className="select-field text-xs py-1.5 w-full"
                    >
                      <option value={2}>2 Tiles (Low VRAM)</option>
                      <option value={4}>4 Tiles (Recommended for MPS/GPU)</option>
                      <option value={8}>8 Tiles (Ultra High Throughput)</option>
                    </select>
                  </div>
                  <div>
                    <label className="label text-xs font-medium">Noise Filter Method</label>
                    <select
                      value={preprocessing.noiseMethod}
                      onChange={(e) => setPre('noiseMethod')(e.target.value)}
                      disabled={submitting}
                      className="select-field text-xs py-1.5 w-full"
                    >
                      <option value="median">Median filter (Fast, recommended for text)</option>
                      <option value="bilateral">Bilateral filter (Edge-preserving)</option>
                      <option value="gaussian">Gaussian filter</option>
                    </select>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Submit action */}
          <button
            type="button"
            onClick={handleStartRestoration}
            disabled={submitting}
            className="btn-primary w-full justify-center py-3.5 text-sm font-semibold shadow-md gap-2"
            id="start-restore-btn"
          >
            {submitting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            {submitting ? statusMessage || 'Processing…' : 'Start Accelerated Restoration & OCR Extraction'}
          </button>
        </div>
      )}
    </div>
  );
}
