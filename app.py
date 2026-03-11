import json
import os
import re

from dotenv import load_dotenv
load_dotenv()

import requests
from flask import Flask, jsonify, render_template, request

from job_scraper import extract_job_description
from resume_parser import extract_text

app = Flask(__name__)

HF_TOKEN = os.environ.get("HF_TOKEN")
API_URL = "https://router.huggingface.co/v1/chat/completions"

if not HF_TOKEN:
    raise RuntimeError("HF_TOKEN environment variable is not set.")

HEADERS = {
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json",
}


def call_llm(prompt: str) -> str:
    payload = {
        "model": "meta-llama/Meta-Llama-3-8B-Instruct",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500,
    }

    response = requests.post(API_URL, headers=HEADERS, json=payload, timeout=60)
    response.raise_for_status()

    result = response.json()
    return result["choices"][0]["message"]["content"]


def analyze_resume(resume_text: str, job_desc: str) -> dict:
    prompt = f"""
You are an AI resume analyzer.

Compare the resume with the job description.

Resume:
{resume_text}

Job Description:
{job_desc}

Return ONLY valid JSON in this format:

{{
  "score": "number between 0 and 100",
  "strengths": ["skill1", "skill2"],
  "missing_skills": ["skill1", "skill2"],
  "suggestions": ["suggestion1", "suggestion2"]
}}
"""

    response = call_llm(prompt)

    try:
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if not match:
            raise ValueError("No JSON found in model response.")

        data = json.loads(match.group())

        return {
            "score": str(data.get("score", "0")),
            "strengths": data.get("strengths", []),
            "missing_skills": data.get("missing_skills", []),
            "suggestions": data.get("suggestions", []),
        }
    except Exception:
        return {
            "score": "0",
            "strengths": [],
            "missing_skills": [],
            "suggestions": ["Could not parse AI response."],
        }


@app.route("/", methods=["GET", "POST"])
def index():
    score = None
    strengths = []
    skills = []
    suggestions = []

    if request.method == "POST":
        resume_file = request.files.get("resume")
        job_url = request.form.get("job_url", "").strip()

        if resume_file:
            resume_text = extract_text(resume_file)[:3000]
        else:
            resume_text = ""

        job_desc = extract_job_description(job_url)[:3000] if job_url else ""

        analysis = analyze_resume(resume_text, job_desc)

        score = analysis["score"]
        strengths = analysis["strengths"]
        skills = analysis["missing_skills"]
        suggestions = analysis["suggestions"]

    return render_template(
        "index.html",
        score=score,
        strengths=strengths,
        skills=skills,
        suggestions=suggestions,
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)