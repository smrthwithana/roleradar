from __future__ import annotations

from collections import Counter
import re


ROLE_SKILLS: dict[str, list[str]] = {
    "Data Analyst": [
        "Python",
        "SQL",
        "Excel",
        "Pandas",
        "NumPy",
        "Statistics",
        "Data Cleaning",
        "Data Visualization",
        "Tableau",
        "Power BI",
        "Dashboarding",
        "A/B Testing",
    ],
    "AI Engineer": [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "PyTorch",
        "TensorFlow",
        "LLM",
        "LangChain",
        "Prompt Engineering",
        "MLOps",
        "Vector Databases",
        "APIs",
    ],
    "ML Engineer": [
        "Python",
        "Machine Learning",
        "Scikit-learn",
        "Feature Engineering",
        "Model Deployment",
        "Docker",
        "FastAPI",
        "MLflow",
        "AWS",
        "GCP",
        "Azure",
        "Kubernetes",
    ],
    "Python Developer": [
        "Python",
        "OOP",
        "Django",
        "Flask",
        "FastAPI",
        "REST API",
        "Unit Testing",
        "Git",
        "SQL",
        "PostgreSQL",
        "AsyncIO",
    ],
    "Backend Developer": [
        "Python",
        "Django",
        "Flask",
        "FastAPI",
        "REST API",
        "SQL",
        "PostgreSQL",
        "Redis",
        "Docker",
        "Microservices",
        "Authentication",
        "Cloud",
    ],
    "Data Engineer": [
        "Python",
        "SQL",
        "ETL",
        "Airflow",
        "Spark",
        "Kafka",
        "Data Warehousing",
        "AWS",
        "GCP",
        "Azure",
        "dbt",
        "Snowflake",
    ],
    "NLP Engineer": [
        "Python",
        "NLP",
        "NLTK",
        "spaCy",
        "Transformers",
        "Hugging Face",
        "LLM",
        "Text Classification",
        "Named Entity Recognition",
        "Embeddings",
        "Vector Databases",
    ],
}


EXTRA_SKILLS = [
    "JavaScript",
    "TypeScript",
    "Java",
    "C++",
    "HTML",
    "CSS",
    "React",
    "Streamlit",
    "SQLite",
    "MongoDB",
    "MySQL",
    "Linux",
    "CI/CD",
    "NoSQL",
    "API Design",
    "Data Modeling",
    "Data Mining",
    "Regression",
    "Classification",
    "Clustering",
    "Computer Vision",
    "Generative AI",
]


SKILL_ALIASES: dict[str, list[str]] = {
    "A/B Testing": ["ab testing", "a b testing", "a/b test"],
    "APIs": ["api", "apis"],
    "AsyncIO": ["asyncio", "async io", "asynchronous python"],
    "AWS": ["amazon web services", "aws"],
    "CI/CD": ["ci cd", "ci/cd", "continuous integration", "continuous deployment"],
    "C++": ["c++", "cpp"],
    "Data Visualization": ["data visualisation", "visualization", "visualisation", "charts"],
    "Data Warehousing": ["data warehouse", "warehouse modeling", "warehousing"],
    "dbt": ["dbt", "data build tool"],
    "Deep Learning": ["deep learning", "neural network", "neural networks"],
    "Django": ["django"],
    "Docker": ["docker", "containerization", "containers"],
    "ETL": ["etl", "elt", "data pipeline", "data pipelines"],
    "FastAPI": ["fastapi", "fast api"],
    "Feature Engineering": ["feature engineering", "feature extraction"],
    "GCP": ["google cloud", "gcp"],
    "Git": ["git", "github", "gitlab"],
    "Hugging Face": ["hugging face", "huggingface"],
    "LangChain": ["langchain", "lang chain"],
    "LLM": ["llm", "llms", "large language model", "large language models"],
    "Machine Learning": ["machine learning", "ml"],
    "Microservices": ["microservice", "microservices"],
    "MLOps": ["mlops", "model monitoring", "model lifecycle"],
    "Named Entity Recognition": ["named entity recognition", "ner"],
    "NLP": ["nlp", "natural language processing"],
    "NLTK": ["nltk"],
    "NumPy": ["numpy", "np"],
    "OOP": ["oop", "object oriented programming", "object-oriented programming"],
    "Pandas": ["pandas"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Power BI": ["power bi", "powerbi"],
    "Prompt Engineering": ["prompt engineering", "prompt design"],
    "PyTorch": ["pytorch", "torch"],
    "REST API": ["rest api", "restful api", "rest apis", "restful apis"],
    "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "spaCy": ["spacy", "spaCy"],
    "SQL": ["sql"],
    "TensorFlow": ["tensorflow", "tensor flow"],
    "Text Classification": ["text classification", "document classification"],
    "Transformers": ["transformer models", "transformers", "bert", "gpt"],
    "Unit Testing": ["unit testing", "pytest", "unittest"],
    "Vector Databases": ["vector database", "vector databases", "vector db", "pinecone", "faiss", "chroma"],
}


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "have",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "with",
    "will",
    "you",
    "your",
    "we",
    "our",
    "their",
    "using",
    "use",
    "used",
    "work",
    "team",
    "role",
    "skills",
    "experience",
}


try:
    from nltk.stem import PorterStemmer

    STEMMER = PorterStemmer()
except Exception:
    STEMMER = None


def get_role_skill_database() -> dict[str, list[str]]:
    return {role: skills.copy() for role, skills in ROLE_SKILLS.items()}


def get_all_skills() -> list[str]:
    skills: set[str] = set(EXTRA_SKILLS)
    for role_skills in ROLE_SKILLS.values():
        skills.update(role_skills)
    skills.update(SKILL_ALIASES)
    return sorted(skills, key=str.lower)


def _skill_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias.lower())
    escaped = escaped.replace(r"\ ", r"[\s\-/]+")
    return re.compile(rf"(?<![a-z0-9+#.]){escaped}(?![a-z0-9+#.])", re.IGNORECASE)


def _aliases_for(skill: str) -> list[str]:
    aliases = SKILL_ALIASES.get(skill, [])
    values = [skill, *aliases]
    return sorted(set(values), key=len, reverse=True)


def extract_skills(text: str, skill_catalog: list[str] | None = None) -> list[str]:
    if not text:
        return []

    catalog = skill_catalog or get_all_skills()
    found: set[str] = set()

    for skill in catalog:
        for alias in _aliases_for(skill):
            if _skill_pattern(alias).search(text):
                found.add(skill)
                break

    return sorted(found, key=str.lower)


def _frequency_keywords(text: str, top_n: int) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{2,}", text.lower())
    normalized = []
    for token in tokens:
        if token in STOP_WORDS:
            continue
        normalized.append(STEMMER.stem(token) if STEMMER else token)
    return [word for word, _ in Counter(normalized).most_common(top_n)]


def extract_keywords(text: str, top_n: int = 20) -> list[str]:
    """Extract important words and short phrases using TF-IDF with a frequency fallback."""
    if not text or not text.strip():
        return []

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=120,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z+#.\-]{2,}\b",
        )
        matrix = vectorizer.fit_transform([text])
        terms = vectorizer.get_feature_names_out()
        scores = matrix.toarray()[0]
        ranked = sorted(zip(terms, scores), key=lambda item: item[1], reverse=True)
        keywords = [
            term
            for term, score in ranked
            if score > 0 and len(term) > 2 and not term.replace(" ", "").isdigit()
        ]
        return keywords[:top_n]
    except Exception:
        return _frequency_keywords(text, top_n)


def extract_resume_profile(text: str) -> dict[str, list[str]]:
    return {
        "skills": extract_skills(text),
        "keywords": extract_keywords(text),
    }
