from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import app_settings
from app.config import ROLE_DIMENSION_CHOICES
from app.db import get_db
from app.models import AppSetting, User
from app.schemas import AppSettingOut, AppSettingUpdate
from app.security import get_current_user
from app.services import importer, rates

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=AppSettingOut)
def read_settings(
    settings: AppSetting = Depends(app_settings), _user: User = Depends(get_current_user)
) -> AppSettingOut:
    return AppSettingOut.model_validate(settings)


@router.get("/dimension-choices", response_model=list[str])
def dimension_choices(_user: User = Depends(get_current_user)) -> list[str]:
    return ROLE_DIMENSION_CHOICES


@router.patch("", response_model=AppSettingOut)
def update_settings(
    payload: AppSettingUpdate,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> AppSettingOut:
    data = payload.model_dump(exclude_unset=True)
    for column in ("role_source_columns",):
        for value in data.get(column) or []:
            if value not in ROLE_DIMENSION_CHOICES:
                raise HTTPException(status_code=400, detail=f"'{value}' is not a selectable dimension.")
    if data.get("location_source_column") and data["location_source_column"] not in ROLE_DIMENSION_CHOICES:
        raise HTTPException(status_code=400, detail="location_source_column is not a selectable dimension.")
    for key, value in data.items():
        setattr(settings, key, value)
    db.flush()
    # Leave classification and blended-rate dimensions change how entries cost out.
    importer.reclassify_entries(db, settings)
    rates.recost_all_entries(db, settings)
    db.commit()
    db.refresh(settings)
    return AppSettingOut.model_validate(settings)
