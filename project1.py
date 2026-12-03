"""LLM-assisted resume screening CLI.

This tool provides decision support only. Always review candidates manually.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field, ValidationError

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
LOGGER = logging.getLogger("resume_screener")
SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class JobProfile(BaseModel):
    role: str = "Not specified"
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_experience_years: float | None = None
    education_requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    skills: list[str] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    score: float = Field(ge=0, le=100)
    details: dict[str, Any] = Field(default_factory=dict)


def get_client() -> Groq:
    """Create the API client only when a screening run actually starts."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to a .env file or environment variable."
        )
    return Groq(api_key=api_key)


def get_model_name() -> str:
    return os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def call_json_model(client: Groq, system_prompt: str, user_prompt: str) -> dict[str, Any]:
    response = client.chat.completions.create(
        model=get_model_name(),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The model returned an empty response.")
    try:
        value = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("The model returned invalid JSON.") from exc
    if not isinstance(value, dict):
        raise ValueError("The model response must be a JSON object.")
    return value


def analyze_job_description(client: Groq, description: str) -> JobProfile:
    if not description.strip():
        raise ValueError("The job description is empty.")
    schema = json.dumps(JobProfile.model_json_schema(), indent=2)
    system = (
        "You are a job-description information extraction assistant. "
        "Extract only information explicitly supported by the text. "
        "Do not infer or invent requirements. Use empty arrays for missing lists "
        "and null for missing minimum_experience_years. Return JSON matching this schema:\n"
        f"{schema}"
    )
    data = call_json_model(client, system, description)
    return JobProfile.model_validate(data)


def read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def read_docx(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    chunks = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                chunks.append(" | ".join(cells))
    return "\n".join(chunks).strip()


def extract_resume_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = read_pdf(path)
    elif suffix == ".docx":
        text = read_docx(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    if not text:
        raise ValueError(
            "No selectable text was found. This may be a scanned PDF; OCR is not included."
        )
    return text


def parse_resume(client: Groq, resume_text: str) -> ResumeProfile:
    schema = json.dumps(ResumeProfile.model_json_schema(), indent=2)
    system = (
        "You are a resume information extraction assistant. Extract facts from the "
        "resume without inventing details. Include internships in experiences. "
        "Use null for unavailable scalar values and empty arrays for missing lists. "
        "Return JSON matching this schema:\n" + schema
    )
    data = call_json_model(client, system, resume_text)
    return ResumeProfile.model_validate(data)


def score_candidate(
    client: Groq, job: JobProfile, resume: ResumeProfile
) -> MatchResult:
    schema = json.dumps(MatchResult.model_json_schema(), indent=2)
    system = (
        "You are an assistant that compares a resume with a job profile. "
        "Assess only job-related evidence: required skills, relevant experience, "
        "education requirements, and responsibilities. Do not consider or infer "
        "protected characteristics, age, gender, ethnicity, religion, disability, "
        "photographs, or other sensitive personal traits. Do not treat missing "
        "information as proof that a candidate lacks a qualification. Explain "
        "uncertainty and evidence. The score is a rough LLM-generated relevance "
        "estimate, not a probability or hiring recommendation. Return JSON matching "
        f"this schema:\n{schema}"
    )
    user = (
        "JOB PROFILE:\n"
        + job.model_dump_json(indent=2)
        + "\nRESUME:\n"
        + resume.model_dump_json(indent=2)
        + "\nIn details, include matching_skills, missing_or_unverified_skills, "
        "experience_assessment, evidence, and review_notes."
    )
    data = call_json_model(client, system, user)
    return MatchResult.model_validate(data)


def screen_resumes(
    job_description: str, resume_dir: Path, output_csv: Path | None = None
) -> list[dict[str, Any]]:
    if not resume_dir.exists() or not resume_dir.is_dir():
        raise FileNotFoundError(f"Resume folder not found: {resume_dir}")
    files = sorted(
        p for p in resume_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    if not files:
        raise FileNotFoundError(
            f"No PDF or DOCX resumes found in {resume_dir.resolve()}"
        )

    client = get_client()
    job = analyze_job_description(client, job_description)
    results: list[dict[str, Any]] = []

    for path in files:
        LOGGER.info("Processing %s", path.name)
        try:
            resume_text = extract_resume_text(path)
            profile = parse_resume(client, resume_text)
            match = score_candidate(client, job, profile)
            results.append(
                {
                    "file": path.name,
                    "name": profile.name or "Name not extracted",
                    "score": match.score,
                    "details": match.details,
                }
            )
        except (OSError, ValueError, ValidationError, Exception) as exc:
            LOGGER.exception("Could not process %s: %s", path.name, exc)
            results.append(
                {
                    "file": path.name,
                    "name": "Not processed",
                    "score": None,
                    "details": {"error": str(exc)},
                }
            )

    results.sort(
        key=lambda item: item["score"] if item["score"] is not None else -1,
        reverse=True,
    )
    if output_csv:
        export_results(results, output_csv)
    return results


def export_results(results: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=["file", "name", "score", "details"])
        writer.writeheader()
        for result in results:
            row = dict(result)
            row["details"] = json.dumps(row["details"], ensure_ascii=False)
            writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare PDF/DOCX resumes with a job description using Groq."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--job-description", help="Job description text.")
    source.add_argument("--job-file", type=Path, help="Path to a UTF-8 text file.")
    parser.add_argument("--resume-dir", type=Path, default=BASE_DIR / "resumes")
    parser.add_argument("--output-csv", type=Path, default=BASE_DIR / "results.csv")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    try:
        description = (
            args.job_description
            if args.job_description is not None
            else args.job_file.read_text(encoding="utf-8")
        )
        results = screen_resumes(description, args.resume_dir, args.output_csv)
    except (OSError, RuntimeError, ValueError) as exc:
        LOGGER.error("%s", exc)
        return 1

    print("\nCandidate results (review every result manually):")
    for index, item in enumerate(results, start=1):
        score = f"{item['score']:.1f}%" if item["score"] is not None else "Not scored"
        print(f"{index}. {item['name']} — {score} [{item['file']}]")
        if item["details"].get("error"):
            print(f"   Error: {item['details']['error']}")
    print(f"\nCSV report: {args.output_csv.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
