from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI

from app.api.routes.docs import router as docs_router
from app.api.routes.observability import router as observability_router
from app.api.routes.process import router as process_router
from app.application.model_manager import ModelManager
from app.application.orchestrator import TaskOrchestrator
from app.application.service import ProcessingService
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.pipelines.factory import PipelineFactory


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger = get_logger(__name__)

    model_manager = ModelManager(settings)
    pipeline_factory = PipelineFactory(settings)
    orchestrator = TaskOrchestrator(settings, pipeline_factory, model_manager)
    processing_service = ProcessingService(orchestrator, settings)

    app.state.settings = settings
    app.state.logger = logger
    app.state.model_manager = model_manager
    app.state.orchestrator = orchestrator
    app.state.processing_service = processing_service
    app.state.started_at = datetime.now(timezone.utc)

    await orchestrator.start()
    logger.info("service_started", app=settings.app_name, version=settings.app_version)

    try:
        yield
    finally:
        await orchestrator.stop()
        logger.info("service_stopped")


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)
app.include_router(docs_router)
app.include_router(process_router)
app.include_router(observability_router)
