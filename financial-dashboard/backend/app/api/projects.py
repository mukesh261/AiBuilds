from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import Program, Project, User
from app.schemas import (
    ProgramCreate,
    ProgramOut,
    ProgramUpdate,
    ProjectAssignment,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)
from app.security import get_current_user

router = APIRouter(prefix="/api", tags=["projects"])

PROJECT_STATUSES = {"active", "on_hold", "closed"}


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[ProjectOut]:
    projects = db.scalars(select(Project).order_by(Project.name)).all()
    return [ProjectOut.model_validate(project) for project in projects]


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> ProjectOut:
    if payload.status not in PROJECT_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(PROJECT_STATUSES)}")
    if db.scalars(select(Project).where(Project.name == payload.name)).first():
        raise HTTPException(status_code=409, detail="A project with that name already exists.")
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ProjectOut:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in PROJECT_STATUSES:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(PROJECT_STATUSES)}")
    for key, value in data.items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
def delete_project(project_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> None:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()


@router.get("/programs", response_model=list[ProgramOut])
def list_programs(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[ProgramOut]:
    programs = db.scalars(select(Program).options(selectinload(Program.projects)).order_by(Program.name)).all()
    return [ProgramOut.model_validate(program) for program in programs]


@router.post("/programs", response_model=ProgramOut, status_code=status.HTTP_201_CREATED)
def create_program(
    payload: ProgramCreate, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> ProgramOut:
    if db.scalars(select(Program).where(Program.name == payload.name)).first():
        raise HTTPException(status_code=409, detail="A program with that name already exists.")
    program = Program(**payload.model_dump())
    db.add(program)
    db.commit()
    db.refresh(program)
    return ProgramOut.model_validate(program)


@router.patch("/programs/{program_id}", response_model=ProgramOut)
def update_program(
    program_id: int,
    payload: ProgramUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ProgramOut:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(program, key, value)
    db.commit()
    db.refresh(program)
    return ProgramOut.model_validate(program)


@router.delete("/programs/{program_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
def delete_program(program_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> None:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    db.delete(program)
    db.commit()


@router.post("/programs/{program_id}/projects", response_model=ProgramOut)
def assign_projects(
    program_id: int,
    payload: ProjectAssignment,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ProgramOut:
    """Replace the program's project membership with the given project ids."""
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    current = db.scalars(select(Project).where(Project.program_id == program_id)).all()
    for project in current:
        if project.id not in payload.project_ids:
            project.program_id = None
    for project_id in payload.project_ids:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        project.program_id = program_id
    db.commit()
    db.refresh(program)
    return ProgramOut.model_validate(program)
