from __future__ import annotations

from io import BytesIO, StringIO
import csv
from typing import Any


def _join(items: list[Any], empty: str = "None") -> str:
    return ", ".join(str(item) for item in items) if items else empty


def analysis_to_csv_bytes(analysis: dict[str, Any]) -> bytes:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Section", "Metric", "Value"])

    writer.writerow(["Overview", "Resume file", analysis.get("resume_filename", "")])
    writer.writerow(["Overview", "Target role", analysis.get("job_title", "")])
    writer.writerow(["Overview", "Match score", f"{analysis.get('score', 0)}/100"])
    writer.writerow(["Overview", "Text similarity", f"{analysis.get('text_similarity_percentage', 0)}%"])
    writer.writerow(["Overview", "Skill match", f"{analysis.get('skill_match_percentage', 0)}%"])
    writer.writerow(["Overview", "Keyword match", f"{analysis.get('keyword_match_percentage', 0)}%"])
    writer.writerow(["Skills", "Matched skills", _join(analysis.get("matched_skills", []))])
    writer.writerow(["Skills", "Missing skills", _join(analysis.get("missing_skills", []))])
    writer.writerow(["Keywords", "Matched keywords", _join(analysis.get("matched_keywords", []))])
    writer.writerow(["Keywords", "Missing keywords", _join(analysis.get("missing_keywords", []))])

    for item in analysis.get("recommendations", []):
        writer.writerow(
            [
                "Recommendations",
                item.get("role", ""),
                f"{item.get('score', 0)}% overlap; matched: {_join(item.get('matched_skills', []))}",
            ]
        )

    for index, suggestion in enumerate(analysis.get("suggestions", []), start=1):
        writer.writerow(["Suggestions", f"Suggestion {index}", suggestion])

    return output.getvalue().encode("utf-8")


def analysis_to_pdf_bytes(analysis: dict[str, Any]) -> bytes:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except Exception as exc:
        raise RuntimeError("PDF export requires reportlab. Install dependencies from requirements.txt.") from exc

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    story = [Paragraph("Resume Analysis Report", styles["Title"]), Spacer(1, 0.18 * inch)]

    overview_data = [
        ["Metric", "Value"],
        ["Resume file", analysis.get("resume_filename", "")],
        ["Target role", analysis.get("job_title", "")],
        ["Match score", f"{analysis.get('score', 0)}/100"],
        ["Text similarity", f"{analysis.get('text_similarity_percentage', 0)}%"],
        ["Skill match", f"{analysis.get('skill_match_percentage', 0)}%"],
        ["Keyword match", f"{analysis.get('keyword_match_percentage', 0)}%"],
    ]
    overview_table = Table(overview_data, colWidths=[2.0 * inch, 4.1 * inch])
    overview_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    story.extend([overview_table, Spacer(1, 0.18 * inch)])

    sections = [
        ("Matched Skills", _join(analysis.get("matched_skills", []))),
        ("Missing Skills", _join(analysis.get("missing_skills", []))),
        ("Matched Keywords", _join(analysis.get("matched_keywords", []))),
        ("Missing Keywords", _join(analysis.get("missing_keywords", []))),
    ]

    for title, value in sections:
        story.append(Paragraph(title, styles["Heading2"]))
        story.append(Paragraph(value, styles["BodyText"]))
        story.append(Spacer(1, 0.12 * inch))

    story.append(Paragraph("Recommended Roles", styles["Heading2"]))
    role_rows = [["Role", "Skill overlap", "Matched skills"]]
    for item in analysis.get("recommendations", []):
        role_rows.append([item.get("role", ""), f"{item.get('score', 0)}%", _join(item.get("matched_skills", []))])
    if len(role_rows) == 1:
        role_rows.append(["No recommendation", "0%", "None"])

    role_table = Table(role_rows, colWidths=[1.7 * inch, 1.1 * inch, 3.3 * inch])
    role_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    story.extend([role_table, Spacer(1, 0.18 * inch)])

    story.append(Paragraph("Improvement Suggestions", styles["Heading2"]))
    for suggestion in analysis.get("suggestions", []):
        story.append(Paragraph(f"- {suggestion}", styles["BodyText"]))

    doc.build(story)
    return buffer.getvalue()
