"""Flow view API: end-to-end workflow stage distribution."""

from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import config
from app.database import get_db
from app.models.schemas import FlowStage, FlowView
from app.models.work_item import WorkItem
from app.services.flow_engine import FlowEngine

router = APIRouter(prefix="/api/flow", tags=["flow"])


@router.get("/", response_model=FlowView)
def get_flow_view(
    project: str | None = Query(None),
    team: str | None = Query(None),
    sprint: str | None = Query(None),
    release: str | None = Query(None),
    db: Session = Depends(get_db),
):
    engine = FlowEngine(config.workflow_stages)
    q = db.query(WorkItem)
    if project:
        q = q.filter(WorkItem.project_key == project)
    if team:
        q = q.filter(WorkItem.team == team)
    if sprint:
        q = q.filter(WorkItem.sprint == sprint)
    if release:
        q = q.filter(WorkItem.release == release)

    items = q.all()
    stage_items: dict[str, list[str]] = defaultdict(list)
    stage_counts: dict[str, int] = Counter()

    for item in items:
        stage = item.flow_stage or engine.map_status_to_stage(item.status)
        stage_items[stage].append(item.jira_key)
        stage_counts[stage] += 1

    stage_order = engine.get_stage_order()
    stages = []
    for stage in stage_order:
        stages.append(FlowStage(
            stage=stage,
            count=stage_counts.get(stage, 0),
            avg_days=None,  # would need FlowStageRecord history for real avg
            items=stage_items.get(stage, []),
        ))

    bottleneck = engine.get_bottleneck(dict(stage_counts))

    return FlowView(
        stages=stages,
        stage_order=stage_order,
        bottleneck_stage=bottleneck,
    )
