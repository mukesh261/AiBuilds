"""Dashboard API: overview metrics, progress by group."""

from collections import Counter

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import DashboardOverview, ProgressMetrics
from app.models.work_item import WorkItem
from app.services.flow_engine import FlowEngine
from app.config import config

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _apply_filters(query, model, params: dict):
    if params.get("project"):
        query = query.filter(model.project_key == params["project"])
    if params.get("team"):
        query = query.filter(model.team == params["team"])
    if params.get("sprint"):
        query = query.filter(model.sprint == params["sprint"])
    if params.get("release"):
        query = query.filter(model.release == params["release"])
    if params.get("assignee"):
        query = query.filter(model.assignee == params["assignee"])
    if params.get("issue_type"):
        query = query.filter(model.issue_type == params["issue_type"])
    if params.get("status"):
        query = query.filter(model.status == params["status"])
    return query


@router.get("/overview", response_model=DashboardOverview)
def get_overview(
    project: str | None = Query(None),
    team: str | None = Query(None),
    sprint: str | None = Query(None),
    release: str | None = Query(None),
    assignee: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = _apply_filters(
        db.query(WorkItem),
        WorkItem,
        {"project": project, "team": team, "sprint": sprint, "release": release, "assignee": assignee},
    )
    items = q.all()
    total = len(items)

    done_statuses = {"done", "closed", "resolved", "released"}
    done_count = sum(1 for i in items if i.status.lower() in done_statuses)
    blocked_count = sum(1 for i in items if "block" in i.status.lower())
    at_risk = sum(1 for i in items if i.risk_score >= 40)

    # Cycle time: avg days from created to resolved for done items
    cycle_times = []
    for i in items:
        if i.resolution_date and i.created_at:
            delta = (i.resolution_date - i.created_at).total_seconds() / 86400
            if delta >= 0:
                cycle_times.append(delta)
    avg_cycle = round(sum(cycle_times) / len(cycle_times), 1) if cycle_times else None

    return DashboardOverview(
        total_items=total,
        by_status=dict(Counter(i.status for i in items)),
        by_type=dict(Counter(i.issue_type for i in items)),
        by_priority=dict(Counter(i.priority or "None" for i in items)),
        by_team=dict(Counter(i.team or "Unassigned" for i in items)),
        by_flow_stage=dict(Counter(i.flow_stage or "Unknown" for i in items)),
        completion_rate=round(done_count / total * 100, 1) if total else 0.0,
        avg_cycle_time_days=avg_cycle,
        at_risk_count=at_risk,
        blocked_count=blocked_count,
    )


@router.get("/progress", response_model=ProgressMetrics)
def get_progress(
    group_by: str = Query("epic", regex="^(epic|sprint|release|team|assignee)$"),
    project: str | None = Query(None),
    team: str | None = Query(None),
    sprint: str | None = Query(None),
    release: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = _apply_filters(
        db.query(WorkItem),
        WorkItem,
        {"project": project, "team": team, "sprint": sprint, "release": release},
    )
    items = q.all()

    done_statuses = {"done", "closed", "resolved", "released"}
    field_map = {
        "epic": lambda i: i.parent_key or "No Parent",
        "sprint": lambda i: i.sprint or "No Sprint",
        "release": lambda i: i.release or "No Release",
        "team": lambda i: i.team or "Unassigned",
        "assignee": lambda i: i.assignee or "Unassigned",
    }
    key_fn = field_map[group_by]

    groups_data: dict[str, dict] = {}
    for item in items:
        key = key_fn(item)
        if key not in groups_data:
            groups_data[key] = {"name": key, "total": 0, "done": 0, "in_progress": 0, "at_risk": 0, "story_points": 0}
        groups_data[key]["total"] += 1
        if item.status.lower() in done_statuses:
            groups_data[key]["done"] += 1
        elif item.status.lower() in ("in progress", "in development", "in review", "coding"):
            groups_data[key]["in_progress"] += 1
        if item.risk_score >= 40:
            groups_data[key]["at_risk"] += 1
        if item.story_points:
            groups_data[key]["story_points"] += item.story_points

    groups_list = []
    for g in groups_data.values():
        g["completion_pct"] = round(g["done"] / g["total"] * 100, 1) if g["total"] else 0
        groups_list.append(g)

    groups_list.sort(key=lambda x: x["completion_pct"])

    return ProgressMetrics(group_by=group_by, groups=groups_list)


@router.get("/filters")
def get_filter_options(db: Session = Depends(get_db)):
    items = db.query(WorkItem).all()
    return {
        "projects": sorted({i.project_key for i in items}),
        "teams": sorted({i.team for i in items if i.team}),
        "sprints": sorted({i.sprint for i in items if i.sprint}),
        "releases": sorted({i.release for i in items if i.release}),
        "assignees": sorted({i.assignee for i in items if i.assignee}),
        "issue_types": sorted({i.issue_type for i in items}),
        "statuses": sorted({i.status for i in items}),
    }
