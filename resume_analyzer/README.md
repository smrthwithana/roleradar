# Resume Analyzer and Job Recommendation Engine

A Streamlit app that reads a PDF resume, extracts skills and resume sections, compares the resume with a pasted job description, scores the match, identifies missing skills, recommends job roles, stores analysis history in SQLite, and exports reports as CSV or PDF.

## Features

- Upload a resume as PDF
- Extract resume text, skills, keywords, education, experience, projects, and certifications
- Paste a target job description
- Calculate resume-job similarity and a match score out of 100
- Show matched skills and missing skills
- Recommend roles using predefined skill databases for:
  - Data Analyst
  - AI Engineer
  - ML Engineer
  - Python Developer
  - Backend Developer
  - Data Engineer
  - NLP Engineer
- Save analysis history in SQLite
- Show Plotly charts for skill match and missing skills
- Export analysis reports as CSV or PDF

## Project Structure

```text
resume_analyzer/
├── app.py
├── requirements.txt
├── README.md
├── database/
│   └── resume_analyzer.db
├── src/
│   ├── __init__.py
│   ├── resume_parser.py
│   ├── skill_extractor.py
│   ├── job_matcher.py
│   ├── recommender.py
│   ├── database.py
│   ├── report_generator.py
│   └── sample_pdf.py
└── sample_data/
    ├── sample_resume.pdf
    └── sample_job_description.txt
```

## Setup

Use Python 3.10 or newer.

```bash
cd resume_analyzer
python -m venv .venv
```

Activate the environment.

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the App

```bash
streamlit run app.py
```

Open the local URL shown by Streamlit, usually `http://localhost:8501`.

On Windows, you can also double-click `Launch Resume Analyzer.bat` from the repository root. The launcher creates a local virtual environment, installs dependencies, and starts Streamlit.

## Test With Sample Data

1. Upload `sample_data/sample_resume.pdf`.
2. Copy the contents of `sample_data/sample_job_description.txt`.
3. Paste the job description into the app.
4. Click **Analyze Resume**.

The app will create and update `database/resume_analyzer.db` automatically.

## Notes

- PDF parsing uses `pdfplumber` first and falls back to `PyPDF2`.
- NLP matching uses scikit-learn TF-IDF cosine similarity.
- Skill extraction uses a predefined role-aware skill taxonomy plus aliases.
- PDF export uses `reportlab`.
- If a PDF is scanned as an image, it may not contain extractable text. Use an OCR tool first, then upload the text-based PDF.
