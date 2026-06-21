from __future__ import annotations

from typing import Any

from .skill_extractor import ROLE_SKILLS


def recommend_roles(resume_skills: list[str], top_n: int = 5) -> list[dict[str, Any]]:
    resume_skill_set = set(resume_skills or [])
    recommendations: list[dict[str, Any]] = []

    for role, required_skills in ROLE_SKILLS.items():
        required_set = set(required_skills)
        matched = sorted(resume_skill_set & required_set, key=str.lower)
        missing = sorted(required_set - resume_skill_set, key=str.lower)
        score = round((len(matched) / len(required_set)) * 100, 1) if required_set else 0.0

        recommendations.append(
            {
                "role": role,
                "score": score,
                "matched_skills": matched,
                "missing_skills": missing,
                "matched_count": len(matched),
                "required_count": len(required_set),
            }
        )

    recommendations.sort(
        key=lambda item: (item["score"], item["matched_count"], -len(item["missing_skills"])),
        reverse=True,
    )
    return recommendations[:top_n]


def recommendation_summary(recommendations: list[dict[str, Any]]) -> str:
    if not recommendations:
        return "No role recommendations available yet."

    best = recommendations[0]
    if best["score"] <= 0:
        return "Add more recognizable technical skills to generate stronger role recommendations."

    return f"Best fit: {best['role']} ({best['score']}% skill overlap)."
