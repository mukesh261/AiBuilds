from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.models import AppSetting


def get_app_settings(db: Session) -> AppSetting:
    """Return the single settings row, creating it from defaults if absent."""
    setting = db.scalars(select(AppSetting).order_by(AppSetting.id)).first()
    if setting is None:
        setting = AppSetting(
            at_risk_burn_delta_pct=config.DEFAULT_AT_RISK_BURN_DELTA_PCT,
            over_budget_pct=config.DEFAULT_OVER_BUDGET_PCT,
            projection_window_weeks=config.DEFAULT_PROJECTION_WINDOW_WEEKS,
            leave_work_types=config.DEFAULT_LEAVE_WORK_TYPES,
            role_source_columns=config.DEFAULT_ROLE_SOURCE_COLUMNS,
            location_source_column=config.DEFAULT_LOCATION_SOURCE_COLUMN,
        )
        db.add(setting)
        db.flush()
    return setting
