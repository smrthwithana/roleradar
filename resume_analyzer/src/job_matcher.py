from __future__ import annotations

import re
from typing import Any

from .skill_extractor import extract_keywords, extract_skills


def _token_set(text: str) -> set[str]:
    return {token.lower() for token in re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{2,}", text or "")}


def calculate_text_similarity(resume_text: str, job_description: str) -> float:
    """Return cosine similarity between resume and job text, with a token fallback."""
    if not resume_text.strip() or not job_description.strip():
        return 0.0

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([resume_text, job_description])
        return float(cosine_similarity(matrix[0], matrix[1])[0][0])
    except Exception:
        resume_tokens = _token_set(resume_text)
        job_tokens = _token_set(job_description)
        if not resume_tokens or not job_tokens:
            return 0.0
        return len(resume_tokens & job_tokens) / len(resume_tokens | job_tokens)


def _percentage(value: float) -> float:
    return round(max(0.0, min(1.0, value)) * 100, 1)


def compare_resume_to_job(
    resume_text: str,
    job_description: str,
    resume_skills: list[str] | None = None,
    job_skills: list[str] | None = None,
) -> dict[str, Any]:
    resume_skills = resume_skills if resume_skills is not None else extract_skills(resume_text)
    job_skills = job_skills if job_skills is not None else extract_skills(job_description)

    resume_skill_set = set(resume_skills)
    job_skill_set = set(job_skills)
    matched_skills = sorted(resume_skill_set & job_skill_set, key=str.lower)
    missing_skills = sorted(job_skill_set - resume_skill_set, key=str.lower)

    text_similarity = calculate_text_similarity(resume_text, job_description)
    skill_score = len(matched_skills) / len(job_skill_set) if job_skill_set else 0.0

    job_keywords = extract_keywords(job_description, top_n=18)
    resume_text_lower = resume_text.lower()
    matched_keywords = [keyword for keyword in job_keywords if keyword.lower() in resume_text_lower]
    missing_keywords = [keyword for keyword in job_keywords if keyword not in matched_keywords]
    keyword_score = len(matched_keywords) / len(job_keywords) if job_keywords else text_similarity

    if job_skill_set:
        overall = (0.50 * skill_score) + (0.40 * text_similarity) + (0.10 * keyword_score)
    else:
        overall = (0.70 * text_similarity) + (0.30 * keyword_score)

    return {
        "score": int(round(_percentage(overall))),
        "text_similarity_percentage": _percentage(text_similarity),
        "skill_match_percentage": _percentage(skill_score),
        "keyword_match_percentage": _percentage(keyword_score),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "job_skills": sorted(job_skill_set, key=str.lower),
        "resume_skills": sorted(resume_skill_set, key=str.lower),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
    }


def generate_improvement_suggestions(analysis: dict[str, Any]) -> list[str]:
    score = int(analysis.get("score", 0))
    missing_skills = analysis.get("missing_skills", []) or []
    missing_keywords = analysis.get("missing_keywords", []) or []
    matched_skills = analysis.get("matched_skills", []) or []

    suggestions: list[str] = []

    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        suggestions.append(f"Add project, coursework, or work examples that demonstrate these target skills: {top_missing}.")

    if missing_keywords:
        top_keywords = ", ".join(missing_keywords[:5])
        suggestions.append(f"Mirror important job-description language where it is truthful and specific: {top_keywords}.")

    if len(matched_skills) < 4:
        suggestions.append("Add a compact technical skills section near the top so recruiters can scan your strongest tools quickly.")

    if score < 50:
        suggestions.append("Tailor the resume summary and first two project bullets directly to this job before applying.")
    elif score < 75:
        suggestions.append("Strengthen the highest-impact missing skills and add measurable outcomes to relevant bullets.")
    else:
        suggestions.append("The resume is a strong fit. Polish impact metrics, role keywords, and recent project details before submission.")

    suggestions.append("Use numbers where possible: accuracy gains, reduced processing time, dashboard adoption, revenue impact, or data volume.")

    return suggestions
