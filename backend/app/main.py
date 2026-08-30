"""
FastAPI application entry point.

Registers:
- All routers (auth, documents, restoration, admin, models, experiments, files)
- MongoDB lifecycle hooks
- CORS middleware
- OpenAPI documentation
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database.connection import connect_to_mongodb, close_mongodb_connection
from app.api.v1.auth import router as auth_router
from app.api.v1.documents import router as documents_router
from app.api.v1.restoration import router as restoration_router
from app.api.v1.admin import admin_router, models_router, experiments_router
from app.api.v1.files import router as files_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown."""
    # Startup
    logger.info("Starting AI Document Restoration System...")
    await connect_to_mongodb()
    await _initialize_model_registry()
    logger.info("System ready.")
    yield
    # Shutdown
    await close_mongodb_connection()
    logger.info("System shut down.")


async def _initialize_model_registry():
    """Register default model configurations in MongoDB on startup."""
    from app.database.connection import get_async_db
    from app.repositories.result_repository import ModelRegistryRepository
    from app.models.documents import ModelStatus
    import os
    from pathlib import Path

    db = get_async_db()
    repo = ModelRegistryRepository(db)

    # Resolve checkpoint paths: try absolute first, then relative to project root
    def resolve_path(configured_path: str) -> str:
        """Try multiple resolution strategies for checkpoint path."""
        if os.path.isabs(configured_path) and os.path.exists(configured_path):
            return configured_path
        # Relative to cwd (backend/)
        if os.path.exists(configured_path):
            return os.path.abspath(configured_path)
        # Relative to project root (parent of backend/)
        project_root = Path(__file__).parent.parent.parent.parent
        alt = project_root / configured_path.lstrip('./')
        if alt.exists():
            return str(alt)
        # Try ml/ directory from project root
        alt2 = project_root / configured_path.replace('../', '')
        if alt2.exists():
            return str(alt2)
        return configured_path  # return as-is if not found

    rnet_path = resolve_path(settings.RNET_CHECKPOINT)
    unet_path = resolve_path(settings.UNET_CHECKPOINT)
    snet_path = resolve_path(settings.SNET_CHECKPOINT)

    models_config = [
        {
            "name": "rnet",
            "version": "1.0",
            "description": "Residual CNN for faded text recovery and character stroke restoration.",
            "checkpointPath": rnet_path,
            "status": ModelStatus.ACTIVE.value if os.path.exists(rnet_path) else ModelStatus.INACTIVE.value,
            "dataset": "DIBCO/synthetic",
        },
        {
            "name": "unet",
            "version": "1.0",
            "description": "U-Net encoder-decoder for document binarization and structural restoration.",
            "checkpointPath": unet_path,
            "status": ModelStatus.ACTIVE.value if os.path.exists(unet_path) else ModelStatus.INACTIVE.value,
            "dataset": "DIBCO/H-DIBCO",
        },
        {
            "name": "snet",
            "version": "1.0",
            "description": "Stroke Refinement Network for edge enhancement and artifact suppression.",
            "checkpointPath": snet_path,
            "status": ModelStatus.ACTIVE.value if os.path.exists(snet_path) else ModelStatus.INACTIVE.value,
            "dataset": "DIBCO/synthetic",
        },
    ]

    for model_config in models_config:
        await repo.upsert_model(
            model_config["name"],
            model_config["version"],
            model_config,
        )
    
    active = [m["name"] for m in models_config if m["status"] == ModelStatus.ACTIVE.value]
    inactive = [m["name"] for m in models_config if m["status"] == ModelStatus.INACTIVE.value]
    if active:
        logger.info(f"Models ACTIVE: {active}")
    if inactive:
        logger.warning(f"Models INACTIVE (checkpoint not found): {inactive}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## AI-Powered Historical Document Restoration System

Restore degraded historical documents using real PyTorch neural networks:
- **R-Net**: Residual CNN for faded text recovery
- **U-Net**: Encoder-decoder for document binarization
- **S-Net**: Stroke refinement network for post-processing

### AI Restoration Notice
The restored images are enhanced digital representations.
Original documents are always preserved separately.
AI restoration may alter damaged visual regions and should
not replace the archival original.
    """,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(restoration_router)
app.include_router(admin_router)
app.include_router(models_router)
app.include_router(experiments_router)
app.include_router(files_router)


@app.get("/api/health")
async def health_check():
    """API health check endpoint."""
    from app.ml.inference import get_device_name
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "device": get_device_name(),
    }
