#!/usr/bin/env bash
# Start script for AI Historical Document Restoration System
# Usage: ./start.sh

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "============================================================"
echo "  AI Historical Document Restoration System"
echo "============================================================"

# Check .env
if [ ! -f ".env" ]; then
    echo "ERROR: .env file not found. Copy .env.example to .env and configure."
    exit 1
fi

# Initialize model checkpoints if missing
if [ ! -f "ml/checkpoints/rnet/rnet_v1.pt" ]; then
    echo "Initializing model checkpoints..."
    cd backend && source .venv/bin/activate && cd ..
    RNET_CHECKPOINT=ml/checkpoints/rnet/rnet_v1.pt \
    UNET_CHECKPOINT=ml/checkpoints/unet/unet_v1.pt \
    SNET_CHECKPOINT=ml/checkpoints/snet/snet_v1.pt \
    backend/.venv/bin/python scripts/init_models.py
fi

# Create storage directories
mkdir -p storage/originals storage/processed storage/results

echo ""
echo "Starting services..."
echo ""
echo "1. Make sure MongoDB is running:   brew services start mongodb-community"
echo "   (or) docker run -d -p 27017:27017 mongo:7"
echo ""
echo "2. Make sure Redis is running:     brew services start redis"
echo "   (or) docker run -d -p 6379:6379 redis:7-alpine"
echo ""

# Start FastAPI backend
echo "Starting FastAPI backend on http://localhost:8000 ..."
(cd backend && source .venv/bin/activate && \
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload \
    --env-file ../.env) &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start Celery worker
echo "Starting Celery worker (multi-threaded pool)..."
(cd backend && source .venv/bin/activate && \
    celery -A app.workers.celery_app worker \
    --loglevel=info \
    --pool=threads \
    --concurrency=2 \
    -E) &
WORKER_PID=$!

# Start frontend
echo "Starting React frontend on http://localhost:5173 ..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

echo ""
echo "============================================================"
echo "  Services started:"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/api/docs"
echo "  Frontend: http://localhost:5173"
echo "============================================================"
echo ""
echo "Press Ctrl+C to stop all services."
echo ""

# Wait and cleanup on exit
trap "kill $BACKEND_PID $WORKER_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

wait $BACKEND_PID $WORKER_PID $FRONTEND_PID
