"""Excel and PDF export of a project or program summary."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MONEY_FORMAT = '#,##0.00'


def _money(value) -> str:
    if value is None:
        return "-"
    return f"{Decimal(str(value)):,.2f}"


def _pct(value) -> str:
    if value is None:
        return "-"
    return f"{Decimal(str(value)):.1f}%"


PROJECT_FIELDS: list[tuple[str, str]] = [
    ("project_name", "Project"),
    ("program_name", "Program"),
    ("status", "Status"),
    ("start_date", "Start"),
    ("target_end_date", "Target end"),
    ("approved_budget", "Approved budget"),
    ("actual_cost", "Actual cost"),
    ("remaining_budget", "Remaining"),
    ("burn_pct", "Burn %"),
    ("elapsed_pct", "Elapsed %"),
    ("projected_cost_at_completion", "Projected at completion (est.)"),
    ("variance_amount", "Variance $"),
    ("variance_pct", "Variance %"),
    ("hours", "Hours"),
    ("unrated_hours", "Unrated hours"),
    ("blended_hours", "Blended-rate hours"),
    ("health", "Status flag"),
]


def project_workbook(summary: dict, breakdowns: dict[str, list[dict]], trend: list[dict]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Summary"
    sheet["A1"] = f"Project summary — {summary['project_name']}"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} — projections are estimates"
    row_index = 4
    for key, label in PROJECT_FIELDS:
        sheet.cell(row=row_index, column=1, value=label).font = Font(bold=True)
        value = summary.get(key)
        cell = sheet.cell(row=row_index, column=2, value=float(value) if isinstance(value, Decimal) else value)
        if isinstance(value, Decimal):
            cell.number_format = MONEY_FORMAT
        row_index += 1
    sheet.column_dimensions["A"].width = 32
    sheet.column_dimensions["B"].width = 26

    for dimension, rows in breakdowns.items():
        tab = workbook.create_sheet(dimension[:31])
        headers = ["Label", "Hours", "Cost", "Unrated hours", "Blended hours", "Entries"]
        tab.append(headers)
        for cell in tab[1]:
            cell.font = Font(bold=True)
        for row in rows:
            tab.append(
                [
                    row["label"],
                    float(row["hours"]),
                    float(row["cost"]),
                    float(row["unrated_hours"]),
                    float(row["blended_hours"]),
                    row["entry_count"],
                ]
            )
        tab.column_dimensions["A"].width = 34

    trend_sheet = workbook.create_sheet("Trend")
    trend_sheet.append(["Month", "Hours", "Cost", "Cumulative cost"])
    for cell in trend_sheet[1]:
        cell.font = Font(bold=True)
    for point in trend:
        trend_sheet.append(
            [point["month"], float(point["hours"]), float(point["cost"]), float(point["cumulative_cost"])]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def program_workbook(summary: dict) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Program summary"
    sheet["A1"] = f"Program summary — {summary['program_name']}"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} — projections are estimates"

    totals = [
        ("Projects", summary["project_count"]),
        ("Approved budget", summary["approved_budget"]),
        ("Actual cost", summary["actual_cost"]),
        ("Remaining", summary["remaining_budget"]),
        ("Burn %", summary["burn_pct"]),
        ("Projected at completion (est.)", summary["projected_cost_at_completion"]),
        ("Variance $", summary["variance_amount"]),
        ("Status flag", summary["health"]),
    ]
    row_index = 4
    for label, value in totals:
        sheet.cell(row=row_index, column=1, value=label).font = Font(bold=True)
        cell = sheet.cell(row=row_index, column=2, value=float(value) if isinstance(value, Decimal) else value)
        if isinstance(value, Decimal):
            cell.number_format = MONEY_FORMAT
        row_index += 1
    sheet.column_dimensions["A"].width = 32
    sheet.column_dimensions["B"].width = 26

    detail = workbook.create_sheet("Projects")
    labels = [label for _key, label in PROJECT_FIELDS]
    detail.append(labels)
    for cell in detail[1]:
        cell.font = Font(bold=True)
    for project in summary["projects"]:
        detail.append(
            [
                float(project[key]) if isinstance(project.get(key), Decimal) else project.get(key)
                for key, _label in PROJECT_FIELDS
            ]
        )
    detail.column_dimensions["A"].width = 30

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _pdf(title: str, rows: list[list[str]], subtitle: str) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=landscape(letter), title=title)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Paragraph(subtitle, styles["Normal"]), Spacer(1, 12)]
    table = Table(rows, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9ca3af")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(table)
    document.build(story)
    return buffer.getvalue()


def project_pdf(summary: dict, breakdowns: dict[str, list[dict]]) -> bytes:
    rows = [["Metric", "Value"]]
    for key, label in PROJECT_FIELDS:
        value = summary.get(key)
        if key.endswith("_pct"):
            rows.append([label, _pct(value)])
        elif isinstance(value, Decimal):
            rows.append([label, _money(value)])
        else:
            rows.append([label, "-" if value is None else str(value)])
    for row in breakdowns.get("employee", [])[:15]:
        rows.append([f"By employee — {row['label']}", f"{_money(row['cost'])} ({row['hours']} h)"])
    return _pdf(
        f"Project summary — {summary['project_name']}",
        rows,
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Projected cost at completion is a run-rate estimate.",
    )


def program_pdf(summary: dict) -> bytes:
    rows = [["Project", "Budget", "Actual", "Remaining", "Burn %", "Projected (est.)", "Variance $", "Flag"]]
    for project in summary["projects"]:
        rows.append(
            [
                project["project_name"],
                _money(project["approved_budget"]),
                _money(project["actual_cost"]),
                _money(project["remaining_budget"]),
                _pct(project["burn_pct"]),
                _money(project["projected_cost_at_completion"]),
                _money(project["variance_amount"]),
                project["health"],
            ]
        )
    rows.append(
        [
            "TOTAL",
            _money(summary["approved_budget"]),
            _money(summary["actual_cost"]),
            _money(summary["remaining_budget"]),
            _pct(summary["burn_pct"]),
            _money(summary["projected_cost_at_completion"]),
            _money(summary["variance_amount"]),
            summary["health"],
        ]
    )
    return _pdf(
        f"Program summary — {summary['program_name']}",
        rows,
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Projected cost at completion is a run-rate estimate.",
    )
