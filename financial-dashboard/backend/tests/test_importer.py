from __future__ import annotations

import datetime as dt
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import TimeEntry
from app.services import importer
from app.services.source_adapters import get_adapter


def _run(db: Session, path: Path, settings) -> object:
    parsed = get_adapter().parse(path)
    return importer.run_import(
        db,
        path=path,
        file_name=path.name,
        mapping=parsed.suggested_mapping,
        settings=settings,
        user_id=None,
    )


def test_validation_flags_bad_rows_and_keeps_good_ones(db: Session, settings, sample_xlsx: Path) -> None:
    batch = _run(db, sample_xlsx, settings)
    db.commit()

    assert batch.rows_total == 4
    # zero-hour row and the non-leave row without a project are flagged, not imported
    assert batch.rows_flagged == 2
    assert batch.rows_imported == 2
    codes = {issue.code for issue in batch.issues}
    assert codes == {"non_positive_hours", "missing_project"}
    assert batch.status == "completed_with_errors"


def test_leave_rows_are_retained_but_excluded_from_project_cost(
    db: Session, settings, sample_xlsx: Path
) -> None:
    batch = _run(db, sample_xlsx, settings)
    db.commit()

    assert batch.rows_excluded_leave == 1
    leave = db.scalars(select(TimeEntry).where(TimeEntry.is_leave.is_(True))).all()
    assert len(leave) == 1
    assert leave[0].project_id is None
    assert leave[0].cost_amount is None


def test_reimport_updates_instead_of_duplicating(db: Session, settings, sample_xlsx: Path) -> None:
    first = _run(db, sample_xlsx, settings)
    db.commit()
    second = _run(db, sample_xlsx, settings)
    db.commit()

    assert first.rows_imported == 2
    assert second.rows_imported == 0
    assert second.rows_updated == 2
    assert db.scalar(select(func.count(TimeEntry.id))) == 2


def test_dedupe_key_is_stable_and_distinguishes_rows() -> None:
    base = {
        "full_name": "Ana Silva",
        "project_name": "Atlas",
        "entry_date": dt.date(2026, 1, 5),
        "task_name": "Development",
        "leave_type": None,
    }
    other = {**base, "task_name": "Testing"}
    assert importer.build_dedupe_key(base) == importer.build_dedupe_key(dict(base))
    assert importer.build_dedupe_key(base) != importer.build_dedupe_key(other)


def test_import_audit_records_period_and_mapping(db: Session, settings, sample_xlsx: Path) -> None:
    batch = _run(db, sample_xlsx, settings)
    db.commit()

    assert batch.file_name == "sample.xlsx"
    assert batch.period_start == dt.date(2026, 1, 5)
    assert batch.period_end == dt.date(2026, 1, 6)
    assert batch.column_mapping["Full name"] == "full_name"
