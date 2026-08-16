"""SYNTHETIC demo data generator.

Everything produced here is invented — no real ClickTime export, employee, or
rate was used. It mirrors the real export's column list so it can serve as the
import fixture and the demo dataset.
"""

from __future__ import annotations

import datetime as dt
import random
from pathlib import Path

from openpyxl import Workbook

CLICKTIME_COLUMNS = [
    "Month",
    "Entry Date",
    "Full name",
    "Manager",
    "EMP TYPE",
    "Employment type",
    "Application/service name",
    "Project name",
    "Hours",
    "FTE",
    "Task name",
    "Team",
    "Leave type",
    "BU Allocation Rollup",
    "Business Unit",
    "Cost Center",
    "DIVISION",
    "Region",
    "Work Type",
    "Sub work Type",
]

# Anchor the dataset to a fixed window so hand-checking the math is repeatable.
PERIOD_END = dt.date(2026, 8, 14)
PERIOD_WEEKS = 10
PERIOD_START = PERIOD_END - dt.timedelta(weeks=PERIOD_WEEKS)

MANAGER_CHANGE_DATE = dt.date(2026, 7, 6)

EMPLOYEES: list[dict] = [
    {
        "full_name": "Ana Silva",
        "manager": "Priya Raman",
        "emp_type": "Employee",
        "employment_type": "Full Time",
        "team": "Platform Engineering",
        "business_unit": "Technology",
        "cost_center": "CC-1010",
        "division": "PRODUCT & TECH",
        "region": "North America",
        "projects": ["Atlas Migration", "Corvus CRM Upgrade"],
        "applications": ["Atlas Core API", "Corvus CRM"],
    },
    {
        "full_name": "Ben Okafor",
        "manager": "Priya Raman",
        "emp_type": "Employee",
        "employment_type": "Full Time",
        "team": "Data Engineering",
        "business_unit": "Technology",
        "cost_center": "CC-1020",
        "division": "PRODUCT & TECH",
        "region": "EMEA",
        "projects": ["Beacon Analytics", "Atlas Migration"],
        "applications": ["Beacon Warehouse", "Atlas Core API"],
    },
    {
        # No individual rate card entry -> exercises the blended rate fallback.
        "full_name": "Chen Wei",
        "manager": "Marco Bianchi",
        "emp_type": "Contractor",
        "employment_type": "Full Time",
        "team": "Platform Engineering",
        "business_unit": "Technology",
        "cost_center": "CC-1010",
        "division": "PRODUCT & TECH",
        "region": "APAC",
        "projects": ["Atlas Migration", "Delta Overrun Pilot"],
        "applications": ["Atlas Core API", "Delta Pilot"],
    },
    {
        # Neither an individual rate nor a matching blended rate -> unrated hours.
        "full_name": "Dara Novak",
        "manager": "Marco Bianchi",
        "emp_type": "Contractor",
        "employment_type": "Part Time",
        "team": "QA",
        "business_unit": "Technology",
        "cost_center": "CC-1030",
        "division": "PRODUCT & TECH",
        "region": "LATAM",
        "projects": ["Beacon Analytics"],
        "applications": ["Beacon Warehouse"],
    },
    {
        # Rate changes mid-window -> exercises effective-dated rate resolution.
        "full_name": "Elena Petrova",
        "manager": "Priya Raman",
        "emp_type": "Employee",
        "employment_type": "Full Time",
        "team": "Finance Systems",
        "business_unit": "Corporate",
        "cost_center": "CC-2010",
        "division": "FINANCE",
        "region": "North America",
        "projects": ["Corvus CRM Upgrade", "Delta Overrun Pilot"],
        "applications": ["Corvus CRM", "Delta Pilot"],
    },
    {
        # Manager changes mid-window -> exercises employee attribute history.
        "full_name": "Farid Hassan",
        "manager": "Marco Bianchi",
        "manager_after_change": "Priya Raman",
        "emp_type": "Employee",
        "employment_type": "Full Time",
        "team": "Data Engineering",
        "business_unit": "Technology",
        "cost_center": "CC-1020",
        "division": "PRODUCT & TECH",
        "region": "EMEA",
        "projects": ["Beacon Analytics", "Corvus CRM Upgrade"],
        "applications": ["Beacon Warehouse", "Corvus CRM"],
    },
]

TASKS = ["Development", "Code Review", "Testing", "Requirements", "Deployment", "Bug Fixing"]
SUB_WORK_TYPES = ["Build", "Test", "Design", "Meetings", "Support"]
LEAVE_TYPES = ["PTO", "Sick", "Holiday"]

BU_ROLLUP = {"Technology": "TECH-ROLLUP", "Corporate": "CORP-ROLLUP"}


def _weekdays(start: dt.date, end: dt.date) -> list[dt.date]:
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += dt.timedelta(days=1)
    return days


def _manager_for(employee: dict, day: dt.date) -> str:
    if "manager_after_change" in employee and day >= MANAGER_CHANGE_DATE:
        return employee["manager_after_change"]
    return employee["manager"]


def _row(employee: dict, day: dt.date, **overrides) -> dict:
    row = {
        "Month": day.strftime("%Y-%m"),
        "Entry Date": day,
        "Full name": employee["full_name"],
        "Manager": _manager_for(employee, day),
        "EMP TYPE": employee["emp_type"],
        "Employment type": employee["employment_type"],
        "Application/service name": None,
        "Project name": None,
        "Hours": 8,
        "FTE": 1.0 if employee["employment_type"] == "Full Time" else 0.5,
        "Task name": None,
        "Team": employee["team"],
        "Leave type": None,
        "BU Allocation Rollup": BU_ROLLUP[employee["business_unit"]],
        "Business Unit": employee["business_unit"],
        "Cost Center": employee["cost_center"],
        "DIVISION": employee["division"],
        "Region": employee["region"],
        "Work Type": "Project Work",
        "Sub work Type": None,
    }
    row.update(overrides)
    return row


def build_rows(seed: int = 20260814) -> list[dict]:
    rng = random.Random(seed)
    rows: list[dict] = []
    for day in _weekdays(PERIOD_START, PERIOD_END):
        for employee in EMPLOYEES:
            roll = rng.random()
            if roll < 0.06:
                rows.append(
                    _row(
                        employee,
                        day,
                        Hours=8,
                        **{
                            "Leave type": rng.choice(LEAVE_TYPES),
                            "Work Type": "Leave",
                            "Sub work Type": "Time Off",
                            "Task name": "Leave",
                        },
                    )
                )
                continue
            if roll < 0.14:
                rows.append(
                    _row(
                        employee,
                        day,
                        Hours=rng.choice([2, 4]),
                        **{
                            "Work Type": "Overhead",
                            "Sub work Type": "Admin",
                            "Task name": "Internal Admin",
                            "Application/service name": employee["applications"][0],
                        },
                    )
                )
                continue

            projects = employee["projects"]
            split = rng.random() < 0.35 and len(projects) > 1
            if split:
                allocations = [(projects[0], 5), (projects[1], 3)]
            else:
                allocations = [(rng.choice(projects), 8)]
            for project_name, hours in allocations:
                application = employee["applications"][projects.index(project_name) % len(employee["applications"])]
                rows.append(
                    _row(
                        employee,
                        day,
                        Hours=hours,
                        **{
                            "Project name": project_name,
                            "Application/service name": application,
                            "Task name": rng.choice(TASKS),
                            "Sub work Type": rng.choice(SUB_WORK_TYPES),
                            "FTE": round(hours / 8 * (1.0 if employee["employment_type"] == "Full Time" else 0.5), 2),
                        },
                    )
                )
    return rows


def write_workbook(path: Path, rows: list[dict]) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "ClickTime Export"
    sheet.append(CLICKTIME_COLUMNS)
    for row in rows:
        sheet.append([row.get(column) for column in CLICKTIME_COLUMNS])
    for column in "AB":
        sheet.column_dimensions[column].width = 14
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def generate_sample(path: Path) -> Path:
    return write_workbook(path, build_rows())


def generate_broken_sample(path: Path) -> Path:
    """A copy with deliberate defects, used to prove validation flags rather than drops."""
    rows = build_rows()[:60]
    rows.append(_row(EMPLOYEES[0], PERIOD_END, **{"Project name": None, "Task name": "Unassigned work"}))
    rows.append(_row(EMPLOYEES[1], PERIOD_END, **{"Project name": "Atlas Migration"}, Hours=0))
    rows.append(_row(EMPLOYEES[1], PERIOD_END, **{"Project name": "Atlas Migration"}, Hours=-4))
    bad_date = _row(EMPLOYEES[2], PERIOD_END, **{"Project name": "Atlas Migration"})
    bad_date["Entry Date"] = "not-a-date"
    rows.append(bad_date)
    missing_employee = _row(EMPLOYEES[3], PERIOD_END, **{"Project name": "Beacon Analytics"})
    missing_employee["Full name"] = None
    rows.append(missing_employee)
    return write_workbook(path, rows)


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[2] / "sample-data"
    print(generate_sample(base / "clicktime-sample-synthetic.xlsx"))
    print(generate_broken_sample(base / "clicktime-sample-with-errors.xlsx"))
