import unittest

import pandas as pd

from modules.recommendation_engine import (
    extract_skills,
    rank_jobs,
    summarize_skill_gaps,
)


class RecommendationEngineTests(unittest.TestCase):
    def setUp(self):
        self.jobs = pd.DataFrame(
            [
                {
                    "job_id": 1,
                    "job_title": "Data Engineer",
                    "required_skills": "Python;SQL;ETL",
                    "job_description": "Build data pipelines with Python and SQL.",
                },
                {
                    "job_id": 2,
                    "job_title": "UX Designer",
                    "required_skills": "Figma;Research",
                    "job_description": "Design accessible user experiences.",
                },
            ]
        )

    def test_extracts_whole_skill_phrases_case_insensitively(self):
        detected = extract_skills(
            "PYTHON, Power   BI, C++, and programmer",
            ["Python", "Power BI", "C++", "R"],
        )

        self.assertEqual(detected, ["Python", "Power BI", "C++"])

    def test_ranks_relevant_role_and_returns_skill_overlap(self):
        resume_text = "Data engineer building Python SQL ETL pipelines"
        detected = extract_skills(resume_text, ["Python", "SQL", "ETL", "Figma"])

        results = rank_jobs(resume_text, detected, self.jobs, top_n=1)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["job_title"], "Data Engineer")
        self.assertEqual(results[0]["matched_skills"], ["Python", "SQL", "ETL"])
        self.assertGreater(results[0]["relevance_score"], 0)
        self.assertLessEqual(results[0]["relevance_score"], 100)

    def test_summarizes_missing_skills_for_recommended_roles(self):
        resume_text = "Python and SQL data pipelines"
        results = rank_jobs(
            resume_text,
            extract_skills(resume_text, ["Python", "SQL"]),
            self.jobs,
        )

        gaps = summarize_skill_gaps(results, {"ETL": "Data Engineering"})

        etl_gap = next(gap for gap in gaps if gap["skill"] == "ETL")
        self.assertEqual(etl_gap["category"], "Data Engineering")
        self.assertEqual(etl_gap["role_count"], 1)
        self.assertEqual(etl_gap["roles"], ["Data Engineer"])

    def test_returns_empty_list_for_empty_job_data(self):
        empty_jobs = self.jobs.iloc[0:0]
        self.assertEqual(rank_jobs("Python SQL", ["Python"], empty_jobs), [])


if __name__ == "__main__":
    unittest.main()
