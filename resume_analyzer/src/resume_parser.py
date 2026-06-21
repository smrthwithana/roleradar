from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re
from typing import Any


class ResumeParserError(ValueError):
    """Raised when a resume PDF cannot be read or parsed."""


SECTION_ALIASES = {
    "education": "education",
    "academic background": "education",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "employment history": "experience",
    "projects": "projects",
    "project experience": "projects",
    "skills": "skills",
    "technical skills": "skills",
    "core skills": "skills",
    "summary": "summary",
    "professional summary": "summary",
    "objective": "summary",
    "certifications": "certifications",
}


def _read_pdf_bytes(pdf_file: Any) -> bytes:
    if isinstance(pdf_file, bytes):
        return pdf_file

    if isinstance(pdf_file, (str, Path)):
        path = Path(pdf_file)
        if not path.exists():
            raise ResumeParserError(f"File not found: {path}")
        return path.read_bytes()

    if hasattr(pdf_file, "getvalue"):
        data = pdf_file.getvalue()
        if isinstance(data, str):
            return data.encode("utf-8")
        return bytes(data)

    if hasattr(pdf_file, "read"):
        try:
            position = pdf_file.tell()
        except Exception:
            position = None

        data = pdf_file.read()

        if position is not None:
            try:
                pdf_file.seek(position)
            except Exception:
                pass

        if isinstance(data, str):
            return data.encode("utf-8")
        return bytes(data)

    raise ResumeParserError("Unsupported PDF input. Upload a PDF file or provide a file path.")


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\xa0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(pdf_file: Any) -> str:
    """Extract readable text from a PDF using pdfplumber, then PyPDF2 as fallback."""
    data = _read_pdf_bytes(pdf_file)

    if not data or not data.lstrip().startswith(b"%PDF"):
        raise ResumeParserError("The uploaded file does not appear to be a valid PDF.")

    errors: list[str] = []

    try:
        import pdfplumber

        with pdfplumber.open(BytesIO(data)) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        text = normalize_text("\n".join(pages))
        if text:
            return text
        errors.append("pdfplumber returned no readable text")
    except Exception as exc:
        errors.append(f"pdfplumber: {exc}")

    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(BytesIO(data))
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ResumeParserError("Encrypted PDFs are not supported unless they can be opened without a password.") from exc

        pages = [(page.extract_text() or "") for page in reader.pages]
        text = normalize_text("\n".join(pages))
        if text:
            return text
        errors.append("PyPDF2 returned no readable text")
    except ResumeParserError:
        raise
    except Exception as exc:
        errors.append(f"PyPDF2: {exc}")

    detail = "; ".join(errors[-2:])
    raise ResumeParserError(f"Unable to extract readable text from this PDF. {detail}")


def _canonical_heading(line: str) -> str | None:
    cleaned = re.sub(r"[^a-zA-Z ]", " ", line).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)

    for heading, canonical in sorted(SECTION_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if cleaned == heading:
            return canonical
    return None


def _compact_excerpt(lines: list[str], max_chars: int = 1200) -> str:
    value = normalize_text("\n".join(line.strip() for line in lines if line.strip()))
    if len(value) <= max_chars:
        return value
    return value[: max_chars - 3].rstrip() + "..."


def _fallback_lines(text: str, patterns: list[str], max_lines: int = 10) -> str:
    combined = re.compile("|".join(patterns), re.IGNORECASE)
    lines = []
    for line in text.splitlines():
        cleaned = line.strip()
        if cleaned and combined.search(cleaned):
            lines.append(cleaned)
        if len(lines) >= max_lines:
            break
    return _compact_excerpt(lines)


def extract_resume_sections(text: str) -> dict[str, str]:
    """Best-effort section extraction for common resume headings."""
    sections: dict[str, list[str]] = {
        "summary": [],
        "skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }

    current: str | None = None
    for raw_line in normalize_text(text).splitlines():
        line = raw_line.strip()
        if not line:
            continue

        heading = _canonical_heading(line)
        if heading:
            current = heading
            continue

        if current in sections:
            sections[current].append(line)

    extracted = {name: _compact_excerpt(lines) for name, lines in sections.items()}

    if not extracted["education"]:
        extracted["education"] = _fallback_lines(
            text,
            [
                r"\bbachelor\b",
                r"\bmaster\b",
                r"\bdegree\b",
                r"\buniversity\b",
                r"\bcollege\b",
                r"\bb\.?tech\b",
                r"\bm\.?tech\b",
                r"\bb\.?sc\b",
                r"\bm\.?sc\b",
            ],
        )

    if not extracted["experience"]:
        extracted["experience"] = _fallback_lines(
            text,
            [
                r"\bexperience\b",
                r"\bintern\b",
                r"\bengineer\b",
                r"\bdeveloper\b",
                r"\banalyst\b",
                r"\bconsultant\b",
                r"\bmanager\b",
            ],
        )

    if not extracted["projects"]:
        extracted["projects"] = _fallback_lines(
            text,
            [
                r"\bproject\b",
                r"\bbuilt\b",
                r"\bdeveloped\b",
                r"\bimplemented\b",
                r"\bdeployed\b",
            ],
        )

    return extracted


def parse_resume(pdf_file: Any) -> dict[str, Any]:
    text = extract_text_from_pdf(pdf_file)
    return {
        "text": text,
        "sections": extract_resume_sections(text),
    }
