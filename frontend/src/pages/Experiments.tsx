import React, { useEffect, useState } from 'react';
import { Plus, FlaskConical, CheckCircle, Loader2, XCircle, Clock, AlertCircle } from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { experimentsApi } from '@/api';
import { getApiError } from '@/api/client';
import type { Experiment, ExperimentMetric } from '@/types';

export default function Experiments() {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [selectedExp, setSelectedExp] = useState<Experiment | null>(null);
  const [expMetrics, setExpMetrics] = useState<ExperimentMetric[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    experimentsApi.list()
      .then((res) => setExperiments(res.data))
      .catch((err) => setError(getApiError(err)))
      .finally(() => setLoading(false));
  }, []);

  const handleSelectExp = async (exp: Experiment) => {
    setSelectedExp(exp);
    try {
      const res = await experimentsApi.getMetrics(exp.id);
      setExpMetrics(res.data);
    } catch {
      setExpMetrics([]);
    }
  };

  const statusIcon = (status: string) => {
    if (status === 'COMPLETED') return <CheckCircle className="w-4 h-4 text-green-500" />;
    if (status === 'FAILED') return <XCircle className="w-4 h-4 text-red-500" />;
    return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
  };

  return (
    <div className="p-8 max-w-6xl fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">Research Experiments</h1>
          <p className="text-sm text-ink-500 mt-1">Training runs and model evaluation</p>
        </div>
      </div>

      {error && (
        <div className="error-box mb-4">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Experiments list */}
        <div className="card">
          <div className="card-header">
            <h2 className="section-title text-sm">Experiments</h2>
          </div>
          {loading ? (
            <div className="p-4 text-center text-ink-400 text-sm">Loading…</div>
          ) : experiments.length === 0 ? (
            <div className="p-8 text-center">
              <FlaskConical className="w-8 h-8 text-parchment-300 mx-auto mb-2" />
              <p className="text-sm text-ink-400">No experiments yet</p>
              <p className="text-xs text-ink-300 mt-1">Use the training scripts to create experiments</p>
            </div>
          ) : (
            <div className="divide-y divide-parchment-50">
              {experiments.map((exp) => (
                <button
                  key={exp.id}
                  onClick={() => handleSelectExp(exp)}
                  className={`w-full text-left px-4 py-3 hover:bg-parchment-50 transition-colors ${
                    selectedExp?.id === exp.id ? 'bg-parchment-100' : ''
                  }`}
                >
                  <div className="flex items-start gap-2">
                    {statusIcon(exp.status)}
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-ink-800 truncate">{exp.name}</div>
                      <div className="text-xs text-ink-400">{exp.modelName.toUpperCase()} · {exp.dataset}</div>
                      <div className="text-xs text-ink-300 mt-0.5">
                        {exp.epochs} epochs · lr {exp.learningRate}
                      </div>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Experiment detail */}
        <div className="lg:col-span-2">
          {selectedExp ? (
            <div className="space-y-4">
              <div className="card p-5">
                <h2 className="section-title text-base mb-3">{selectedExp.name}</h2>
                <div className="grid grid-cols-3 gap-3 text-sm">
                  {[
                    ['Model', selectedExp.modelName.toUpperCase()],
                    ['Dataset', selectedExp.dataset],
                    ['Status', selectedExp.status],
                    ['Epochs', selectedExp.epochs],
                    ['Batch Size', selectedExp.batchSize],
                    ['Learning Rate', selectedExp.learningRate],
                    ['Optimizer', selectedExp.optimizer],
                    ['Loss', selectedExp.lossFunction],
                    ['Train/Test', `${Math.round(selectedExp.trainSplit * 100)}/${Math.round(selectedExp.testSplit * 100)}`],
                  ].map(([label, value]) => (
                    <div key={label as string}>
                      <div className="text-xs text-ink-400">{label}</div>
                      <div className="font-medium text-ink-800">{value}</div>
                    </div>
                  ))}
                </div>
              </div>

              {expMetrics.length > 0 ? (
                <div className="card p-5">
                  <h3 className="font-semibold text-ink-900 mb-4 text-sm">Training & Validation Loss</h3>
                  <ResponsiveContainer width="100%" height={250}>
                    <LineChart data={expMetrics}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f0ece4" />
                      <XAxis dataKey="epoch" tick={{ fontSize: 11 }} label={{ value: 'Epoch', position: 'insideBottom', offset: -2, fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Line type="monotone" dataKey="trainingLoss" name="Train Loss" stroke="#1a1a16" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="validationLoss" name="Val Loss" stroke="#dba04e" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="card p-8 text-center">
                  <Clock className="w-8 h-8 text-parchment-300 mx-auto mb-2" />
                  <p className="text-sm text-ink-400">No per-epoch metrics available for this experiment yet.</p>
                </div>
              )}
            </div>
          ) : (
            <div className="card p-12 text-center text-ink-400">
              <FlaskConical className="w-10 h-10 mx-auto mb-3 text-parchment-300" />
              <p className="text-sm">Select an experiment to view training metrics</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
