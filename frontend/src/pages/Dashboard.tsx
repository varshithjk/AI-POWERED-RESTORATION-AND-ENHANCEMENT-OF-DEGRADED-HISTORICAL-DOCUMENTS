import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Upload, CheckCircle, Clock, AlertCircle, Cpu, FileImage, TrendingUp } from 'lucide-react';
import { documentsApi, healthApi } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import type { Document } from '@/types';

export default function Dashboard() {
  const { user } = useAuth();
  const [docs, setDocs] = useState<Document[]>([]);
  const [stats, setStats] = useState({ total: 0, completed: 0, processing: 0, failed: 0 });
  const [device, setDevice] = useState<string>('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [docsRes, healthRes] = await Promise.all([
          documentsApi.list(1, 5),
          healthApi.check().catch(() => ({ data: { device: 'Unknown' } })),
        ]);
        const all = docsRes.data.documents;
        setDocs(all);
        setStats({
          total: docsRes.data.total,
          completed: all.filter((d) => d.status === 'COMPLETED').length,
          processing: all.filter((d) => ['PROCESSING', 'QUEUED', 'PREPROCESSING'].includes(d.status)).length,
          failed: all.filter((d) => d.status === 'FAILED').length,
        });
        setDevice(healthRes.data.device);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const statusBadge = (status: string) => {
    const map: Record<string, string> = {
      COMPLETED: 'badge-success',
      FAILED: 'badge-error',
      PROCESSING: 'badge-info',
      QUEUED: 'badge-warning',
      VALIDATED: 'badge-neutral',
      UPLOADED: 'badge-neutral',
    };
    return <span className={`badge ${map[status] ?? 'badge-neutral'}`}>{status}</span>;
  };

  return (
    <div className="p-8 max-w-6xl fade-in">
      <div className="mb-8">
        <h1 className="page-title">Dashboard</h1>
        <p className="text-ink-500 text-sm mt-1">Welcome back, {user?.name}</p>
        {device && (
          <div className="inline-flex items-center gap-1.5 mt-2 text-xs text-ink-400">
            <Cpu className="w-3.5 h-3.5" />
            Inference device: <strong className="text-ink-600">{device}</strong>
          </div>
        )}
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="metric-card">
          <FileImage className="w-5 h-5 text-ink-400 mb-1" />
          <div className="metric-value">{loading ? '—' : stats.total}</div>
          <div className="metric-label">Total Documents</div>
        </div>
        <div className="metric-card">
          <CheckCircle className="w-5 h-5 text-green-500 mb-1" />
          <div className="metric-value">{loading ? '—' : stats.completed}</div>
          <div className="metric-label">Completed</div>
        </div>
        <div className="metric-card">
          <Clock className="w-5 h-5 text-blue-500 mb-1" />
          <div className="metric-value">{loading ? '—' : stats.processing}</div>
          <div className="metric-label">Processing</div>
        </div>
        <div className="metric-card">
          <AlertCircle className="w-5 h-5 text-red-500 mb-1" />
          <div className="metric-value">{loading ? '—' : stats.failed}</div>
          <div className="metric-label">Failed</div>
        </div>
      </div>

      {/* Quick action */}
      <div className="card p-6 border-2 border-dashed border-parchment-300 bg-parchment-50/50 mb-8 flex flex-col sm:flex-row items-center gap-4">
        <div className="flex-1">
          <h2 className="font-semibold text-ink-900 mb-1">Upload a Historical Document</h2>
          <p className="text-sm text-ink-500">Upload a JPG, PNG, or TIFF document to begin AI-powered restoration.</p>
        </div>
        <Link to="/upload" className="btn-primary shrink-0">
          <Upload className="w-4 h-4" />
          New Restoration
        </Link>
      </div>

      {/* Recent documents */}
      <div className="card">
        <div className="card-header flex items-center justify-between">
          <h2 className="section-title">Recent Documents</h2>
          <Link to="/history" className="text-xs text-ink-500 hover:text-ink-700 font-medium">
            View all →
          </Link>
        </div>
        {loading ? (
          <div className="card-body text-center text-ink-400 text-sm py-8">Loading…</div>
        ) : docs.length === 0 ? (
          <div className="card-body text-center text-ink-400 text-sm py-8">
            No documents yet. <Link to="/upload" className="text-ink-700 underline">Upload your first document</Link>
          </div>
        ) : (
          <div className="divide-y divide-parchment-100">
            {docs.map((doc) => (
              <div key={doc.id} className="px-6 py-4 flex items-center gap-4">
                <FileImage className="w-8 h-8 text-parchment-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-ink-800 truncate">{doc.filename}</div>
                  <div className="text-xs text-ink-400">
                    {doc.width && doc.height ? `${doc.width}×${doc.height}` : ''} ·{' '}
                    {(doc.fileSize / 1024).toFixed(0)} KB ·{' '}
                    {new Date(doc.createdAt).toLocaleDateString()}
                  </div>
                </div>
                {statusBadge(doc.status)}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
