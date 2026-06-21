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
    initial_sidebar_state="collapsed",
)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --app-bg: #f4f7fb;
            --surface: #ffffff;
            --surface-soft: #f8fafc;
            --line: #dbe4ef;
            --text: #102033;
            --muted: #65758b;
            --primary: #2563eb;
            --primary-dark: #1d4ed8;
            --accent: #0f9f8f;
            --warning: #e86f24;
        }
        .stApp {
            background: var(--app-bg);
            color: var(--text);
        }
        header[data-testid="stHeader"] {
            background: transparent;
        }
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stToolbar"] {
            display: none;
        }
        .block-container {
            max-width: 1240px;
            padding-top: 1.1rem;
            padding-bottom: 2.6rem;
        }
        h1, h2, h3 {
            letter-spacing: 0;
            color: var(--text);
        }
        p, span, label, div {
            color: inherit;
        }
        .brand-row {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            margin-bottom: 1.1rem;
        }
        .brand-mark {
            align-items: center;
            background: linear-gradient(135deg, var(--primary), var(--accent));
            border-radius: 8px;
            color: #ffffff;
            display: flex;
            font-weight: 800;
            height: 42px;
            justify-content: center;
            width: 42px;
        }
        .brand-title {
            color: var(--text);
            font-size: 1.45rem;
            font-weight: 800;
            line-height: 1.1;
        }
        .intro-panel,
        [data-testid="stForm"] {
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 8px;
            box-shadow: 0 14px 32px rgba(15, 23, 42, 0.06);
        }
        [data-testid="stForm"] {
            padding: 1.1rem 1.15rem 1.2rem;
        }
        [data-testid="stForm"] label,
        [data-testid="stFileUploader"] label,
        [data-testid="stTextInput"] label,
        [data-testid="stTextArea"] label {
            color: var(--text);
            font-weight: 650;
        }
        input, textarea {
            color: var(--text) !important;
            background: var(--surface-soft) !important;
            border-color: var(--line) !important;
        }
        textarea {
            min-height: 244px !important;
        }
        input::placeholder,
        textarea::placeholder {
            color: #8794a8 !important;
        }
        section[data-testid="stFileUploaderDropzone"] {
            background: var(--surface-soft);
            border-color: var(--line);
        }
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] {
            background: var(--primary) !important;
            border: 1px solid var(--primary) !important;
            border-radius: 8px !important;
            box-shadow: 0 8px 18px rgba(37, 99, 235, 0.18);
            color: #ffffff !important;
            font-weight: 750 !important;
            min-height: 2.55rem;
            padding: 0.55rem 1rem !important;
        }
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"]:hover {
            background: var(--primary-dark) !important;
            border-color: var(--primary-dark) !important;
        }
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] *,
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] p,
        section[data-testid="stFileUploaderDropzone"] button[data-testid="stBaseButton-secondary"] span {
            color: #ffffff !important;
        }
        div[data-testid="stFileUploaderFile"] {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 8px;
            color: var(--text);
        }
        div[data-testid="stFormSubmitButton"] button {
            background: linear-gradient(135deg, var(--primary), var(--accent)) !important;
            border: 0 !important;
            border-radius: 8px !important;
            box-shadow: 0 12px 26px rgba(37, 99, 235, 0.20);
            color: #ffffff !important;
            font-size: 1rem;
            font-weight: 800 !important;
            min-height: 3rem;
        }
        div[data-testid="stFormSubmitButton"] button:hover {
            filter: brightness(0.96);
            box-shadow: 0 14px 30px rgba(37, 99, 235, 0.28);
        }
        div[data-testid="stFormSubmitButton"] button *,
        div[data-testid="stFormSubmitButton"] button p,
        div[data-testid="stFormSubmitButton"] button span {
            color: #ffffff !important;
        }
        div[data-testid="stDownloadButton"] button {
            border: 1px solid var(--primary) !important;
            border-radius: 8px !important;
            color: var(--primary-dark) !important;
            font-weight: 750 !important;
        }
        div[data-testid="stDownloadButton"] button *,
        div[data-testid="stDownloadButton"] button p,
        div[data-testid="stDownloadButton"] button span {
            color: var(--primary-dark) !important;
        }
        .section-title {
            color: var(--text);
            font-size: 1.05rem;
            font-weight: 700;
            margin: 0.4rem 0 0.35rem 0;
        }
        .overview-grid {
            display: grid;
            gap: 1rem;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            margin: 0.65rem 0 1rem;
        }
        .metric-card {
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 8px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.05);
            min-height: 102px;
            padding: 1rem 1.05rem;
        }
        .metric-label {
            color: var(--muted);
            font-size: 0.88rem;
            font-weight: 700;
            margin-bottom: 0.55rem;
        }
        .metric-value {
            color: var(--text);
            font-size: 2rem;
            font-weight: 800;
            line-height: 1;
        }
        .chart-panel {
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 8px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.05);
            padding: 0.45rem 0.45rem 0;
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
            background: #e8fbf5;
            color: #076356;
            border-color: #a7f3d0;
        }
        .pill.missing {
            background: #fff4eb;
            color: #a33d0b;
            border-color: #fdc99d;
        }
        .pill.neutral {
            background: #eef5ff;
            color: var(--primary-dark);
            border-color: #bfd7ff;
        }
        .small-muted {
            color: var(--muted);
            font-size: 0.9rem;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.55rem;
        }
        .stTabs [data-baseweb="tab"] {
            color: var(--muted);
            font-weight: 700;
        }
        .stTabs [aria-selected="true"] {
            color: var(--primary-dark);
        }
        [data-testid="stDataFrame"] {
            background: var(--surface);
        }
        hr {
            border-color: var(--line);
        }
        @media (max-width: 900px) {
            .overview-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        @media (max-width: 640px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .overview-grid {
                grid-template-columns: 1fr;
            }
            .metric-value {
                font-size: 1.7rem;
            }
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


def render_brand_header() -> None:
    st.markdown(
        """
        <div class="brand-row">
            <div class="brand-mark">RA</div>
            <div class="brand-title">Resume Analyzer</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_cards(analysis: dict) -> None:
    cards = [
        ("Match score", f"{analysis['score']}/100"),
        ("Skill match", f"{analysis['skill_match_percentage']}%"),
        ("Text similarity", f"{analysis['text_similarity_percentage']}%"),
        ("Keyword match", f"{analysis['keyword_match_percentage']}%"),
    ]
    html = ['<div class="overview-grid">']
    for label, value in cards:
        html.append(
            f'<div class="metric-card"><div class="metric-label">{escape(label)}</div>'
            f'<div class="metric-value">{escape(value)}</div></div>'
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def score_gauge(score: float, title: str) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=float(score),
            number={"suffix": "%", "font": {"size": 34}},
            title={"text": title, "font": {"size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": "#2563eb"},
                "bgcolor": "#ffffff",
                "borderwidth": 1,
                "bordercolor": "#dbe4ef",
                "steps": [
                    {"range": [0, 45], "color": "#fee4e2"},
                    {"range": [45, 75], "color": "#fff0bf"},
                    {"range": [75, 100], "color": "#d8f7ee"},
                ],
            },
        )
    )
    fig.update_layout(
        height=300,
        margin=dict(l=18, r=18, t=52, b=16),
        paper_bgcolor="#ffffff",
        font=dict(color="#102033"),
    )
    return fig


def missing_skills_chart(missing_skills: list[str]) -> go.Figure:
    if missing_skills:
        df = pd.DataFrame({"Skill": missing_skills, "Gap": [1] * len(missing_skills)})
        fig = px.bar(df, x="Gap", y="Skill", orientation="h", color_discrete_sequence=["#e86f24"])
        fig.update_layout(
            height=max(300, 54 * len(missing_skills)),
            xaxis_visible=False,
            yaxis_title=None,
            showlegend=False,
            margin=dict(l=10, r=20, t=18, b=18),
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#102033"),
        )
        fig.update_yaxes(autorange="reversed", tickfont=dict(color="#102033"))
        fig.update_traces(hovertemplate="%{y}<extra></extra>", marker_line_width=0)
        return fig

    fig = go.Figure()
    fig.add_annotation(
        text="No missing skills detected",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=18, color="#0f9f8f"),
    )
    fig.update_layout(
        height=300,
        xaxis_visible=False,
        yaxis_visible=False,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(color="#102033"),
    )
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

render_brand_header()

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
    render_metric_cards(analysis)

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

st.divider()
with st.expander("Analysis History", expanded=False):
    history = fetch_history(limit=20)
    if hasattr(history, "empty") and not history.empty:
        st.dataframe(
            history[["created_at", "resume_filename", "job_title", "match_score", "skill_match_percentage"]],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.caption("Saved analyses will appear here.")
