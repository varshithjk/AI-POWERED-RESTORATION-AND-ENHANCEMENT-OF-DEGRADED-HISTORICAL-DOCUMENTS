import React, { useEffect, useState } from 'react';
import { Cpu, CheckCircle, XCircle, AlertCircle, Loader2 } from 'lucide-react';
import { modelsApi } from '@/api';
import { getApiError } from '@/api/client';
import type { ModelRegistry } from '@/types';

export default function AdminModels() {
  const [models, setModels] = useState<ModelRegistry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [updating, setUpdating] = useState<string | null>(null);

  const load = () => {
    modelsApi.list()
      .then((res) => setModels(res.data))
      .catch((err) => setError(getApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const toggleStatus = async (model: ModelRegistry) => {
    const newStatus = model.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE';
    setUpdating(model.id);
    try {
      await modelsApi.updateStatus(model.id, newStatus);
      load();
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setUpdating(null);
    }
  };

  return (
    <div className="p-8 max-w-4xl fade-in">
      <h1 className="page-title mb-2">Model Registry</h1>
      <p className="text-sm text-ink-500 mb-8">Manage AI model checkpoints and activation status</p>

      {error && (
        <div className="error-box mb-4">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card p-8 flex items-center justify-center gap-2 text-ink-400">
          <Loader2 className="w-5 h-5 animate-spin" />
          <span className="text-sm">Loading models…</span>
        </div>
      ) : (
        <div className="space-y-4">
          {models.map((model) => (
            <div key={model.id} className="card p-5">
              <div className="flex items-start gap-4">
                <div className="w-10 h-10 rounded-xl bg-ink-100 flex items-center justify-center shrink-0">
                  <Cpu className="w-5 h-5 text-ink-600" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-1">
                    <h2 className="font-semibold text-ink-900">{model.name.toUpperCase()} v{model.version}</h2>
                    <span className={`badge ${
                      model.status === 'ACTIVE' ? 'badge-success' :
                      model.status === 'TRAINING' ? 'badge-info' : 'badge-neutral'
                    }`}>
                      {model.status}
                    </span>
                  </div>
                  <p className="text-sm text-ink-500 mb-3">{model.description}</p>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                    {model.dataset && (
                      <div>
                        <div className="text-ink-400">Dataset</div>
                        <div className="font-medium text-ink-700">{model.dataset}</div>
                      </div>
                    )}
                    {model.epochs && (
                      <div>
                        <div className="text-ink-400">Epochs</div>
                        <div className="font-medium text-ink-700">{model.epochs}</div>
                      </div>
                    )}
                    {model.batchSize && (
                      <div>
                        <div className="text-ink-400">Batch Size</div>
                        <div className="font-medium text-ink-700">{model.batchSize}</div>
                      </div>
                    )}
                    <div>
                      <div className="text-ink-400">Checkpoint</div>
                      <div className="font-medium text-ink-700 truncate">
                        {model.checkpointPath ? '✓ Found' : '✗ Missing'}
                      </div>
                    </div>
                  </div>

                  {model.metrics && Object.keys(model.metrics).length > 0 && (
                    <div className="mt-3 flex gap-4">
                      {Object.entries(model.metrics).map(([k, v]) => (
                        <div key={k} className="text-xs">
                          <span className="text-ink-400">{k}: </span>
                          <span className="font-medium text-ink-700">{typeof v === 'number' ? v.toFixed(4) : v}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <button
                  onClick={() => toggleStatus(model)}
                  disabled={!!updating || model.status === 'TRAINING'}
                  className={model.status === 'ACTIVE' ? 'btn-danger text-xs py-2' : 'btn-primary text-xs py-2'}
                >
                  {updating === model.id ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : model.status === 'ACTIVE' ? (
                    <XCircle className="w-3.5 h-3.5" />
                  ) : (
                    <CheckCircle className="w-3.5 h-3.5" />
                  )}
                  {model.status === 'ACTIVE' ? 'Deactivate' : 'Activate'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
