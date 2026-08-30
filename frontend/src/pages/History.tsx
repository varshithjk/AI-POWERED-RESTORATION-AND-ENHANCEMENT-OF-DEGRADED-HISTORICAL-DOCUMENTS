import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Eye, Trash2, FileImage, AlertCircle, ChevronLeft, ChevronRight, FileText, RefreshCw, Upload } from 'lucide-react';
import { documentsApi } from '@/api';
import { getApiError, getImageUrl } from '@/api/client';
import type { Document } from '@/types';

const STATUS_BADGE: Record<string, string> = {
  COMPLETED: 'badge-success',
  FAILED: 'badge-error',
  PROCESSING: 'badge-info',
  QUEUED: 'badge-warning',
  VALIDATED: 'badge-neutral',
  UPLOADED: 'badge-neutral',
  PREPROCESSING: 'badge-info',
};

export default function History() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const PAGE_SIZE = 15;

  const load = async (p = page) => {
    try {
      const res = await documentsApi.list(p, PAGE_SIZE);
      setDocs(res.data.documents);
      setTotal(res.data.total);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [page]);

  // Auto-refresh if any doc is currently processing
  useEffect(() => {
    const hasProcessing = docs.some(d => ['QUEUED', 'PROCESSING', 'PREPROCESSING', 'VALIDATING'].includes(d.status));
    if (!hasProcessing) return;

    const interval = setInterval(() => {
      load();
    }, 3000);

    return () => clearInterval(interval);
  }, [docs]);

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this document? This cannot be undone.')) return;
    try {
      await documentsApi.delete(id);
      load();
    } catch (err) {
      setError(getApiError(err));
    }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="p-8 max-w-5xl fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Document & Restoration History</h1>
          <p className="text-sm text-ink-500 mt-1">
            {total} total records · Page {page} of {totalPages || 1}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => { setLoading(true); load(); }}
            className="btn-secondary text-xs py-2 px-3 flex items-center gap-1.5"
            title="Refresh history"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <Link to="/upload" className="btn-primary text-xs py-2 px-3 flex items-center gap-1.5">
            <Upload className="w-3.5 h-3.5" />
            New Restoration
          </Link>
        </div>
      </div>

      {error && (
        <div className="error-box mb-4">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-parchment-100 bg-parchment-50">
                <th className="text-left px-4 py-3 font-medium text-ink-500 text-xs">Document</th>
                <th className="text-left px-4 py-3 font-medium text-ink-500 text-xs">Dimensions</th>
                <th className="text-left px-4 py-3 font-medium text-ink-500 text-xs">Size</th>
                <th className="text-left px-4 py-3 font-medium text-ink-500 text-xs">Status</th>
                <th className="text-left px-4 py-3 font-medium text-ink-500 text-xs">Date</th>
                <th className="text-right px-4 py-3 font-medium text-ink-500 text-xs">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-parchment-50">
              {loading && docs.length === 0 ? (
                <tr><td colSpan={6} className="text-center px-4 py-10 text-ink-400">Loading history…</td></tr>
              ) : docs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center px-4 py-16 text-ink-400">
                    <FileImage className="w-12 h-12 mx-auto mb-3 text-parchment-300" />
                    <p className="text-base font-medium text-ink-700">No documents in history yet</p>
                    <p className="text-xs text-ink-400 mt-1 max-w-sm mx-auto">
                      Upload a degraded historical manuscript, book scan, or archive document to begin AI restoration and text extraction.
                    </p>
                    <Link to="/upload" className="btn-primary mt-4 inline-flex text-xs py-2 px-4 shadow-sm">
                      Upload First Document
                    </Link>
                  </td>
                </tr>
              ) : (
                docs.map((doc) => (
                  <tr key={doc.id} className="hover:bg-parchment-50/60 transition-colors">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-parchment-100 border border-parchment-200 flex items-center justify-center shrink-0 overflow-hidden">
                          <FileImage className="w-5 h-5 text-ink-400" />
                        </div>
                        <div className="min-w-0">
                          <div className="font-medium text-ink-800 max-w-xs truncate" title={doc.filename}>
                            {doc.filename}
                          </div>
                          <div className="text-[11px] text-ink-400 font-mono">
                            ID: {doc.id.slice(-8)}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-ink-500 text-xs">
                      {doc.width && doc.height ? `${doc.width} × ${doc.height} px` : '—'}
                    </td>
                    <td className="px-4 py-3 text-ink-500 text-xs">
                      {(doc.fileSize / 1024).toFixed(0)} KB
                    </td>
                    <td className="px-4 py-3">
                      <span className={`badge ${STATUS_BADGE[doc.status] ?? 'badge-neutral'}`}>
                        {doc.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-ink-500 text-xs">
                      {new Date(doc.createdAt).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        {doc.status === 'COMPLETED' ? (
                          <>
                            <Link
                              to={`/results/${doc.id}`}
                              className="btn-secondary py-1 px-2.5 text-xs flex items-center gap-1 hover:bg-ink-50 hover:text-ink-900"
                              title="View restoration and OCR results"
                            >
                              <Eye className="w-3.5 h-3.5" />
                              Results
                            </Link>
                            <Link
                              to={`/results/${doc.id}`}
                              className="p-1.5 rounded hover:bg-parchment-100 text-ink-500 hover:text-ink-800"
                              title="Extract Text (OCR)"
                            >
                              <FileText className="w-4 h-4 text-emerald-700" />
                            </Link>
                          </>
                        ) : ['PROCESSING', 'QUEUED', 'PREPROCESSING'].includes(doc.status) ? (
                          <span className="text-xs text-blue-600 font-medium px-2">Processing…</span>
                        ) : (
                          <Link
                            to="/upload"
                            className="text-xs text-ink-600 hover:underline px-2"
                          >
                            Restore
                          </Link>
                        )}
                        <button
                          onClick={() => handleDelete(doc.id)}
                          className="p-1.5 rounded hover:bg-red-50 text-ink-400 hover:text-red-600 transition-colors"
                          title="Delete document"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-parchment-100 bg-parchment-50/50">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="btn-secondary py-1 px-3 text-xs"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev
            </button>
            <span className="text-xs text-ink-500">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="btn-secondary py-1 px-3 text-xs"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
