"""Risk dashboard API."""

from collections import Counter

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import RiskItem, RiskSummary
from app.models.work_item import WorkItem
from app.services.risk_engine import RiskEngine

router = APIRouter(prefix="/api/risks", tags=["risks"])


@router.get("/", response_model=RiskSummary)
def get_risk_summary(
    project: str | None = Query(None),
    team: str | None = Query(None),
    sprint: str | None = Query(None),
    release: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(WorkItem).filter(WorkItem.risk_score > 0)
    if project:
        q = q.filter(WorkItem.project_key == project)
    if team:
        q = q.filter(WorkItem.team == team)
    if sprint:
        q = q.filter(WorkItem.sprint == sprint)
    if release:
        q = q.filter(WorkItem.release == release)

    items = q.order_by(WorkItem.risk_score.desc()).all()

    critical: list[RiskItem] = []
    high: list[RiskItem] = []
    medium: list[RiskItem] = []

    risk_by_type: dict[str, int] = Counter()
    risk_by_team: dict[str, int] = Counter()

    for wi in items:
        factors = wi.risk_factors.split(",") if wi.risk_factors else []
        ri = RiskItem(
            jira_key=wi.jira_key,
            summary=wi.summary,
            risk_score=wi.risk_score,
            risk_factors=factors,
            status=wi.status,
            assignee=wi.assignee,
            due_date=wi.due_date,
            issue_type=wi.issue_type,
        )
        severity = RiskEngine.severity_label(wi.risk_score)
        if severity == "critical":
            critical.append(ri)
        elif severity == "high":
            high.append(ri)
        else:
            medium.append(ri)

        risk_by_type[wi.issue_type] = risk_by_type.get(wi.issue_type, 0) + 1
        risk_by_team[wi.team or "Unassigned"] = risk_by_team.get(wi.team or "Unassigned", 0) + 1

    return RiskSummary(
        total_at_risk=len(items),
        critical=critical,
        high=high,
        medium=medium,
        risk_by_type=dict(risk_by_type),
        risk_by_team=dict(risk_by_team),
    )
