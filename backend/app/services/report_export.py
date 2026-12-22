import csv
import io
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.utils.helpers import sanitize_csv_cell


def build_weekly_report_csv(report: Dict[str, Any], username: str) -> str:
    """Export weekly report data as a safe CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)
    period = report["period"]
    metrics = report["metrics"]
    comp = report["comparison"]

    writer.writerow(["DevPulse Weekly Productivity Report"])
    writer.writerow(["GitHub User", sanitize_csv_cell(username)])
    writer.writerow(["Period Start", period["start_date"]])
    writer.writerow(["Period End", period["end_date"]])
    writer.writerow([])
    writer.writerow(["Metric", "Current Week", "Previous Week", "Notes"])
    writer.writerow(["Total Contributions (GraphQL)", metrics["total_contributions"], comp["previous_total_contributions"], f"Delta: {comp['contributions_delta']} ({comp['contributions_pct_change']}%)"])
    writer.writerow(["Active Repositories (Events)", metrics["active_repositories_count"], comp["previous_active_repositories_count"], ""])
    writer.writerow(["Commits (Public Events)", metrics["commits_from_events"], comp["previous_commits_from_events"], ""])
    writer.writerow(["Pull Requests (Public Events)", metrics["pull_requests_from_events"], comp["previous_pull_requests_from_events"], ""])
    writer.writerow(["Issues (Public Events)", metrics["issues_from_events"], comp["previous_issues_from_events"], ""])
    writer.writerow(["Most Active Repository", sanitize_csv_cell(metrics["most_active_repository"] or "N/A"), "", ""])
    writer.writerow(["Most Active Language", sanitize_csv_cell(metrics["most_active_language"] or "N/A"), "", ""])
    writer.writerow([])
    writer.writerow(["Daily Breakdown"])
    writer.writerow(["Date", "Contributions"])
    for day in report.get("daily_breakdown", []):
        writer.writerow([day.get("date"), day.get("count", 0)])
    writer.writerow([])
    writer.writerow(["Active Repositories"])
    writer.writerow(["Repository", "Events", "Primary Language"])
    for repo in report.get("active_repositories", []):
        writer.writerow([sanitize_csv_cell(repo["full_name"]), repo["events"], sanitize_csv_cell(repo["language"])])
    writer.writerow([])
    writer.writerow(["Limitations", sanitize_csv_cell(report.get("limitations", ""))])

    return output.getvalue()


def build_weekly_report_pdf(report: Dict[str, Any], username: str) -> bytes:
    """Export weekly report data as a polished PDF document."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DevPulseTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "DevPulseSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=16,
    )
    section_style = ParagraphStyle(
        "DevPulseSection",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=14,
        spaceAfter=8,
    )
    note_style = ParagraphStyle(
        "DevPulseNote",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#64748b"),
        leading=12,
    )

    period = report["period"]
    metrics = report["metrics"]
    comp = report["comparison"]

    elements = [
        Paragraph("DevPulse Weekly Productivity Report", title_style),
        Paragraph(
            f"GitHub Account: <b>@{username}</b> &nbsp;|&nbsp; Week: {period['start_date']} to {period['end_date']}",
            subtitle_style,
        ),
        Paragraph("Summary Metrics", section_style),
    ]

    summary_rows = [
        ["Metric", "Current Week", "Previous Week"],
        ["Total Contributions (GitHub GraphQL)", str(metrics["total_contributions"]), str(comp["previous_total_contributions"])],
        ["Active Repositories (Events)", str(metrics["active_repositories_count"]), str(comp["previous_active_repositories_count"])],
        ["Commits (Public Events)", str(metrics["commits_from_events"]), str(comp["previous_commits_from_events"])],
        ["Pull Requests (Public Events)", str(metrics["pull_requests_from_events"]), str(comp["previous_pull_requests_from_events"])],
        ["Issues (Public Events)", str(metrics["issues_from_events"]), str(comp["previous_issues_from_events"])],
        ["Most Active Repository", str(metrics["most_active_repository"] or "N/A"), "-"],
        ["Most Active Language", str(metrics["most_active_language"] or "N/A"), "-"],
    ]
    summary_table = Table(summary_rows, colWidths=[3.4 * inch, 1.8 * inch, 1.8 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(summary_table)

    if report.get("active_repositories"):
        elements.append(Paragraph("Active Repositories", section_style))
        repo_rows = [["Repository", "Events", "Primary Language"]]
        for repo in report["active_repositories"]:
            repo_rows.append([repo["full_name"], str(repo["events"]), repo["language"]])
        repo_table = Table(repo_rows, colWidths=[3.8 * inch, 1.2 * inch, 2.0 * inch])
        repo_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(repo_table)

    elements.append(Spacer(1, 18))
    elements.append(Paragraph(f"<b>Data Limitations:</b> {report.get('limitations', '')}", note_style))

    doc.build(elements)
    return buffer.getvalue()
