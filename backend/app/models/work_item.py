"""SQLAlchemy models for delivery monitoring data."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class WorkItem(Base):
    __tablename__ = "work_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    jira_key: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    project_key: Mapped[str] = mapped_column(String(20), index=True)
    summary: Mapped[str] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    issue_type: Mapped[str] = mapped_column(String(50), index=True)  # Epic, Story, Task, Bug, Feature
    status: Mapped[str] = mapped_column(String(50), index=True)
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    assignee: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reporter: Mapped[str | None] = mapped_column(String(100), nullable=True)
    team: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    sprint: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    release: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    parent_key: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    story_points: Mapped[float | None] = mapped_column(Float, nullable=True)
    labels: Mapped[str | None] = mapped_column(Text, nullable=True)  # comma-separated
    due_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolution_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    flow_stage: Mapped[str | None] = mapped_column(String(50), nullable=True)  # mapped stage
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_factors: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list
    synced_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class WorkItemLink(Base):
    __tablename__ = "work_item_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_key: Mapped[str] = mapped_column(String(50), index=True)
    target_key: Mapped[str] = mapped_column(String(50), index=True)
    link_type: Mapped[str] = mapped_column(String(50))  # blocks, is-blocked-by, depends-on, relates-to


class ConfluencePage(Base):
    __tablename__ = "confluence_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    page_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(500))
    space_key: Mapped[str] = mapped_column(String(20), index=True)
    content_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    linked_work_items: Mapped[str | None] = mapped_column(Text, nullable=True)  # comma-separated keys
    last_updated: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class FlowStageRecord(Base):
    __tablename__ = "flow_stages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    work_item_key: Mapped[str] = mapped_column(String(50), index=True)
    stage_name: Mapped[str] = mapped_column(String(50))
    entered_at: Mapped[datetime] = mapped_column(DateTime)
    exited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_days: Mapped[float | None] = mapped_column(Float, nullable=True)


class SyncLog(Base):
    __tablename__ = "sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(20))  # jira, confluence
    status: Mapped[str] = mapped_column(String(20))  # success, error
    items_synced: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
