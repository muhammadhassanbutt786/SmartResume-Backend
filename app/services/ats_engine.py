import re
from typing import Any


# Common filler words to exclude from keyword extraction
_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "need", "must", "we", "you",
    "they", "it", "this", "that", "these", "those", "i", "my", "your",
}


def _extract_keywords(text: str) -> set[str]:
    """Extract meaningful keywords from text."""
    words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.]*\b", text.lower())
    return {w for w in words if w not in _STOP_WORDS and len(w) > 2}


def _score_keywords(resume_text: str, jd_text: str) -> tuple[int, list[str], list[str]]:
    """Return (score 0-30, matched, missing) based on keyword overlap."""
    resume_kw = _extract_keywords(resume_text)
    jd_kw = _extract_keywords(jd_text)
    if not jd_kw:
        return 0, [], []
    matched = list(resume_kw & jd_kw)
    missing = list(jd_kw - resume_kw)
    ratio = len(matched) / len(jd_kw)
    return min(int(ratio * 30), 30), matched, missing


def _score_formatting(resume_text: str) -> tuple[int, list[str]]:
    """Rule-based formatting quality check. Returns (score 0-20, issues)."""
    issues = []
    score = 20

    if len(resume_text) < 200:
        issues.append("Resume is too short — add more detail")
        score -= 8

    if len(resume_text) > 5000:
        issues.append("Resume may be too long — aim for 1-2 pages")
        score -= 4

    # Check for common section headers
    headers = ["experience", "education", "skills"]
    missing_headers = [h for h in headers if h not in resume_text.lower()]
    if missing_headers:
        issues.append(f"Missing sections: {', '.join(missing_headers)}")
        score -= len(missing_headers) * 2

    # Check for contact info signals
    if not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", resume_text):
        issues.append("No email address detected")
        score -= 2

    return max(score, 0), issues


def _score_experience(resume_text: str, jd_text: str) -> tuple[int, str]:
    """Estimate experience relevance. Returns (score 0-20, label)."""
    jd_kw = _extract_keywords(jd_text)
    resume_kw = _extract_keywords(resume_text)
    overlap = len(jd_kw & resume_kw)

    if overlap >= 20:
        return 20, "High"
    elif overlap >= 10:
        return 13, "Medium"
    else:
        return 6, "Low"


def compute_local_ats_score(resume_text: str, jd_text: str) -> dict[str, Any]:
    """
    Compute a rule-based ATS score locally (no API call).
    Used as a fallback or pre-check before Grok analysis.

    Scoring breakdown:
      Keyword match  → 30 pts
      Skill match    → 30 pts (approximated via keyword overlap)
      Experience     → 20 pts
      Formatting     → 10 pts
      ATS compat     → 10 pts (static heuristic)
    """
    kw_score, matched, missing = _score_keywords(resume_text, jd_text)
    fmt_score, fmt_issues = _score_formatting(resume_text)
    exp_score, exp_label = _score_experience(resume_text, jd_text)

    # Skill match approximated as second keyword pass (weighted differently)
    skill_score = min(int(kw_score * 1.0), 30)

    # ATS compatibility: penalize if PDF-unfriendly patterns detected
    ats_compat = 10
    if re.search(r"[^\x00-\x7F]", resume_text):
        ats_compat -= 3  # non-ASCII chars can confuse ATS parsers

    total = kw_score + skill_score + exp_score + fmt_score + ats_compat
    kw_pct = int((len(matched) / max(len(_extract_keywords(jd_text)), 1)) * 100)

    return {
        "ats_score": min(total, 100),
        "keyword_match_percentage": kw_pct,
        "matched_skills": matched[:20],
        "missing_keywords": missing[:20],
        "experience_match": exp_label,
        "formatting_issues": fmt_issues,
        "improvement_suggestions": [
            "Add measurable achievements with numbers",
            "Include keywords from the job description naturally",
            "Use standard section headers (Experience, Education, Skills)",
        ],
    }
