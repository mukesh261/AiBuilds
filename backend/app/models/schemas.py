"""Pydantic schemas for API request/response models."""

from datetime import datetime
from pydantic import BaseModel


class WorkItemSchema(BaseModel):
    jira_key: str
    project_key: str
    summary: str
    description: str | None = None
    issue_type: str
    status: str
    priority: str | None = None
    assignee: str | None = None
    reporter: str | None = None
    team: str | None = None
    sprint: str | None = None
    release: str | None = None
    parent_key: str | None = None
    story_points: float | None = None
    labels: str | None = None
    due_date: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    resolution_date: datetime | None = None
    flow_stage: str | None = None
    risk_score: float = 0.0
    risk_factors: str | None = None

    model_config = {"from_attributes": True}


class WorkItemLinkSchema(BaseModel):
    source_key: str
    target_key: str
    link_type: str

    model_config = {"from_attributes": True}


class ConfluencePageSchema(BaseModel):
    page_id: str
    title: str
    space_key: str
    content_excerpt: str | None = None
    url: str | None = None
    linked_work_items: str | None = None
    last_updated: datetime | None = None

    model_config = {"from_attributes": True}


class DashboardOverview(BaseModel):
    total_items: int
    by_status: dict[str, int]
    by_type: dict[str, int]
    by_priority: dict[str, int]
    by_team: dict[str, int]
    by_flow_stage: dict[str, int]
    completion_rate: float
    avg_cycle_time_days: float | None = None
    at_risk_count: int
    blocked_count: int


class ProgressMetrics(BaseModel):
    group_by: str
    groups: list[dict]


class DependencyNode(BaseModel):
    key: str
    summary: str
    status: str
    issue_type: str
    team: str | None = None


class DependencyEdge(BaseModel):
    source: str
    target: str
    link_type: str


class DependencyGraph(BaseModel):
    nodes: list[DependencyNode]
    edges: list[DependencyEdge]
    blocked_chains: list[list[str]]
    cross_team_deps: list[dict]
    orphaned_deps: list[str]


class RiskItem(BaseModel):
    jira_key: str
    summary: str
    risk_score: float
    risk_factors: list[str]
    status: str
    assignee: str | None = None
    due_date: datetime | None = None
    issue_type: str


class RiskSummary(BaseModel):
    total_at_risk: int
    critical: list[RiskItem]
    high: list[RiskItem]
    medium: list[RiskItem]
    risk_by_type: dict[str, int]
    risk_by_team: dict[str, int]


class FlowStage(BaseModel):
    stage: str
    count: int
    avg_days: float | None = None
    items: list[str]


class FlowView(BaseModel):
    stages: list[FlowStage]
    stage_order: list[str]
    bottleneck_stage: str | None = None


class SyncStatusResponse(BaseModel):
    source: str
    status: str
    items_synced: int
    last_sync: datetime | None = None
    error: str | None = None


class FilterParams(BaseModel):
    project: str | None = None
    team: str | None = None
    sprint: str | None = None
    release: str | None = None
    assignee: str | None = None
    issue_type: str | None = None
    status: str | None = None
