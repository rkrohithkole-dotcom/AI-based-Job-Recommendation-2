import re
import unicodedata
from collections import defaultdict
from typing import Any, Iterable, Mapping, Sequence

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


JOB_COLUMNS = {"job_id", "job_title", "required_skills", "job_description"}


def _skill_pattern(skill: str) -> re.Pattern[str]:
    escaped = re.escape(unicodedata.normalize("NFKC", skill.strip()))
    escaped = escaped.replace(r"\ ", r"\s+")
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)


def extract_skills(text: str, skill_catalog: Iterable[str]) -> list[str]:
    """Find catalog skills as whole phrases, ignoring case and repeated matches."""
    normalized_text = unicodedata.normalize("NFKC", text)
    found = []
    seen = set()
    for skill in skill_catalog:
        canonical_skill = str(skill).strip()
        key = canonical_skill.casefold()
        if canonical_skill and key not in seen and _skill_pattern(canonical_skill).search(normalized_text):
            found.append(canonical_skill)
            seen.add(key)
    return found


def _split_required_skills(value: Any) -> list[str]:
    if pd.isna(value):
        return []
    return [skill.strip() for skill in str(value).split(";") if skill.strip()]


def rank_jobs(
    resume_text: str,
    resume_skills: Sequence[str],
    jobs: pd.DataFrame,
    top_n: int | None = None,
) -> list[dict[str, Any]]:
    """Rank jobs by TF-IDF cosine similarity and exact required-skill overlap.

    The returned relevance score is a comparison indicator, not a probability
    of being hired or a measure of a candidate's overall suitability.
    """
    missing_columns = JOB_COLUMNS.difference(jobs.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Jobs dataset is missing required columns: {missing}")
    if jobs.empty:
        return []

    resume_text = unicodedata.normalize("NFKC", resume_text).strip()
    job_texts = []
    required_skills_by_job = []
    for _, job in jobs.iterrows():
        required = _split_required_skills(job["required_skills"])
        required_skills_by_job.append(required)
        job_texts.append(
            " ".join(
                [
                    str(job["job_title"] or ""),
                    str(job["job_description"] or ""),
                    " ".join(required),
                ]
            )
        )

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[\w][\w+#.-]*\b",
        )
        vectors = vectorizer.fit_transform([resume_text, *job_texts])
        text_similarities = cosine_similarity(vectors[0:1], vectors[1:]).ravel()
    except ValueError as exc:
        if "empty vocabulary" not in str(exc).casefold():
            raise
        text_similarities = [0.0] * len(jobs)

    resume_skill_keys = {skill.casefold() for skill in resume_skills}
    recommendations = []
    for index, (_, job) in enumerate(jobs.iterrows()):
        required = required_skills_by_job[index]
        matched = [skill for skill in required if skill.casefold() in resume_skill_keys]
        missing = [skill for skill in required if skill.casefold() not in resume_skill_keys]
        coverage = len(matched) / len(required) if required else 0.0
        text_similarity = float(text_similarities[index])
        score = (
            0.75 * text_similarity + 0.25 * coverage
            if resume_skill_keys
            else text_similarity
        )
        recommendations.append(
            {
                "job_id": job["job_id"],
                "job_title": str(job["job_title"]),
                "job_description": str(job["job_description"]),
                "required_skills": required,
                "matched_skills": matched,
                "missing_skills": missing,
                "skill_coverage": coverage,
                "text_similarity": text_similarity,
                "relevance_score": round(score * 100, 1),
            }
        )

    recommendations.sort(
        key=lambda item: (
            -item["relevance_score"],
            -len(item["matched_skills"]),
            item["job_title"].casefold(),
        )
    )
    return recommendations[:top_n] if top_n is not None else recommendations


def summarize_skill_gaps(
    recommendations: Sequence[Mapping[str, Any]],
    skill_categories: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Summarize skills not detected in the recommended roles."""
    categories = {
        skill.casefold(): category
        for skill, category in (skill_categories or {}).items()
    }
    gaps: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"skill": "", "category": "Other", "role_count": 0, "roles": []}
    )
    for recommendation in recommendations:
        for skill in recommendation["missing_skills"]:
            key = str(skill).casefold()
            gap = gaps[key]
            gap["skill"] = str(skill)
            gap["category"] = categories.get(key, "Other")
            gap["role_count"] += 1
            gap["roles"].append(str(recommendation["job_title"]))

    return sorted(
        gaps.values(),
        key=lambda gap: (-gap["role_count"], gap["skill"].casefold()),
    )
