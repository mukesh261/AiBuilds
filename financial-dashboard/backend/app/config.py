"""Application configuration and tunable business thresholds.

Everything a non-developer might want to change (status thresholds, leave
classification, blended-rate dimension mapping) is either here as a documented
default or, once the app is running, in the editable ``app_settings`` row that is
seeded from these defaults.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://finance:finance@localhost:5432/finance"
    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 12
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    upload_dir: str = "data/uploads"

    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "admin123"
    seed_admin_name: str = "Finance Admin"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


# --- Business defaults -------------------------------------------------------
# These seed the editable app_settings row; they are never read directly by the
# calculation code, so changing them in the UI is enough for a running install.

DEFAULT_AT_RISK_BURN_DELTA_PCT = 10.0
"""Burn % may exceed elapsed-time % by this much before a project is "at risk"."""

DEFAULT_OVER_BUDGET_PCT = 100.0
"""Burn % at or above this is "over budget"."""

DEFAULT_PROJECTION_WINDOW_WEEKS = 8
"""Recent window used for the run-rate projection."""

DEFAULT_LEAVE_WORK_TYPES = [
    "Leave",
    "Holiday",
    "PTO",
    "Sick",
    "Overhead",
    "Admin",
    "Internal",
    "Training",
    "Bench",
]
"""Work Type values treated as non-project (excluded from project cost)."""

DEFAULT_ROLE_SOURCE_COLUMNS = ["emp_type", "employment_type"]
"""Time-entry attributes combined to form the blended rate's role dimension."""

DEFAULT_LOCATION_SOURCE_COLUMN = "region"
"""Time-entry attribute used as the blended rate's location dimension."""

ROLE_DIMENSION_CHOICES = [
    "emp_type",
    "employment_type",
    "team",
    "business_unit",
    "division",
    "cost_center",
    "region",
]
"""Attributes selectable as role/location dimensions from the settings screen."""
