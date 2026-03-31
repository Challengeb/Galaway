import os
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_ai_candidate_summary(full_name, job_title, cv_text, job_requirements, fallback_summary):
    """
    Use OpenAI to generate a concise HR-facing candidate summary.
    Falls back to the local summary if the API fails or key is missing.
    """
    if not os.getenv("OPENAI_API_KEY"):
        return fallback_summary

    prompt = f"""
You are assisting an HR consultancy.
Summarize the candidate for internal HR review.

Candidate name: {full_name}
Job title: {job_title}

Job requirements:
{job_requirements}

Candidate CV text:
{cv_text[:6000]}

Write a concise professional summary with:
1. candidate background
2. likely strengths
3. likely gaps
4. suitability for the role

Keep it under 120 words.
"""

    try:
        response = client.responses.create(
            model="gpt-5.4",
            input=prompt
        )
        text = getattr(response, "output_text", "").strip()
        return text if text else fallback_summary
    except Exception as e:
        print("OpenAI summary error:", e)
        return fallback_summary


def generate_candidate_notification(full_name, job_title, match_score, ai_summary):
    """
    Generate a short admin notification message for strong candidates.
    """
    if not os.getenv("OPENAI_API_KEY"):
        return f"Strong candidate alert: {full_name} applied for {job_title} with a match score of {match_score}%."

    prompt = f"""
You are assisting an HR admin dashboard.
Write a very short professional notification for an HR officer.

Candidate: {full_name}
Job title: {job_title}
Match score: {match_score}%
Summary: {ai_summary}

Write 1 short alert message, under 40 words.
"""

    try:
        response = client.responses.create(
            model="gpt-5.4",
            input=prompt
        )
        text = getattr(response, "output_text", "").strip()
        return text if text else f"Strong candidate alert: {full_name} applied for {job_title} with a match score of {match_score}%."
    except Exception as e:
        print("OpenAI notification error:", e)
        return f"Strong candidate alert: {full_name} applied for {job_title} with a match score of {match_score}%."