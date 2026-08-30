import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CheckCircle, Circle, Loader2, AlertCircle, XCircle, Cpu } from 'lucide-react';
import { restorationApi } from '@/api';
import type { Job } from '@/types';

const STAGES = [
  { label: 'Document Validated', min: 1, max: 10 },
  { label: 'Preprocessing', min: 11, max: 25 },
  { label: 'Model Loaded', min: 26, max: 45 },
  { label: 'AI Inference', min: 46, max: 65 },
  { label: 'Post-processing', min: 66, max: 80 },
  { label: 'Quality Evaluation', min: 81, max: 95 },
  { label: 'Completed', min: 96, max: 100 },
];

export default function RestorationWorkspace() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!jobId) return;
    let intervalId: ReturnType<typeof setInterval>;

    const poll = async () => {
      try {
        const res = await restorationApi.getStatus(jobId);
        setJob(res.data);
        if (res.data.status === 'COMPLETED') {
          clearInterval(intervalId);
          // Navigate to results after short delay
          setTimeout(() => navigate(`/results/${res.data.jobId}`), 800);
        } else if (res.data.status === 'FAILED') {
          clearInterval(intervalId);
        }
      } catch (err) {
        setError('Failed to fetch job status');
      }
    };

    poll(); // immediate
    intervalId = setInterval(poll, 800); // fast responsive polling (every 800ms)
    return () => clearInterval(intervalId);
  }, [jobId, navigate]);

  if (error) {
    return (
      <div className="p-8 max-w-xl fade-in">
        <div className="error-box">
          <AlertCircle className="w-5 h-5 shrink-0" />
          {error}
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-xl fade-in">
      <h1 className="page-title mb-2">AI Restoration in Progress</h1>
      {job && (
        <p className="text-sm text-ink-500 mb-8">
          Model: <strong>{job.modelName.toUpperCase()}</strong>
          {job.device && <> · <Cpu className="w-3.5 h-3.5 inline ml-1 mr-0.5" />{job.device}</>}
        </p>
      )}

      {job ? (
        <div className="card p-6 space-y-6">
          {/* Progress bar */}
          <div>
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-medium text-ink-700">{job.currentStage}</span>
              <span className="text-sm text-ink-500 tabular-nums">{job.progress}%</span>
            </div>
            <div className="progress-bar">
              <div className="progress-fill" style={{ width: `${job.progress}%` }} />
            </div>
          </div>

          {/* Stage checklist */}
          <div className="space-y-2">
            {STAGES.map(({ label, min, max }) => {
              const done = job.status === 'COMPLETED' || job.progress > max;
              const active = !done && job.status === 'PROCESSING' && job.progress >= min && job.progress <= max;
              return (
                <div key={label} className="flex items-center gap-3">
                  {done ? (
                    <CheckCircle className="w-5 h-5 text-green-600 shrink-0" />
                  ) : active ? (
                    <Loader2 className="w-5 h-5 text-blue-600 animate-spin shrink-0" />
                  ) : (
                    <Circle className="w-5 h-5 text-parchment-300 shrink-0" />
                  )}
                  <span className={`text-sm ${done ? 'text-ink-800 font-medium' : active ? 'text-blue-700 font-medium' : 'text-ink-400'}`}>
                    {label}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Failed state */}
          {job.status === 'FAILED' && (
            <div className="error-box mt-4">
              <XCircle className="w-5 h-5 shrink-0 text-red-600" />
              <div>
                <strong className="font-semibold">Restoration failed</strong>
                {job.errorMessage && <p className="text-xs mt-1 font-mono">{job.errorMessage}</p>}
                <button
                  onClick={() => navigate('/upload')}
                  className="btn-secondary text-xs mt-3"
                >
                  Try Again
                </button>
              </div>
            </div>
          )}

          {/* No fake progress note */}
          <p className="text-xs text-ink-400 text-center">
            Progress reflects actual backend processing state — not a timer.
          </p>
        </div>
      ) : (
        <div className="card p-8 flex items-center justify-center gap-3 text-ink-400">
          <Loader2 className="w-5 h-5 animate-spin" />
          <span className="text-sm">Loading job status…</span>
        </div>
      )}
    </div>
  );
}
