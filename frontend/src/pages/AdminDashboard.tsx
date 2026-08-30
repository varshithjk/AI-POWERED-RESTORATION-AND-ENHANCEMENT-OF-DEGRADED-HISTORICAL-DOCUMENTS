import React, { useEffect, useState } from 'react';
import { Users, FileImage, CheckCircle, AlertCircle, Clock, Cpu, TrendingUp } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { adminApi } from '@/api';
import { getApiError } from '@/api/client';
import type { AdminStatistics } from '@/types';

export default function AdminDashboard() {
  const [stats, setStats] = useState<AdminStatistics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    adminApi.statistics()
      .then((res) => setStats(res.data))
      .catch((err) => setError(getApiError(err)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-ink-400 text-sm">Loading platform statistics…</div>;
  if (error) return (
    <div className="p-8">
      <div className="error-box">
        <AlertCircle className="w-4 h-4 shrink-0" />
        {error}
      </div>
    </div>
  );

  const modelChartData = stats ? Object.entries(stats.modelUsage).map(([name, count]) => ({
    name: name.toUpperCase(),
    jobs: count,
  })) : [];

  return (
    <div className="p-8 max-w-6xl fade-in">
      <div className="mb-8">
        <h1 className="page-title">Admin Dashboard</h1>
        <p className="text-sm text-ink-500 mt-1">Real-time platform statistics from MongoDB aggregation</p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
        {[
          { label: 'Users', value: stats?.totalUsers ?? '—', icon: Users, color: 'text-blue-500' },
          { label: 'Documents', value: stats?.totalDocuments ?? '—', icon: FileImage, color: 'text-parchment-600' },
          { label: 'Completed', value: stats?.completedJobs ?? '—', icon: CheckCircle, color: 'text-green-500' },
          { label: 'Failed', value: stats?.failedJobs ?? '—', icon: AlertCircle, color: 'text-red-500' },
          { label: 'Processing', value: stats?.processingJobs ?? '—', icon: Clock, color: 'text-blue-400' },
          {
            label: 'Avg Time',
            value: stats?.avgProcessingTime ? `${stats.avgProcessingTime.toFixed(1)}s` : '—',
            icon: TrendingUp,
            color: 'text-violet-500',
          },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="metric-card">
            <Icon className={`w-5 h-5 ${color} mb-1`} />
            <div className="metric-value text-2xl">{value}</div>
            <div className="metric-label">{label}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Model usage chart */}
        <div className="card p-5">
          <h2 className="section-title text-base mb-4">Model Usage (Completed Jobs)</h2>
          {modelChartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={modelChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0ece4" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="jobs" fill="#282821" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="text-center text-ink-400 text-sm py-8">No completed jobs yet</div>
          )}
        </div>

        {/* Recent jobs */}
        <div className="card">
          <div className="card-header"><h2 className="section-title text-base">Recent Jobs</h2></div>
          <div className="divide-y divide-parchment-50">
            {(stats?.recentJobs ?? []).map((job) => (
              <div key={job.jobId} className="px-4 py-3 flex items-center gap-3">
                <Cpu className="w-4 h-4 text-parchment-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-medium text-ink-800 truncate">
                    {job.modelName?.toUpperCase() ?? 'Unknown'} · Job {job.jobId.slice(-8)}
                  </div>
                  <div className="text-xs text-ink-400">
                    {job.createdAt ? new Date(job.createdAt).toLocaleString() : ''}
                  </div>
                </div>
                <div>
                  <span className={`badge ${
                    job.status === 'COMPLETED' ? 'badge-success' :
                    job.status === 'FAILED' ? 'badge-error' :
                    job.status === 'PROCESSING' ? 'badge-info' : 'badge-neutral'
                  }`}>{job.status}</span>
                  {job.status === 'PROCESSING' && (
                    <div className="text-xs text-ink-400 mt-0.5 text-right">{job.progress}%</div>
                  )}
                </div>
              </div>
            ))}
            {!stats?.recentJobs?.length && (
              <div className="px-4 py-8 text-center text-sm text-ink-400">No jobs yet</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
