import os
import re
from collections import Counter
from PyPDF2 import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "had",
    "you", "your", "are", "was", "were", "will", "would", "shall", "should",
    "can", "could", "may", "might", "into", "onto", "about", "their", "there",
    "them", "they", "his", "her", "our", "out", "all", "any", "not", "but",
    "job", "role", "work", "works", "working", "experience", "requirements",
    "required", "ability", "skills", "skill", "candidate", "applicant", "using"
}


def extract_text_from_pdf(file_path):
    text = []
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
    except Exception:
        return ""
    return "\n".join(text)


def extract_text_from_docx(file_path):
    try:
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
    except Exception:
        return ""


def extract_text_from_cv(file_path):
    _, ext = os.path.splitext(file_path.lower())

    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    elif ext == ".doc":
        return ""
    return ""


def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s+#.\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize_text(text):
    text = clean_text(text)
    words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b", text)
    return [word for word in words if word not in STOPWORDS]


def keyword_match_score(cv_text, job_text):
    cv_tokens = set(tokenize_text(cv_text))
    job_tokens = set(tokenize_text(job_text))

    if not job_tokens:
        return 0.0, []

    matched = sorted(cv_tokens.intersection(job_tokens))
    score = (len(matched) / len(job_tokens)) * 100
    return round(min(score, 100), 2), matched


def tfidf_similarity_score(cv_text, job_text):
    cv_text = clean_text(cv_text)
    job_text = clean_text(job_text)

    if not cv_text.strip() or not job_text.strip():
        return 0.0

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf_matrix = vectorizer.fit_transform([cv_text, job_text])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return round(similarity * 100, 2)
    except Exception:
        return 0.0


def calculate_match_score(cv_text, job_requirements, job_description="", job_title=""):
    """
    Improved score using:
    - keyword overlap
    - TF-IDF cosine similarity
    Returns:
    final_score, matched_keywords, keyword_score, semantic_score
    """
    combined_job_text = f"{job_title} {job_description} {job_requirements}".strip()

    keyword_score, matched_keywords = keyword_match_score(cv_text, combined_job_text)
    semantic_score = tfidf_similarity_score(cv_text, combined_job_text)

    # weighted final score
    final_score = (0.4 * keyword_score) + (0.6 * semantic_score)
    final_score = round(min(final_score, 100), 2)

    return final_score, matched_keywords, keyword_score, semantic_score


def extract_top_keywords(text, limit=8):
    tokens = tokenize_text(text)
    if not tokens:
        return []

    freq = Counter(tokens)
    return [word for word, _ in freq.most_common(limit)]


def generate_candidate_summary(full_name, cv_text, matched_keywords, score):
    top_keywords = extract_top_keywords(cv_text, limit=6)

    if not cv_text.strip():
        return f"{full_name} submitted a CV, but the system could not extract readable text from the file."

    keyword_text = ", ".join(top_keywords) if top_keywords else "general professional experience"
    matched_text = ", ".join(matched_keywords[:6]) if matched_keywords else "limited direct alignment"

    if score >= 75:
        verdict = "strong alignment with the role requirements"
    elif score >= 50:
        verdict = "moderate alignment with the role requirements"
    elif score >= 30:
        verdict = "partial alignment with the role requirements"
    else:
        verdict = "low alignment with the role requirements"

    return (
        f"{full_name} appears to have experience in {keyword_text}. "
        f"The CV shows {matched_text}. "
        f"Overall, the candidate demonstrates {verdict}, "
        f"with an estimated match score of {score}%."
    )