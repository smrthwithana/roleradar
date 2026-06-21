from __future__ import annotations

from html import escape
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database import fetch_history, init_db, save_analysis
from src.job_matcher import compare_resume_to_job, generate_improvement_suggestions
from src.recommender import recommend_roles, recommendation_summary
from src.report_generator import analysis_to_csv_bytes, analysis_to_pdf_bytes
from src.resume_parser import ResumeParserError, extract_resume_sections, extract_text_from_pdf
from src.skill_extractor import extract_keywords, extract_skills


st.set_page_config(
    page_title="Resume Analyzer",
    layout="wide",
)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1180px;
            padding-top: 1.4rem;
            padding-bottom: 2rem;
        }
        h1, h2, h3 {
            letter-spacing: 0;
        }
        .section-title {
            color: #0f172a;
            font-size: 1.05rem;
            font-weight: 700;
            margin: 0.4rem 0 0.35rem 0;
        }
        .pill {
            display: inline-block;
            border-radius: 999px;
            padding: 0.28rem 0.62rem;
            margin: 0.16rem 0.18rem 0.16rem 0;
            font-size: 0.86rem;
            line-height: 1.2rem;
            border: 1px solid transparent;
        }
        .pill.matched {
            background: #ecfdf5;
            color: #065f46;
            border-color: #a7f3d0;
        }
        .pill.missing {
            background: #fff7ed;
            color: #9a3412;
            border-color: #fed7aa;
        }
        .pill.neutral {
            background: #eff6ff;
            color: #1d4ed8;
            border-color: #bfdbfe;
        }
        .small-muted {
            color: #64748b;
            font-size: 0.9rem;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 0.85rem 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_pills(items: list[str], css_class: str) -> None:
    if not items:
        st.caption("No items found.")
        return

    html = " ".join(f'<span class="pill {css_class}">{escape(str(item))}</span>' for item in items)
    st.markdown(html, unsafe_allow_html=True)


def score_gauge(score: float, title: str) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=float(score),
            number={"suffix": "%", "font": {"size": 34}},
            title={"text": title, "font": {"size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": "#0f766e"},
                "bgcolor": "white",
                "borderwidth": 1,
                "bordercolor": "#e2e8f0",
                "steps": [
                    {"range": [0, 45], "color": "#fee2e2"},
                    {"range": [45, 75], "color": "#fef3c7"},
                    {"range": [75, 100], "color": "#dcfce7"},
                ],
            },
        )
    )
    fig.update_layout(height=260, margin=dict(l=20, r=20, t=45, b=10), paper_bgcolor="white")
    return fig


def missing_skills_chart(missing_skills: list[str]) -> go.Figure:
    if missing_skills:
        df = pd.DataFrame({"Skill": missing_skills, "Gap": [1] * len(missing_skills)})
        fig = px.bar(df, x="Gap", y="Skill", orientation="h", color_discrete_sequence=["#f97316"])
        fig.update_layout(
            height=max(260, 42 * len(missing_skills)),
            xaxis_visible=False,
            yaxis_title=None,
            showlegend=False,
            margin=dict(l=10, r=20, t=10, b=10),
            paper_bgcolor="white",
            plot_bgcolor="white",
        )
        fig.update_traces(hovertemplate="%{y}<extra></extra>")
        return fig

    fig = go.Figure()
    fig.add_annotation(
        text="No missing skills detected",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=18, color="#0f766e"),
    )
    fig.update_layout(height=260, xaxis_visible=False, yaxis_visible=False, paper_bgcolor="white")
    return fig


def role_recommendation_frame(recommendations: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Role": item["role"],
                "Skill overlap": f"{item['score']}%",
                "Matched skills": ", ".join(item["matched_skills"]) or "None",
                "Next skills": ", ".join(item["missing_skills"][:5]) or "None",
            }
            for item in recommendations
        ]
    )


def run_analysis(uploaded_file, job_description: str, job_title: str) -> dict:
    resume_text = extract_text_from_pdf(uploaded_file)
    resume_sections = extract_resume_sections(resume_text)
    resume_skills = extract_skills(resume_text)
    resume_keywords = extract_keywords(resume_text, top_n=20)
    job_skills = extract_skills(job_description)
    match = compare_resume_to_job(
        resume_text=resume_text,
        job_description=job_description,
        resume_skills=resume_skills,
        job_skills=job_skills,
    )
    recommendations = recommend_roles(resume_skills, top_n=5)

    analysis = {
        **match,
        "resume_filename": uploaded_file.name,
        "job_title": job_title.strip() or "Pasted job description",
        "job_description": job_description.strip(),
        "resume_text": resume_text,
        "resume_sections": resume_sections,
        "resume_keywords": resume_keywords,
        "recommendations": recommendations,
    }
    analysis["suggestions"] = generate_improvement_suggestions(analysis)
    analysis["history_id"] = save_analysis(analysis)
    return analysis


apply_styles()
init_db()

st.title("Resume Analyzer and Job Recommendation Engine")

with st.sidebar:
    st.header("Analysis History")
    history = fetch_history(limit=20)
    if hasattr(history, "empty") and not history.empty:
        st.dataframe(
            history[["created_at", "resume_filename", "job_title", "match_score", "skill_match_percentage"]],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.caption("Saved analyses will appear here.")

with st.form("resume_analysis_form", clear_on_submit=False):
    left, right = st.columns([0.92, 1.08], gap="large")
    with left:
        uploaded_file = st.file_uploader("Resume PDF", type=["pdf"], accept_multiple_files=False)
        job_title = st.text_input("Target role or job title", placeholder="Data Analyst")
    with right:
        job_description = st.text_area(
            "Job description",
            height=260,
            placeholder="Paste the job description here...",
        )

    submitted = st.form_submit_button("Analyze Resume", use_container_width=True)

if submitted:
    if uploaded_file is None:
        st.error("Upload a resume PDF before running the analysis.")
    elif not uploaded_file.name.lower().endswith(".pdf"):
        st.error("Only PDF resumes are supported.")
    elif not job_description.strip():
        st.error("Paste a job description before running the analysis.")
    else:
        try:
            with st.spinner("Analyzing resume and job description..."):
                st.session_state["analysis"] = run_analysis(uploaded_file, job_description, job_title)
            st.success(f"Analysis saved to SQLite history with ID {st.session_state['analysis']['history_id']}.")
        except ResumeParserError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Something went wrong while analyzing the resume: {exc}")

analysis = st.session_state.get("analysis")

if analysis:
    st.divider()
    st.subheader("Match Overview")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Match score", f"{analysis['score']}/100")
    metric_cols[1].metric("Skill match", f"{analysis['skill_match_percentage']}%")
    metric_cols[2].metric("Text similarity", f"{analysis['text_similarity_percentage']}%")
    metric_cols[3].metric("Keyword match", f"{analysis['keyword_match_percentage']}%")

    chart_left, chart_right = st.columns([0.9, 1.1], gap="large")
    with chart_left:
        st.plotly_chart(score_gauge(analysis["skill_match_percentage"], "Skill match"), use_container_width=True)
    with chart_right:
        st.plotly_chart(missing_skills_chart(analysis["missing_skills"]), use_container_width=True)

    tabs = st.tabs(["Skills", "Recommendations", "Resume Profile", "Exports"])

    with tabs[0]:
        matched_col, missing_col = st.columns(2, gap="large")
        with matched_col:
            st.markdown('<div class="section-title">Matched Skills</div>', unsafe_allow_html=True)
            render_pills(analysis["matched_skills"], "matched")
        with missing_col:
            st.markdown('<div class="section-title">Missing Skills</div>', unsafe_allow_html=True)
            render_pills(analysis["missing_skills"], "missing")

        st.markdown('<div class="section-title">Job Skills Detected</div>', unsafe_allow_html=True)
        render_pills(analysis["job_skills"], "neutral")

    with tabs[1]:
        st.markdown(f'<p class="small-muted">{escape(recommendation_summary(analysis["recommendations"]))}</p>', unsafe_allow_html=True)
        st.dataframe(role_recommendation_frame(analysis["recommendations"]), hide_index=True, use_container_width=True)

        st.markdown('<div class="section-title">Improvement Suggestions</div>', unsafe_allow_html=True)
        for suggestion in analysis["suggestions"]:
            st.write(f"- {suggestion}")

    with tabs[2]:
        st.markdown('<div class="section-title">Resume Skills</div>', unsafe_allow_html=True)
        render_pills(analysis["resume_skills"], "neutral")

        st.markdown('<div class="section-title">Resume Keywords</div>', unsafe_allow_html=True)
        render_pills(analysis["resume_keywords"], "neutral")

        for name, content in analysis["resume_sections"].items():
            with st.expander(name.replace("_", " ").title(), expanded=name in {"skills", "experience"}):
                st.write(content or "No clear section detected.")

    with tabs[3]:
        csv_bytes = analysis_to_csv_bytes(analysis)
        st.download_button(
            "Download CSV Report",
            data=csv_bytes,
            file_name="resume_analysis_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

        try:
            pdf_bytes = analysis_to_pdf_bytes(analysis)
            st.download_button(
                "Download PDF Report",
                data=pdf_bytes,
                file_name="resume_analysis_report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except RuntimeError as exc:
            st.warning(str(exc))
