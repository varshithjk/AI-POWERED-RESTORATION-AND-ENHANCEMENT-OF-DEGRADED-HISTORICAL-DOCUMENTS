// TypeScript types mirroring backend Pydantic schemas

export type UserRole = 'USER' | 'RESEARCHER' | 'ADMIN';
export type DocumentStatus = 'UPLOADED' | 'VALIDATING' | 'VALIDATED' | 'PREPROCESSING' | 'QUEUED' | 'PROCESSING' | 'EVALUATING' | 'COMPLETED' | 'FAILED';
export type JobStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
export type ModelStatus = 'ACTIVE' | 'INACTIVE' | 'TRAINING';
export type ExperimentStatus = 'RUNNING' | 'COMPLETED' | 'FAILED';
export type ModelName = 'rnet' | 'unet' | 'snet' | 'compare_all';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  createdAt: string;
}

export interface AuthToken {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Document {
  id: string;
  userId: string;
  filename: string;
  mimeType: string;
  fileSize: number;
  width?: number;
  height?: number;
  channels?: number;
  status: DocumentStatus;
  createdAt: string;
  updatedAt: string;
}

export interface DocumentList {
  documents: Document[];
  total: number;
  page: number;
  pageSize: number;
}

export interface PreprocessingConfig {
  grayscale: boolean;
  noiseReduction: boolean;
  noiseMethod: 'gaussian' | 'median' | 'bilateral';
  contrastEnhancement: boolean;
  contrastMethod: 'CLAHE' | 'histogram_eq';
  claheClipLimit: number;
  claheTileGridSize: number;
  normalization: boolean;
  backgroundCorrection: boolean;
  tileSize: number;
  tileOverlap: number;
  batchSize?: number;
  seed?: number;
  clarityEnhancement?: boolean;
}

export interface RestorationRequest {
  documentId: string;
  model: ModelName;
  preprocessing: PreprocessingConfig;
  groundTruthDocumentId?: string;
}

export interface Job {
  jobId: string;
  documentId: string;
  modelName: string;
  status: JobStatus;
  progress: number;
  currentStage: string;
  device?: string;
  errorMessage?: string;
  startedAt?: string;
  completedAt?: string;
  processingTime?: number;
  createdAt: string;
}

export interface Result {
  id: string;
  jobId: string;
  documentId: string;
  userId: string;
  modelName: string;
  modelVersion: string;
  inputWidth: number;
  inputHeight: number;
  outputWidth: number;
  outputHeight: number;
  originalUrl: string;
  preprocessedUrl?: string;
  restoredUrl: string;
  reconstructedUrl?: string;
  createdAt: string;
}

export interface ReconstructionResult {
  reconstructedUrl: string;
  width: number;
  height: number;
  theme: string;
  lineCount: number;
  status: string;
}

export interface Metrics {
  id: string;
  jobId: string;
  documentId: string;
  modelName: string;
  groundTruthAvailable: boolean;
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1Score?: number;
  psnr?: number;
  ssim?: number;
  createdAt: string;
}

export interface OCRResult {
  text: string;
  wordCount: number;
  characterCount: number;
  lineCount: number;
  confidence: number;
  engine?: string;
  detectedLanguage?: string;
  documentType?: string;
  historicalEra?: string;
  summary?: string;
  notes?: string;
  lines: string[];
  status: string;
  error?: string;
}

export interface DegradationAnalysis {
  brightness: number;
  contrast: number;
  noiseLevel: number;
  blurLevel: number;
  backgroundVariation: number;
  textBackgroundSeparation: number;
  fadedText: 'LOW' | 'MEDIUM' | 'HIGH';
  noiseEstimate: 'LOW' | 'MEDIUM' | 'HIGH';
  contrastEstimate: 'LOW' | 'MEDIUM' | 'HIGH';
  blurEstimate: 'LOW' | 'MEDIUM' | 'HIGH';
  illuminationVariation: 'LOW' | 'MEDIUM' | 'HIGH';
}

export interface ModelRegistry {
  id: string;
  name: string;
  version: string;
  description: string;
  status: ModelStatus;
  checkpointPath?: string;
  dataset?: string;
  trainingSplit?: string;
  epochs?: number;
  batchSize?: number;
  metrics?: Record<string, number>;
  createdAt: string;
  updatedAt: string;
}

export interface Experiment {
  id: string;
  name: string;
  modelName: string;
  modelVersion: string;
  dataset: string;
  status: ExperimentStatus;
  trainSplit: number;
  testSplit: number;
  batchSize: number;
  epochs: number;
  learningRate: number;
  optimizer: string;
  lossFunction: string;
  createdAt: string;
  completedAt?: string;
}

export interface ExperimentMetric {
  id: string;
  experimentId: string;
  epoch: number;
  trainingLoss: number;
  validationLoss: number;
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1Score?: number;
  psnr?: number;
  ssim?: number;
  createdAt: string;
}

export interface AdminStatistics {
  totalUsers: number;
  totalDocuments: number;
  completedJobs: number;
  failedJobs: number;
  processingJobs: number;
  avgProcessingTime?: number;
  modelUsage: Record<string, number>;
  recentJobs: Array<{
    jobId: string;
    modelName: string;
    status: string;
    progress: number;
    createdAt: string;
  }>;
}
