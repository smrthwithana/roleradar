from __future__ import annotations

from pathlib import Path


def _escape_pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def create_sample_resume_pdf(path: str | Path) -> Path:
    """Create a small text-based PDF without external dependencies."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "Aarav Sharma",
        "Data Analyst | Python Developer",
        "Email: aarav.sharma@example.com | Bengaluru, India",
        "",
        "SUMMARY",
        "Data analyst with experience building dashboards, ETL workflows, and Python analytics tools.",
        "",
        "SKILLS",
        "Python, SQL, Pandas, NumPy, Excel, Tableau, Power BI, Data Visualization, Statistics, Git, Streamlit, SQLite",
        "",
        "EXPERIENCE",
        "Data Analyst Intern - InsightWorks Analytics",
        "Built automated sales dashboards in Power BI and Tableau for weekly business reviews.",
        "Cleaned customer datasets with Python, Pandas, and SQL, reducing manual reporting time by 35 percent.",
        "",
        "PROJECTS",
        "Resume Analyzer: Streamlit app that extracts PDF text, matches job descriptions, and stores results in SQLite.",
        "Retail Forecasting: Used scikit-learn regression models to predict weekly demand from historical sales data.",
        "",
        "EDUCATION",
        "B.Tech in Computer Science, ABC Institute of Technology",
        "",
        "CERTIFICATIONS",
        "Google Data Analytics Certificate",
    ]

    text_commands = ["BT", "/F1 10 Tf", "72 740 Td", "14 TL"]
    for index, line in enumerate(lines):
        if index:
            text_commands.append("T*")
        text_commands.append(f"({_escape_pdf_text(line)}) Tj")
    text_commands.append("ET")
    stream = "\n".join(text_commands).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )

    output_path.write_bytes(bytes(pdf))
    return output_path


if __name__ == "__main__":
    create_sample_resume_pdf(Path(__file__).resolve().parents[1] / "sample_data" / "sample_resume.pdf")
