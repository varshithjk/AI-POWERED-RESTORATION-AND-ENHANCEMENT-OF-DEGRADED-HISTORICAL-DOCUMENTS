# AI-Powered Restoration & Enhancement of Degraded Historical Documents

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C?style=flat&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
[![Celery](https://img.shields.io/badge/Celery-Distributed%20Workers-37814A?style=flat&logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-Cache%20%26%20Broker-DC382D?style=flat&logo=redis&logoColor=white)](https://redis.io/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Document%20Database-47A248?style=flat&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Hardware Acceleration](https://img.shields.io/badge/GPU%20Acceleration-Apple%20MPS%20%7C%20NVIDIA%20CUDA-76B900?style=flat&logo=nvidia&logoColor=white)](https://developer.apple.com/metal/)

An end-to-end, production-grade deep learning system designed to restore degraded, stained, faded, and physically damaged historical manuscripts, books, and archival documents.

---

## 📸 Restoration Comparison Demo

![AI Document Restoration Demo](docs/images/restoration_comparison.png)

---

## 🌟 Key Features

- **Multi-Architecture Deep Learning Suite**:
  - **R-Net (Residual Restoration Network)**: Recovers fine character strokes, faded ink, and suppressed text.
  - **U-Net (Binarization & Structural Restoration)**: Multi-scale encoder-decoder for severe degradation and high contrast separation.
  - **S-Net (Stroke Refinement Network)**: Enhances character contour edges and suppresses bleed-through artifacts.
- **Hardware Acceleration with Fail-Safe CPU Fallback**:
  - Native **Apple Silicon GPU (Metal Performance Shaders / MPS)** acceleration.
  - **NVIDIA CUDA** tensor-core acceleration.
  - Automatic fallback to multi-threaded vectorized CPU inference if hardware constraints occur.
- **Batched Tiled Inference & Hann Window Blending**:
  - Processes ultra-high-resolution documents without GPU memory overflow.
  - 2D Hann window weighted blending eliminates tile edge seams.
- **Advanced Preprocessing Pipeline**:
  - Morphological background illumination correction.
  - Adaptive Contrast-Limited Histogram Equalization (CLAHE).
  - Multi-method noise reduction (Median, Gaussian, Bilateral filters).
- **Post-Processing & Clarity Sharpening Engine**:
  - High-clarity edge-preserving unsharp masking.
  - Native image resolution preservation.
- **AI Optical Character Recognition (OCR)**:
  - Multi-pass OCR extraction via **Google Gemini Vision AI** and local Tesseract OCR engine.
- **Archival Document Reconstruction**:
  - Synthesizes clean, high-resolution archival editions from transcribed text and historical layout.
- **Objective Quality Evaluation**:
  - Real metrics computation: **PSNR**, **SSIM**, **Accuracy**, **Precision**, **Recall**, and **F1-Score**.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Client / Web Browser] -->|Upload Document| B[React + TypeScript Frontend]
    B -->|REST API Requests| C[FastAPI Backend]
    C -->|Store Metadata & Jobs| D[(MongoDB)]
    C -->|Dispatch Task| E[(Redis Message Broker)]
    E -->|Distribute Task| F[Celery Worker Pool]
    F -->|1. Preprocessing| G[OpenCV / NumPy Pipeline]
    G -->|2. Deep Learning Inference| H[PyTorch Engine: RNet / UNet / SNet]
    H -->|GPU / MPS / CPU| I[3. Post-Processing & Clarity Sharpening]
    I -->|4. Quality Evaluation| J[Metrics: PSNR / SSIM / F1]
    J -->|5. Save Artifacts| K[(File Storage / MinIO / S3)]
    K -->|Render Interactive Results| B
```

---

## 📂 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI REST endpoints (auth, documents, restoration, admin, files)
│   │   ├── core/            # Configuration & security settings
│   │   ├── database/        # Async MongoDB (Motor) & Sync connections
│   │   ├── evaluation/      # PSNR, SSIM, Binarization F1-score evaluation
│   │   ├── ml/              # PyTorch inference engine & models (R-Net, U-Net, S-Net)
│   │   ├── ocr/             # Google Gemini Vision AI & Tesseract OCR engine
│   │   ├── preprocessing/   # Morphological background leveling, CLAHE, denoising
│   │   ├── repositories/    # Database repository layer
│   │   ├── storage/         # Local & S3-compatible file storage managers
│   │   └── workers/         # Celery distributed task definitions
│   └── tests/               # Automated unit & integration tests
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios client & API endpoints
│   │   ├── components/      # UI components & interactive slider
│   │   ├── contexts/        # Auth & user state management
│   │   ├── pages/           # Landing, Upload, Workspace, Results, History, Admin
│   │   └── types/           # TypeScript data contracts
│   └── package.json
├── ml/
│   ├── checkpoints/         # Pre-trained PyTorch model weights (.pt)
│   └── training/            # Model training scripts for DIBCO / H-DIBCO datasets
├── docs/
│   └── images/              # Documentation diagrams & demo samples
├── scripts/
│   ├── init_models.py       # Initialize model weights
│   └── init_db.py           # Initialize database schema & admin account
├── .env.example             # Safe environment configuration template
└── start.sh                 # One-click startup script for all services
```

---

## 🚀 Quickstart Guide

### Prerequisites

- **Python**: 3.10 or higher
- **Node.js**: 18.x or higher (`npm`)
- **MongoDB**: Community edition (running on `localhost:27017`)
- **Redis**: Server (running on `localhost:6379`)

### 1. Clone the Repository

```bash
git clone https://github.com/varshithjk/AI-Powered-Restoration-and-Enhancement-of-Degraded-Historical-Documents.git
cd AI-Powered-Restoration-and-Enhancement-of-Degraded-Historical-Documents
```

### 2. Configure Environment

Copy the example configuration file:

```bash
cp .env.example .env
```

### 3. Backend Setup & Model Initialization

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Initialize model checkpoints
python ../scripts/init_models.py
cd ..
```

### 4. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

### 5. Launch All Services

Run the unified startup script:

```bash
./start.sh
```

Or start the services individually:

```bash
# Terminal 1: Backend
cd backend && source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --env-file ../.env

# Terminal 2: Celery Worker
cd backend && source .venv/bin/activate
celery -A app.workers.celery_app worker --loglevel=info --pool=threads --concurrency=2 -E

# Terminal 3: Frontend
cd frontend
npm run dev
```

---

## 🌐 Access Points

- **Web Application**: [http://localhost:5173](http://localhost:5173)
- **FastAPI Interactive Docs (Swagger)**: [http://localhost:8000/api/docs](http://localhost:8000/api/docs)
- **ReDoc Documentation**: [http://localhost:8000/api/redoc](http://localhost:8000/api/redoc)

---

## 🧪 Testing

Run backend test suite:

```bash
cd backend
.venv/bin/python3 -m unittest tests/test_pipeline.py
```

---

## 📜 License & Citation

This project is licensed under the MIT License. If you use this restoration pipeline or models in your academic or archival research, please cite this repository.
