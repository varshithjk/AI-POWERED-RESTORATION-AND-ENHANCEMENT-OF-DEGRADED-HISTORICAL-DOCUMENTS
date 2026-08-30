import { apiClient } from './client';
import type {
  AuthToken, User, Document, DocumentList, PreprocessingConfig,
  Job, Result, Metrics, OCRResult, ReconstructionResult, DegradationAnalysis, ModelRegistry,
  Experiment, ExperimentMetric, AdminStatistics, ModelName
} from '@/types';

// ─── Auth ──────────────────────────────────────────────────────────────────

export const authApi = {
  register: (name: string, email: string, password: string, role = 'USER') =>
    apiClient.post<AuthToken>('/api/auth/register', { name, email, password, role }),
  
  login: (email: string, password: string) =>
    apiClient.post<AuthToken>('/api/auth/login', { email, password }),

  firebaseSync: (data: { email: string; name?: string; uid?: string; idToken?: string; role?: string }) =>
    apiClient.post<AuthToken>('/api/auth/firebase', data),
  
  logout: () => apiClient.post('/api/auth/logout'),
  
  me: () => apiClient.get<User>('/api/auth/me'),
};

// ─── Documents ─────────────────────────────────────────────────────────────

export const documentsApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiClient.post<Document>('/api/documents/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  
  list: (page = 1, pageSize = 20, status?: string) =>
    apiClient.get<DocumentList>('/api/documents', { params: { page, pageSize, status } }),
  
  get: (id: string) => apiClient.get<Document>(`/api/documents/${id}`),
  
  analyze: (id: string) => apiClient.get<DegradationAnalysis>(`/api/documents/${id}/analyze`),
  
  delete: (id: string) => apiClient.delete(`/api/documents/${id}`),
};

// ─── Restoration ───────────────────────────────────────────────────────────

export const restorationApi = {
  start: (documentId: string, model: ModelName, preprocessing: PreprocessingConfig, groundTruthDocumentId?: string) =>
    apiClient.post<Job>('/api/restoration', { documentId, model, preprocessing, groundTruthDocumentId }),
  
  compareAll: (documentId: string, preprocessing: PreprocessingConfig) =>
    apiClient.post<Job[]>('/api/restoration/compare', { documentId, model: 'compare_all', preprocessing }),
  
  getStatus: (jobId: string) =>
    apiClient.get<Job>(`/api/restoration/${jobId}/status`),
  
  getResult: (jobId: string) =>
    apiClient.get<Result>(`/api/restoration/${jobId}/result`),
  
  getMetrics: (jobId: string) =>
    apiClient.get<Metrics>(`/api/restoration/${jobId}/metrics`),
  
  downloadUrl: (jobId: string, type: 'original' | 'preprocessed' | 'restored' | 'reconstructed' | 'all') =>
    `${apiClient.defaults.baseURL || ''}/api/restoration/${jobId}/download?file_type=${type}`,

  extractText: (jobId: string, lang = 'eng', engine = 'auto', refresh = false, apiKey?: string) => {
    let url = `/api/restoration/${jobId}/ocr?lang=${lang}&engine=${engine}&refresh=${refresh}`;
    if (apiKey) url += `&api_key=${encodeURIComponent(apiKey)}`;
    return apiClient.post<OCRResult>(url);
  },

  reconstruct: (jobId: string, theme: 'parchment' | 'clean_white' = 'parchment', customText?: string) =>
    apiClient.post<ReconstructionResult>(`/api/restoration/${jobId}/reconstruct?theme=${theme}`, { custom_text: customText }),

  downloadOcrUrl: (jobId: string, format: 'txt' | 'json' = 'txt') =>
    `${apiClient.defaults.baseURL || ''}/api/restoration/${jobId}/ocr/download?format=${format}`,
};

// ─── Models ────────────────────────────────────────────────────────────────

export const modelsApi = {
  list: () => apiClient.get<ModelRegistry[]>('/api/models'),
  get: (id: string) => apiClient.get<ModelRegistry>(`/api/models/${id}`),
  updateStatus: (id: string, status: string) =>
    apiClient.put<ModelRegistry>(`/api/models/${id}`, { status }),
};

// ─── Experiments ───────────────────────────────────────────────────────────

export const experimentsApi = {
  create: (data: Partial<Experiment> & { name: string; modelName: string; dataset: string }) =>
    apiClient.post<Experiment>('/api/experiments', data),
  
  list: () => apiClient.get<Experiment[]>('/api/experiments'),
  
  get: (id: string) => apiClient.get<Experiment>(`/api/experiments/${id}`),
  
  getMetrics: (id: string) => apiClient.get<ExperimentMetric[]>(`/api/experiments/${id}/metrics`),
};

// ─── Admin ─────────────────────────────────────────────────────────────────

export const adminApi = {
  statistics: () => apiClient.get<AdminStatistics>('/api/admin/statistics'),
};

// ─── Health ────────────────────────────────────────────────────────────────

export const healthApi = {
  check: () => apiClient.get<{ status: string; version: string; device: string }>('/api/health'),
};
