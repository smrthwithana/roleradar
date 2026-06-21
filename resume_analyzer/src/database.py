from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "database" / "resume_analyzer.db"


def init_db(db_path: str | Path = DB_PATH) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                resume_filename TEXT,
                job_title TEXT,
                match_score INTEGER NOT NULL,
                text_similarity_percentage REAL,
                skill_match_percentage REAL,
                keyword_match_percentage REAL,
                matched_skills TEXT,
                missing_skills TEXT,
                recommended_roles TEXT,
                suggestions TEXT,
                job_description TEXT,
                resume_text_excerpt TEXT
            )
            """
        )
        conn.commit()
    return path


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True)


def save_analysis(analysis: dict[str, Any], db_path: str | Path = DB_PATH) -> int:
    path = init_db(db_path)
    recommendations = analysis.get("recommendations", [])
    compact_recommendations = [
        {
            "role": item.get("role"),
            "score": item.get("score"),
            "matched_skills": item.get("matched_skills", []),
        }
        for item in recommendations
    ]

    with sqlite3.connect(path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analysis_history (
                created_at,
                resume_filename,
                job_title,
                match_score,
                text_similarity_percentage,
                skill_match_percentage,
                keyword_match_percentage,
                matched_skills,
                missing_skills,
                recommended_roles,
                suggestions,
                job_description,
                resume_text_excerpt
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                analysis.get("resume_filename", ""),
                analysis.get("job_title", ""),
                int(analysis.get("score", 0)),
                float(analysis.get("text_similarity_percentage", 0)),
                float(analysis.get("skill_match_percentage", 0)),
                float(analysis.get("keyword_match_percentage", 0)),
                _json(analysis.get("matched_skills", [])),
                _json(analysis.get("missing_skills", [])),
                _json(compact_recommendations),
                _json(analysis.get("suggestions", [])),
                analysis.get("job_description", "")[:5000],
                analysis.get("resume_text", "")[:1500],
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def _json_to_text(value: str, roles: bool = False) -> str:
    try:
        parsed = json.loads(value or "[]")
    except json.JSONDecodeError:
        return value or ""

    if roles:
        return ", ".join(f"{item.get('role')} ({item.get('score')}%)" for item in parsed)

    if isinstance(parsed, list):
        return ", ".join(str(item) for item in parsed)
    return str(parsed)


def fetch_history(limit: int = 50, db_path: str | Path = DB_PATH):
    path = init_db(db_path)
    with sqlite3.connect(path) as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                created_at,
                resume_filename,
                job_title,
                match_score,
                skill_match_percentage,
                matched_skills,
                missing_skills,
                recommended_roles
            FROM analysis_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    columns = [
        "id",
        "created_at",
        "resume_filename",
        "job_title",
        "match_score",
        "skill_match_percentage",
        "matched_skills",
        "missing_skills",
        "recommended_roles",
    ]

    try:
        import pandas as pd

        df = pd.DataFrame(rows, columns=columns)
        if not df.empty:
            df["matched_skills"] = df["matched_skills"].apply(_json_to_text)
            df["missing_skills"] = df["missing_skills"].apply(_json_to_text)
            df["recommended_roles"] = df["recommended_roles"].apply(lambda value: _json_to_text(value, roles=True))
        return df
    except Exception:
        return [dict(zip(columns, row)) for row in rows]


def clear_history(db_path: str | Path = DB_PATH) -> None:
    path = init_db(db_path)
    with sqlite3.connect(path) as conn:
        conn.execute("DELETE FROM analysis_history")
        conn.commit()
