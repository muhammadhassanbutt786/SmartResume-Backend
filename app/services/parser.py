import re
import io
from typing import Any

import pdfplumber
import docx


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file_bytes: bytes, content_type: str) -> str:
    if "pdf" in content_type:
        return extract_text_from_pdf(file_bytes)
    return extract_text_from_docx(file_bytes)


# ---------------------------------------------------------------------------
# Field extractors
# ---------------------------------------------------------------------------

def _extract_email(text: str) -> str:
    match = re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text, re.IGNORECASE)
    return match.group(0) if match else ""


def _extract_phone(text: str) -> str:
    match = re.search(r"(\+?\d[\d\s\-().]{7,}\d)", text)
    return match.group(0).strip() if match else ""


def _extract_name(text: str) -> str:
    """Heuristic: first non-empty line that looks like a name."""
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # Skip lines that look like headers or contact info
        if re.search(r"[@|/\\]|http|www|\d{5}", line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
            return line
    return ""


def _extract_section(text: str, *headers: str) -> str:
    """Extract text block following any of the given section headers."""
    pattern = r"(?i)(?:" + "|".join(re.escape(h) for h in headers) + r")\s*[:\-]?\s*\n(.*?)(?=\n[A-Z][A-Z\s]{2,}\n|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    return match.group(1).strip() if match else ""


def _extract_skills(text: str) -> list[str]:
    block = _extract_section(text, "Skills", "Technical Skills", "Core Skills", "Key Skills")
    if not block:
        return []
    # Split on commas, pipes, bullets, newlines
    raw = re.split(r"[,|\n•·\-–]+", block)
    return [s.strip() for s in raw if 2 < len(s.strip()) < 40]


def _extract_experience(text: str) -> list[dict[str, Any]]:
    block = _extract_section(text, "Experience", "Work Experience", "Professional Experience", "Employment")
    if not block:
        return []

    entries = []
    # Split on lines that look like job titles / company names (capitalized, short)
    chunks = re.split(r"\n(?=[A-Z][^\n]{5,60}\n)", block)
    for chunk in chunks:
        lines = [l.strip() for l in chunk.splitlines() if l.strip()]
        if not lines:
            continue
        # First line → role or company
        role_line = lines[0]
        duration_match = re.search(r"(\d{4}\s*[-–]\s*(?:\d{4}|present|current))", chunk, re.IGNORECASE)
        entries.append({
            "role": role_line,
            "company": lines[1] if len(lines) > 1 else "",
            "duration": duration_match.group(0) if duration_match else "",
            "details": lines[2:6],  # up to 4 bullet points
        })
    return entries[:10]  # cap at 10 entries


def _extract_education(text: str) -> list[dict[str, str]]:
    block = _extract_section(text, "Education", "Academic Background", "Qualifications")
    if not block:
        return []

    entries = []
    chunks = re.split(r"\n(?=[A-Z])", block)
    for chunk in chunks:
        lines = [l.strip() for l in chunk.splitlines() if l.strip()]
        if not lines:
            continue
        year_match = re.search(r"\b(19|20)\d{2}\b", chunk)
        entries.append({
            "institution": lines[0],
            "degree": lines[1] if len(lines) > 1 else "",
            "year": year_match.group(0) if year_match else "",
        })
    return entries[:5]


def _extract_projects(text: str) -> list[dict[str, str]]:
    block = _extract_section(text, "Projects", "Personal Projects", "Key Projects")
    if not block:
        return []

    entries = []
    chunks = re.split(r"\n(?=[A-Z])", block)
    for chunk in chunks:
        lines = [l.strip() for l in chunk.splitlines() if l.strip()]
        if not lines:
            continue
        entries.append({
            "name": lines[0],
            "description": " ".join(lines[1:3]),
        })
    return entries[:8]


# ---------------------------------------------------------------------------
# Main parse function
# ---------------------------------------------------------------------------

def parse_resume(text: str) -> dict[str, Any]:
    """Parse raw resume text into structured JSON."""
    return {
        "name": _extract_name(text),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "skills": _extract_skills(text),
        "experience": _extract_experience(text),
        "education": _extract_education(text),
        "projects": _extract_projects(text),
    }
