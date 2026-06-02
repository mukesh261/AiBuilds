"""Work items and confluence pages API."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import ConfluencePageSchema, WorkItemSchema
from app.models.work_item import ConfluencePage, WorkItem

router = APIRouter(prefix="/api", tags=["work_items"])


@router.get("/work-items", response_model=list[WorkItemSchema])
def list_work_items(
    project: str | None = Query(None),
    team: str | None = Query(None),
    sprint: str | None = Query(None),
    release: str | None = Query(None),
    assignee: str | None = Query(None),
    issue_type: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(WorkItem)
    if project:
        q = q.filter(WorkItem.project_key == project)
    if team:
        q = q.filter(WorkItem.team == team)
    if sprint:
        q = q.filter(WorkItem.sprint == sprint)
    if release:
        q = q.filter(WorkItem.release == release)
    if assignee:
        q = q.filter(WorkItem.assignee == assignee)
    if issue_type:
        q = q.filter(WorkItem.issue_type == issue_type)
    if status:
        q = q.filter(WorkItem.status == status)

    items = q.order_by(WorkItem.updated_at.desc()).offset(offset).limit(limit).all()
    return items


@router.get("/work-items/{jira_key}", response_model=WorkItemSchema)
def get_work_item(jira_key: str, db: Session = Depends(get_db)):
    item = db.query(WorkItem).filter(WorkItem.jira_key == jira_key).first()
    if not item:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Work item not found")
    return item


@router.get("/confluence-pages", response_model=list[ConfluencePageSchema])
def list_confluence_pages(
    space: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(ConfluencePage)
    if space:
        q = q.filter(ConfluencePage.space_key == space)
    return q.all()
