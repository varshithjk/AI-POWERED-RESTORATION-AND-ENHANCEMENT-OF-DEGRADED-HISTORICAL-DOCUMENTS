import React, { useEffect, useState, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Download, ZoomIn, ZoomOut, Info, AlertCircle, ArrowLeft, Maximize2,
  FileText, Copy, Check, Search, Sparkles, RefreshCw, Loader2,
  Globe, BookOpen, Clock, Wand2, FileImage, Layers
} from 'lucide-react';
import { restorationApi } from '@/api';
import { getImageUrl } from '@/api/client';
import type { Result, Metrics, OCRResult, ReconstructionResult } from '@/types';

export default function Results() {
  const { resultId } = useParams<{ resultId: string }>();
  const [result, setResult] = useState<Result | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [sliderPos, setSliderPos] = useState(50);
  const [zoom, setZoom] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // View compare target: 'restored' or 'reconstructed'
  const [compareTarget, setCompareTarget] = useState<'restored' | 'reconstructed'>('restored');

  // Clarity view modes
  const [clarityMode, setClarityMode] = useState<'normal' | 'crisp' | 'binarized' | 'inverted'>('normal');

  // OCR Text Extraction state
  const [ocrData, setOcrData] = useState<OCRResult | null>(null);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrError, setOcrError] = useState('');
  const [copied, setCopied] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  // Document Reconstruction state
  const [reconstructTheme, setReconstructTheme] = useState<'parchment' | 'clean_white'>('parchment');
  const [reconstructLoading, setReconstructLoading] = useState(false);
  const [reconstructedData, setReconstructedData] = useState<ReconstructionResult | null>(null);
  const [reconstructError, setReconstructError] = useState('');

  const sliderRef = useRef<HTMLDivElement>(null);
  const isDragging = useRef(false);

  const jobId = resultId!;

  const loadData = async () => {
    try {
      const [resultRes, metricsRes] = await Promise.allSettled([
        restorationApi.getResult(jobId),
        restorationApi.getMetrics(jobId),
      ]);
      if (resultRes.status === 'fulfilled') {
        const resData = resultRes.value.data;
        setResult(resData);
        if (resData.reconstructedUrl) {
          setReconstructedData({
            reconstructedUrl: resData.reconstructedUrl,
            width: resData.outputWidth || 1800,
            height: resData.outputHeight || 2400,
            theme: 'parchment',
            lineCount: 0,
            status: 'success',
          });
        }
        // Fast instant load from database cache (refresh=false)
        restorationApi.extractText(jobId, 'eng', 'auto', false).then((ocrRes) => {
          if (ocrRes.data && ocrRes.data.status === 'success' && ocrRes.data.text) {
            setOcrData(ocrRes.data);
          }
        }).catch(() => {});
      } else {
        setError('Result not found');
      }
      if (metricsRes.status === 'fulfilled') setMetrics(metricsRes.value.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [jobId]);

  const handleSliderMouseDown = (e: React.MouseEvent) => {
    isDragging.current = true;
    updateSlider(e.clientX);
  };

  const updateSlider = (clientX: number) => {
    if (!sliderRef.current) return;
    const rect = sliderRef.current.getBoundingClientRect();
    const pos = ((clientX - rect.left) / rect.width) * 100;
    setSliderPos(Math.max(2, Math.min(98, pos)));
  };

  useEffect(() => {
    const onMove = (e: MouseEvent) => { if (isDragging.current) updateSlider(e.clientX); };
    const onUp = () => { isDragging.current = false; };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    return () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); };
  }, []);

  const downloadUrl = (type: 'original' | 'preprocessed' | 'restored' | 'reconstructed' | 'all') => {
    const token = localStorage.getItem('auth_token') || '';
    return `${restorationApi.downloadUrl(jobId, type)}&token=${token}`;
  };

  const handleExtractText = async () => {
    setOcrLoading(true);
    setOcrError('');
    try {
      const res = await restorationApi.extractText(jobId, 'eng', 'auto', true);
      setOcrData(res.data);
    } catch (err: any) {
      setOcrError(err?.response?.data?.detail || 'Failed to extract text from document');
    } finally {
      setOcrLoading(false);
    }
  };

  const handleReconstructDocument = async (theme = reconstructTheme) => {
    setReconstructLoading(true);
    setReconstructError('');
    try {
      const res = await restorationApi.reconstruct(jobId, theme, ocrData?.text);
      setReconstructedData(res.data);
      setCompareTarget('reconstructed');
      // Update result state with reconstructed URL
      if (result) {
        setResult({ ...result, reconstructedUrl: res.data.reconstructedUrl });
      }
    } catch (err: any) {
      setReconstructError(err?.response?.data?.detail || 'Failed to generate reconstructed document');
    } finally {
      setReconstructLoading(false);
    }
  };

  const handleCopyText = () => {
    if (!ocrData?.text) return;
    navigator.clipboard.writeText(ocrData.text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getClarityFilterStyle = () => {
    switch (clarityMode) {
      case 'crisp':
        return 'contrast-[1.25] brightness-[1.05] saturate-[0.7] drop-shadow-[0_1px_2px_rgba(0,0,0,0.15)]';
      case 'binarized':
        return 'contrast-[2.5] brightness-[1.15] grayscale';
      case 'inverted':
        return 'invert contrast-[1.3]';
      default:
        return '';
    }
  };

  const filteredLines = ocrData?.lines?.filter(line =>
    searchQuery ? line.toLowerCase().includes(searchQuery.toLowerCase()) : true
  ) || [];

  const MetricBadge = ({ label, value }: { label: string; value?: number | null }) =>
    value != null ? (
      <div className="text-center">
        <div className="text-2xl font-bold text-ink-900 tabular-nums">
          {(value * 100).toFixed(1)}%
        </div>
        <div className="text-xs text-ink-400">{label}</div>
      </div>
    ) : null;

  if (loading) {
    return <div className="p-8 text-ink-400 text-sm">Loading results…</div>;
  }

  if (error || !result) {
    return (
      <div className="p-8">
        <div className="error-box">
          <AlertCircle className="w-5 h-5 shrink-0" />
          {error || 'Result not found'}
        </div>
        <Link to="/history" className="btn-secondary mt-4 inline-flex">← Back to History</Link>
      </div>
    );
  }

  const rightImageSrc = (compareTarget === 'reconstructed' && (reconstructedData?.reconstructedUrl || result.reconstructedUrl))
    ? getImageUrl(reconstructedData?.reconstructedUrl || result.reconstructedUrl!)
    : getImageUrl(result.restoredUrl);

  const rightImageLabel = (compareTarget === 'reconstructed' && (reconstructedData?.reconstructedUrl || result.reconstructedUrl))
    ? 'Reconstructed Edition'
    : 'Restored';

  return (
    <div className="p-8 max-w-5xl fade-in space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/history" className="btn-secondary py-2">
            <ArrowLeft className="w-4 h-4" />
            History
          </Link>
          <div>
            <h1 className="page-title">Restoration Results</h1>
            <p className="text-xs text-ink-400 mt-0.5">
              Model: <strong>{result.modelName.toUpperCase()}</strong> v{result.modelVersion} ·{' '}
              {result.outputWidth}×{result.outputHeight}px
            </p>
          </div>
        </div>

        {/* Action Button */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => handleReconstructDocument()}
            disabled={reconstructLoading}
            className="btn-secondary py-2 px-3 text-xs flex items-center gap-1.5"
            title="Re-create a brand new archival image from text"
          >
            {reconstructLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5 text-amber-700" />}
            {reconstructLoading ? 'Generating…' : 'Reconstruct New Image'}
          </button>
          <button
            onClick={handleExtractText}
            disabled={ocrLoading}
            className="btn-primary py-2 px-4 shadow-sm text-xs"
          >
            {ocrLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {ocrLoading ? 'Transcribing…' : ocrData ? 'Re-extract Text (AI)' : 'Extract Text with AI'}
          </button>
        </div>
      </div>

      {/* AI Notice */}
      <div className="notice-box">
        <Info className="w-4 h-4 shrink-0 text-amber-600 mt-0.5" />
        <p className="text-xs">
          <strong>AI Restoration Notice:</strong> The restored image is an enhanced digital representation.
          You can also generate a pristine reconstructed edition from the transcribed text and historical layout.
        </p>
      </div>

      {/* Comparison slider & Clarity View */}
      <div className="card overflow-hidden">
        <div className="card-header flex flex-wrap items-center justify-between gap-3 border-b border-parchment-200 bg-white px-5 py-3">
          <div className="flex items-center gap-3">
            <h2 className="section-title text-base">Comparison Viewer</h2>

            {/* Target Mode Selector (Restored vs Reconstructed) */}
            <div className="flex items-center rounded-lg bg-parchment-100 p-0.5 border border-parchment-200 text-xs">
              <button
                onClick={() => setCompareTarget('restored')}
                className={`px-2.5 py-1 rounded-md font-medium transition-all ${
                  compareTarget === 'restored' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                Original vs Restored
              </button>
              <button
                onClick={() => {
                  if (!reconstructedData && !result.reconstructedUrl) {
                    handleReconstructDocument();
                  } else {
                    setCompareTarget('reconstructed');
                  }
                }}
                className={`px-2.5 py-1 rounded-md font-medium transition-all flex items-center gap-1 ${
                  compareTarget === 'reconstructed' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                <Wand2 className="w-3 h-3 text-amber-700" />
                Original vs Reconstructed
              </button>
            </div>
          </div>

          {/* Clarity & Zoom controls */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center rounded-lg bg-parchment-100 p-0.5 border border-parchment-200">
              <button
                onClick={() => setClarityMode('normal')}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition-all ${
                  clarityMode === 'normal' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                Standard
              </button>
              <button
                onClick={() => setClarityMode('crisp')}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition-all flex items-center gap-1 ${
                  clarityMode === 'crisp' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                <Sparkles className="w-3 h-3 text-amber-600" />
                HD Crisp
              </button>
              <button
                onClick={() => setClarityMode('binarized')}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition-all ${
                  clarityMode === 'binarized' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                Binarized
              </button>
              <button
                onClick={() => setClarityMode('inverted')}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition-all ${
                  clarityMode === 'inverted' ? 'bg-white shadow-xs text-ink-900' : 'text-ink-500 hover:text-ink-800'
                }`}
              >
                Invert
              </button>
            </div>

            <div className="flex items-center gap-1 border-l border-parchment-200 pl-2">
              <button onClick={() => setZoom(z => Math.min(z + 0.25, 3))} className="btn-secondary py-1 px-2">
                <ZoomIn className="w-4 h-4" />
              </button>
              <button onClick={() => setZoom(z => Math.max(z - 0.25, 0.5))} className="btn-secondary py-1 px-2">
                <ZoomOut className="w-4 h-4" />
              </button>
              <span className="text-xs text-ink-400 w-10 text-center">{Math.round(zoom * 100)}%</span>
            </div>
          </div>
        </div>

        <div
          ref={sliderRef}
          className="relative overflow-hidden cursor-col-resize select-none bg-parchment-100"
          style={{ height: 530 }}
          onMouseDown={handleSliderMouseDown}
        >
          {/* Original */}
          <img
            src={getImageUrl(result.originalUrl)}
            alt="Original document"
            className="absolute inset-0 w-full h-full object-contain transition-transform"
            style={{ transform: `scale(${zoom})`, transformOrigin: 'center', imageRendering: 'auto' }}
            draggable={false}
          />
          {/* Restored or Reconstructed overlay (clipped with clarity filter) */}
          <div
            className="absolute inset-0 overflow-hidden"
            style={{ clipPath: `inset(0 0 0 ${sliderPos}%)` }}
          >
            <img
              src={rightImageSrc}
              alt="Restored/Reconstructed document"
              className={`absolute inset-0 w-full h-full object-contain transition-transform ${compareTarget === 'restored' ? getClarityFilterStyle() : ''}`}
              style={{ transform: `scale(${zoom})`, transformOrigin: 'center', imageRendering: 'auto' }}
              draggable={false}
            />
          </div>
          {/* Slider handle */}
          <div
            className="absolute top-0 bottom-0 w-0.5 bg-white shadow-lg cursor-col-resize"
            style={{ left: `${sliderPos}%` }}
          >
            <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-white shadow-lg border border-parchment-200 flex items-center justify-center">
              <Maximize2 className="w-3.5 h-3.5 text-ink-500 rotate-45" />
            </div>
          </div>
          {/* Labels */}
          <div className="absolute top-3 left-3 bg-black/60 text-white text-xs px-2.5 py-1 rounded-md shadow-sm">Original</div>
          <div className="absolute top-3 right-3 bg-ink-900/85 text-white text-xs px-2.5 py-1 rounded-md shadow-sm flex items-center gap-1.5">
            <span>{rightImageLabel}</span>
            {compareTarget === 'restored' && clarityMode !== 'normal' && (
              <span className="text-[10px] uppercase font-bold tracking-wider text-amber-300">({clarityMode})</span>
            )}
          </div>
        </div>
      </div>

      {/* AI Document Reconstruction Card */}
      <div className="card overflow-hidden border-amber-200/80 bg-gradient-to-b from-amber-50/40 to-white">
        <div className="card-header flex flex-wrap items-center justify-between gap-3 border-b border-parchment-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-amber-100 border border-amber-200 flex items-center justify-center">
              <Wand2 className="w-4 h-4 text-amber-800" />
            </div>
            <div>
              <h2 className="section-title text-base text-ink-900">AI Document Reconstruction & Synthesis</h2>
              <p className="text-xs text-ink-500">
                Re-create a brand new, pristine archival image from extracted text with authentic typography, ornamental borders, and deep ink strokes.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={reconstructTheme}
              onChange={(e) => {
                const newTheme = e.target.value as 'parchment' | 'clean_white';
                setReconstructTheme(newTheme);
                handleReconstructDocument(newTheme);
              }}
              disabled={reconstructLoading}
              className="select-field text-xs py-1.5"
            >
              <option value="parchment">📜 Pristine Archival Parchment</option>
              <option value="clean_white">📄 Modern Publisher Clean Press</option>
            </select>
            <button
              onClick={() => handleReconstructDocument()}
              disabled={reconstructLoading}
              className="btn-primary text-xs py-2 px-3.5 flex items-center gap-1.5 shadow-xs"
            >
              {reconstructLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
              {reconstructLoading ? 'Generating Image…' : 'Re-create Document Image'}
            </button>
          </div>
        </div>

        {reconstructError && (
          <div className="p-4">
            <div className="error-box">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {reconstructError}
            </div>
          </div>
        )}

        {(reconstructedData || result.reconstructedUrl) && (
          <div className="p-6 bg-white/70 border-t border-parchment-100 flex flex-col md:flex-row items-center gap-6">
            <img
              src={getImageUrl(reconstructedData?.reconstructedUrl || result.reconstructedUrl!)}
              alt="Reconstructed Document"
              className="w-48 h-64 object-contain rounded-lg border border-parchment-300 shadow-md bg-parchment-50 shrink-0"
            />
            <div className="flex-1 space-y-2.5">
              <div className="flex items-center gap-2">
                <span className="badge badge-success">Reconstruction Ready</span>
                <span className="text-xs text-ink-500 font-medium">1800 × 2400 px · High-Definition Vector Typography</span>
              </div>
              <p className="text-xs text-ink-600 leading-relaxed">
                The document has been completely re-synthesized using genuine typographic layout rules, ornamental double-line framing, and crisp calligraphic ink strokes.
              </p>
              <div className="flex flex-wrap gap-2.5 pt-1">
                <button
                  onClick={() => setCompareTarget('reconstructed')}
                  className="btn-secondary text-xs py-1.5 px-3 flex items-center gap-1.5"
                >
                  <Layers className="w-3.5 h-3.5 text-amber-700" />
                  View in Comparison Slider
                </button>
                <a
                  href={downloadUrl('reconstructed')}
                  download
                  className="btn-primary text-xs py-1.5 px-3 flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download Reconstructed Image (PNG)
                </a>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* AI OCR / Vision AI Text Extraction Section */}
      <div className="card overflow-hidden" id="ocr-section">
        <div className="card-header flex flex-wrap items-center justify-between gap-3 border-b border-parchment-200 bg-white px-5 py-4">
          <div className="flex items-center gap-2.5">
            <FileText className="w-5 h-5 text-ink-700" />
            <div>
              <div className="flex items-center gap-2">
                <h2 className="section-title text-base">Extracted Document Text</h2>
                {ocrData?.engine && (
                  <span className="badge badge-success">
                    {ocrData.engine}
                  </span>
                )}
              </div>
              <p className="text-xs text-ink-400">
                AI paleographical transcription & character stroke analysis
              </p>
            </div>
          </div>

          {ocrData && (
            <div className="flex items-center gap-2">
              <button
                onClick={handleCopyText}
                className="btn-secondary py-1.5 px-3 text-xs flex items-center gap-1.5"
                title="Copy text to clipboard"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? 'Copied!' : 'Copy Text'}
              </button>
              <a
                href={`${restorationApi.downloadOcrUrl(jobId, 'txt')}&token=${localStorage.getItem('auth_token') || ''}`}
                download
                className="btn-secondary py-1.5 px-3 text-xs"
              >
                <Download className="w-3.5 h-3.5" /> TXT
              </a>
              <a
                href={`${restorationApi.downloadOcrUrl(jobId, 'json')}&token=${localStorage.getItem('auth_token') || ''}`}
                download
                className="btn-secondary py-1.5 px-3 text-xs"
              >
                <Download className="w-3.5 h-3.5" /> JSON
              </a>
            </div>
          )}
        </div>

        <div className="p-6">
          {ocrError && (
            <div className="error-box mb-4">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {ocrError}
            </div>
          )}

          {ocrLoading ? (
            <div className="py-12 text-center text-ink-500">
              <Loader2 className="w-8 h-8 animate-spin mx-auto mb-3 text-ink-600" />
              <p className="text-sm font-medium">
                Transcribing historical document with Vision AI…
              </p>
              <p className="text-xs text-ink-400 mt-1">Deciphering cursive handwriting, antique typography, and character strokes</p>
            </div>
          ) : ocrData ? (
            <div className="space-y-4">
              {/* Vision AI Metadata Banner if present */}
              {(ocrData.summary || ocrData.detectedLanguage || ocrData.historicalEra) && (
                <div className="bg-amber-50/60 border border-amber-200/80 rounded-lg p-3.5 text-xs text-ink-800 space-y-2">
                  {ocrData.summary && (
                    <p className="font-medium text-amber-950">
                      <strong>Document Overview:</strong> {ocrData.summary}
                    </p>
                  )}
                  <div className="flex flex-wrap gap-4 text-ink-600 pt-0.5">
                    {ocrData.detectedLanguage && (
                      <span className="flex items-center gap-1">
                        <Globe className="w-3.5 h-3.5 text-amber-700" />
                        Language: <strong>{ocrData.detectedLanguage}</strong>
                      </span>
                    )}
                    {ocrData.documentType && (
                      <span className="flex items-center gap-1">
                        <BookOpen className="w-3.5 h-3.5 text-amber-700" />
                        Type: <strong>{ocrData.documentType}</strong>
                      </span>
                    )}
                    {ocrData.historicalEra && (
                      <span className="flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5 text-amber-700" />
                        Era: <strong>{ocrData.historicalEra}</strong>
                      </span>
                    )}
                  </div>
                </div>
              )}

              {/* OCR Stats Bar */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-parchment-50 p-3.5 rounded-lg border border-parchment-200 text-xs">
                <div>
                  <span className="text-ink-400">Confidence:</span>{' '}
                  <strong className="text-emerald-700 font-semibold">{ocrData.confidence}%</strong>
                </div>
                <div>
                  <span className="text-ink-400">Word Count:</span>{' '}
                  <strong className="text-ink-800">{ocrData.wordCount}</strong>
                </div>
                <div>
                  <span className="text-ink-400">Characters:</span>{' '}
                  <strong className="text-ink-800">{ocrData.characterCount}</strong>
                </div>
                <div>
                  <span className="text-ink-400">Lines:</span>{' '}
                  <strong className="text-ink-800">{ocrData.lineCount}</strong>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-400" />
                <input
                  type="text"
                  placeholder="Search in transcribed document text…"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="input-field pl-9 py-1.5 text-xs"
                />
              </div>

              {/* Formatted Text Box */}
              <div className="bg-white border border-parchment-200 rounded-lg p-5 max-h-96 overflow-y-auto font-serif text-sm text-ink-900 leading-relaxed whitespace-pre-wrap selection:bg-amber-100">
                {searchQuery ? (
                  filteredLines.length > 0 ? (
                    filteredLines.map((line, idx) => (
                      <p key={idx} className="mb-2">
                        {line}
                      </p>
                    ))
                  ) : (
                    <p className="text-ink-400 italic text-center py-4">No lines match "{searchQuery}"</p>
                  )
                ) : (
                  ocrData.text || <p className="text-ink-400 italic">No text recognized in document.</p>
                )}
              </div>
            </div>
          ) : (
            <div className="text-center py-10">
              <FileText className="w-10 h-10 text-parchment-400 mx-auto mb-3" />
              <p className="text-sm font-medium text-ink-700 mb-1">Text hasn't been extracted yet</p>
              <p className="text-xs text-ink-400 max-w-md mx-auto mb-5">
                Run Vision AI on this restored image to transcribe and extract text from historic manuscript strokes and printed characters.
              </p>
              <button
                onClick={handleExtractText}
                className="btn-primary inline-flex text-xs py-2 px-4 shadow-sm"
              >
                <Sparkles className="w-3.5 h-3.5" />
                Extract Text with AI
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Metrics */}
      <div className="card">
        <div className="card-header">
          <h2 className="section-title text-base">Quality Metrics</h2>
        </div>
        <div className="card-body">
          {metrics?.groundTruthAvailable ? (
            <div className="grid grid-cols-3 md:grid-cols-6 gap-4">
              <MetricBadge label="Accuracy" value={metrics.accuracy} />
              <MetricBadge label="Precision" value={metrics.precision} />
              <MetricBadge label="Recall" value={metrics.recall} />
              <MetricBadge label="F1 Score" value={metrics.f1Score} />
              <div className="text-center">
                <div className="text-2xl font-bold text-ink-900 tabular-nums">
                  {metrics.psnr?.toFixed(2)} dB
                </div>
                <div className="text-xs text-ink-400">PSNR</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-ink-900 tabular-nums">
                  {metrics.ssim?.toFixed(4)}
                </div>
                <div className="text-xs text-ink-400">SSIM</div>
              </div>
            </div>
          ) : (
            <div className="info-box">
              <Info className="w-4 h-4 shrink-0 text-blue-600" />
              <p className="text-sm">
                <strong>Ground truth unavailable.</strong> Quantitative restoration metrics (Accuracy, Precision,
                Recall, F1, PSNR, SSIM) cannot be calculated for this image. Upload a ground truth image
                when starting restoration to enable metric computation.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Downloads */}
      <div className="card">
        <div className="card-header"><h2 className="section-title text-base">Download</h2></div>
        <div className="card-body flex flex-wrap gap-3">
          {(['original', 'preprocessed', 'restored'] as const).map((type) => (
            <a
              key={type}
              href={downloadUrl(type)}
              download
              className="btn-secondary capitalize"
            >
              <Download className="w-4 h-4" />
              {type} Image
            </a>
          ))}
          {(reconstructedData || result.reconstructedUrl) && (
            <a
              href={downloadUrl('reconstructed')}
              download
              className="btn-secondary text-amber-900 bg-amber-50 border-amber-200 hover:bg-amber-100"
            >
              <Download className="w-4 h-4 text-amber-700" />
              Reconstructed Edition (PNG)
            </a>
          )}
          <a href={downloadUrl('all')} download className="btn-primary">
            <Download className="w-4 h-4" />
            Download All (ZIP + JSON + Metrics)
          </a>
        </div>
      </div>
    </div>
  );
}
