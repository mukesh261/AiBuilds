"""FastAPI application entry point."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import dashboard, dependencies, flow, ingestion, risks, work_items
from app.config import config
from app.database import init_db, SessionLocal
from app.services.ingestion import IngestionService

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Delivery Flow Monitor",
    description="End-to-end delivery monitoring with JIRA & Confluence integration",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(dashboard.router)
app.include_router(flow.router)
app.include_router(dependencies.router)
app.include_router(risks.router)
app.include_router(ingestion.router)
app.include_router(work_items.router)


@app.on_event("startup")
def startup():
    logger.info("Initializing database...")
    init_db()
    if config.use_mock_data:
        logger.info("Loading mock data...")
        db = SessionLocal()
        try:
            svc = IngestionService(db)
            svc.sync_all()
        finally:
            db.close()
    logger.info("Startup complete. Mock data: %s", config.use_mock_data)


@app.get("/api/health")
def health():
    return {"status": "ok", "mock_mode": config.use_mock_data}
