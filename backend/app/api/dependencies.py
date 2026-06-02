"""Dependency graph API."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import DependencyGraph
from app.services.dependency_engine import DependencyEngine

router = APIRouter(prefix="/api/dependencies", tags=["dependencies"])


@router.get("/", response_model=DependencyGraph)
def get_dependency_graph(
    project: str | None = Query(None),
    team: str | None = Query(None),
    db: Session = Depends(get_db),
):
    engine = DependencyEngine(db)
    graph = engine.build_graph(project=project, team=team)
    return DependencyGraph(**graph)
