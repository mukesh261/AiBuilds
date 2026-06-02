"""Ingestion / sync API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.work_item import SyncLog, WorkItem, ConfluencePage
from app.services.ingestion import IngestionService

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.post("/all")
def sync_all(db: Session = Depends(get_db)):
    svc = IngestionService(db)
    results = svc.sync_all()
    return {"results": results}


@router.post("/jira")
def sync_jira(db: Session = Depends(get_db)):
    svc = IngestionService(db)
    result = svc.sync_jira()
    return result


@router.post("/confluence")
def sync_confluence(db: Session = Depends(get_db)):
    svc = IngestionService(db)
    result = svc.sync_confluence()
    return result


@router.get("/status")
def sync_status(db: Session = Depends(get_db)):
    logs = db.query(SyncLog).order_by(SyncLog.started_at.desc()).limit(10).all()
    item_count = db.query(WorkItem).count()
    page_count = db.query(ConfluencePage).count()
    return {
        "work_items_count": item_count,
        "confluence_pages_count": page_count,
        "recent_syncs": [
            {
                "source": l.source,
                "status": l.status,
                "items_synced": l.items_synced,
                "started_at": l.started_at.isoformat() if l.started_at else None,
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "error": l.error_message,
            }
            for l in logs
        ],
    }
