"""
Pydantic schemas for API request/response validation.
These are separate from MongoDB document models.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.models.documents import (
    UserRole,
    DocumentStatus,
    JobStatus,
    ModelStatus,
    ExperimentStatus,
)


# ─── Utilities ────────────────────────────────────────────────────────────────

class PyObjectId(str):
    """String representation of MongoDB ObjectId for JSON serialization."""
    pass


# ─── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)
    role: UserRole = UserRole.USER


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class FirebaseAuthRequest(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    uid: Optional[str] = None
    idToken: Optional[str] = None
    role: Optional[UserRole] = UserRole.USER


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: UserRole
    createdAt: datetime

    class Config:
        from_attributes = True


# ─── Documents ────────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: str
    userId: str
    filename: str
    mimeType: str
    fileSize: int
    width: Optional[int] = None
    height: Optional[int] = None
    channels: Optional[int] = None
    status: DocumentStatus
    createdAt: datetime
    updatedAt: datetime


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    pageSize: int


# ─── Preprocessing Config ─────────────────────────────────────────────────────

class PreprocessingConfig(BaseModel):
    grayscale: bool = True
    noiseReduction: bool = True
    noiseMethod: str = "median"  # gaussian, median, bilateral
    contrastEnhancement: bool = True
    contrastMethod: str = "CLAHE"  # CLAHE, histogram_eq
    claheClipLimit: float = 2.0
    claheTileGridSize: int = 8
    normalization: bool = True
    backgroundCorrection: bool = True
    tileSize: int = 512
    tileOverlap: int = 64
    batchSize: int = 4
    seed: int = 42
    clarityEnhancement: bool = True


# ─── Restoration ──────────────────────────────────────────────────────────────

class RestorationRequest(BaseModel):
    documentId: str
    model: str = Field(..., description="rnet | unet | snet | compare_all")
    preprocessing: PreprocessingConfig = Field(default_factory=PreprocessingConfig)
    groundTruthDocumentId: Optional[str] = None

    @field_validator("model")
    @classmethod
    def validate_model(cls, v: str) -> str:
        allowed = {"rnet", "unet", "snet", "compare_all"}
        if v.lower() not in allowed:
            raise ValueError(f"Model must be one of: {allowed}")
        return v.lower()


class JobStatusResponse(BaseModel):
    jobId: str
    documentId: str
    modelName: str
    status: JobStatus
    progress: int
    currentStage: str
    device: Optional[str] = None
    errorMessage: Optional[str] = None
    startedAt: Optional[datetime] = None
    completedAt: Optional[datetime] = None
    processingTime: Optional[float] = None
    createdAt: datetime


class ResultResponse(BaseModel):
    id: str
    jobId: str
    documentId: str
    userId: str
    modelName: str
    modelVersion: str
    inputWidth: int
    inputHeight: int
    outputWidth: int
    outputHeight: int
    # URLs (not raw filesystem paths)
    originalUrl: str
    preprocessedUrl: Optional[str] = None
    restoredUrl: str
    reconstructedUrl: Optional[str] = None
    createdAt: datetime


class MetricsResponse(BaseModel):
    id: str
    jobId: str
    documentId: str
    modelName: str
    groundTruthAvailable: bool
    # Only present when groundTruthAvailable is True
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1Score: Optional[float] = None
    psnr: Optional[float] = None
    ssim: Optional[float] = None
    createdAt: datetime


class ReconstructionResponse(BaseModel):
    reconstructedUrl: str
    width: int
    height: int
    theme: str
    lineCount: int
    status: str = "success"


class OCRResponse(BaseModel):
    text: str
    wordCount: int = 0
    characterCount: int = 0
    lineCount: int = 0
    confidence: float = 0.0
    engine: str = "Tesseract OCR"
    detectedLanguage: Optional[str] = "English"
    documentType: Optional[str] = None
    historicalEra: Optional[str] = None
    summary: Optional[str] = None
    lines: List[str] = []
    status: str = "success"
    error: Optional[str] = None


# ─── Degradation Analysis ─────────────────────────────────────────────────────

class DegradationLevel(str):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class DegradationAnalysisResponse(BaseModel):
    brightness: float
    contrast: float
    noiseLevel: float
    blurLevel: float
    backgroundVariation: float
    textBackgroundSeparation: float
    fadedText: str  # LOW/MEDIUM/HIGH
    noiseEstimate: str
    contrastEstimate: str
    blurEstimate: str
    illuminationVariation: str


# ─── Models Registry ──────────────────────────────────────────────────────────

class ModelRegistryResponse(BaseModel):
    id: str
    name: str
    version: str
    description: str
    status: ModelStatus
    checkpointPath: Optional[str] = None
    dataset: Optional[str] = None
    trainingSplit: Optional[str] = None
    epochs: Optional[int] = None
    batchSize: Optional[int] = None
    metrics: Optional[Dict[str, Any]] = None
    createdAt: datetime
    updatedAt: datetime


class ModelUpdateRequest(BaseModel):
    status: Optional[ModelStatus] = None
    description: Optional[str] = None


# ─── Experiments ──────────────────────────────────────────────────────────────

class ExperimentCreateRequest(BaseModel):
    name: str
    modelName: str
    modelVersion: str = "1.0"
    dataset: str
    datasetVersion: str = "1.0"
    trainSplit: float = 0.7
    testSplit: float = 0.3
    batchSize: int = 16
    epochs: int = 20
    learningRate: float = 0.001
    optimizer: str = "adam"
    lossFunction: str = "l1"
    augmentation: bool = True
    randomSeed: int = 42


class ExperimentResponse(BaseModel):
    id: str
    name: str
    modelName: str
    modelVersion: str
    dataset: str
    status: ExperimentStatus
    trainSplit: float
    testSplit: float
    batchSize: int
    epochs: int
    learningRate: float
    optimizer: str
    lossFunction: str
    createdAt: datetime
    completedAt: Optional[datetime] = None


class ExperimentMetricResponse(BaseModel):
    id: str
    experimentId: str
    epoch: int
    trainingLoss: float
    validationLoss: float
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1Score: Optional[float] = None
    psnr: Optional[float] = None
    ssim: Optional[float] = None
    createdAt: datetime


# ─── Admin ────────────────────────────────────────────────────────────────────

class AdminStatisticsResponse(BaseModel):
    totalUsers: int
    totalDocuments: int
    completedJobs: int
    failedJobs: int
    processingJobs: int
    avgProcessingTime: Optional[float] = None
    modelUsage: Dict[str, int]
    recentJobs: List[Dict[str, Any]]


# ─── Generic ──────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None
