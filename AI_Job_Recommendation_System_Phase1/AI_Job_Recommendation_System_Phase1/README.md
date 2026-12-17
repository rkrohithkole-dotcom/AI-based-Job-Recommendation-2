# Career Atlas — AI Job Recommendation System

Career Atlas is a local Streamlit prototype that compares a resume with a small
sample job dataset. It implements the requested development phases from resume
parsing through a recommendation dashboard.

## What is implemented

| Phase | Feature |
|---|---|
| 1 — Accounts | SQLite-backed registration and login, a personal account dashboard, and a searchable read-only user directory for signed-in users. The first registered account is assigned the Admin role. Password hashes are never shown in the directory. |
| 2 — Resume Parser | Extracts selectable text from PDF and DOCX files, including DOCX tables. Scanned/image-only PDFs are reported as unsupported. |
| 3 — NLP and Skill Extraction | Normalizes resume text and detects whole skill phrases from `data/skills_dataset.csv`, case-insensitively. |
| 4 — TF-IDF and Cosine Similarity | Compares the resume text with each sample job's title, description, and required skills using unigram/bigram TF-IDF vectors and cosine similarity. |
| 5 — Job Recommendation Engine | Ranks roles using a relevance indicator: 75% text similarity and 25% required-skill coverage when skills are detected; text similarity alone otherwise. |
| 6 — Skill Gap Analysis | Lists skills not detected in the resume that are requested by the displayed recommendations, with categories and role counts. |
| 7 — Professional Dashboard | Includes resume matching, overview metrics and charts, searchable role cards, skill-library filters, CSV report download, and a personal dashboard with current-session role matches, skill priorities, and ATS review summaries. |
| 8 — Testing and Documentation | Includes parser and recommendation-engine unit tests and this setup/methodology guide. |
| ATS Learning Suggestions | Shows direct learning-platform links for detected skill gaps. If the pasted job description has no catalog skills, users can choose a sample role to see its missing skills and course links. Also provides a Google Maps search for offline training near the entered city. |

## Data and limitations

The included synthetic job datasets provide 35 unique sample roles in the
current merged app, plus the supplied skill vocabulary. They are not live
vacancies and should not be treated as verified labor-market information.
Similarity and skill coverage are comparison signals—not a probability of
getting hired, a suitability judgment, or a guarantee of matching.

Skill extraction uses phrase matching against the supplied skill vocabulary;
it does not infer synonyms or prove proficiency. Skill gaps mean a listed skill
was not detected in the uploaded text, not that the candidate lacks it.
PDF parsing extracts selectable text only; OCR is not included.

Resumes are processed in memory by the local app session. This project does not
send resume contents to an external service or save them to disk. Google Maps
links send only missing-skill terms and the city query to Google.
Maps results are live, may vary by location, and are not a fixed verified
top-10 list. The app limits analysis to resumes no larger than 10 MB.
Personal dashboard insights use the current session's resume and ATS results;
they are not persisted to the account database.
Account records are stored in `data/users.db`; passwords are bcrypt-hashed.
The user directory is read-only and available to signed-in users.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`

## Setup and run

Open a terminal in the folder containing `app.py`, then run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.
Use `streamlit run app.py` (or `python -m streamlit run app.py`), not VS Code's
**Run Python File** command.

## Run tests

With the project's virtual environment active:

```powershell
python -m unittest discover -s tests -v
```

The tests cover selectable PDF/DOCX extraction, unsupported and textless
resumes, whole-phrase skill extraction, role ranking, score bounds, and skill
gap summaries.

## Project layout

```text
app.py
config.py
.streamlit/
  config.toml
data/
  jobs_dataset.csv
  skills_dataset.csv
jobs_dataset.csv
data skills_dataset.csv
modules/
  authentication.py
  recommendation_engine.py
  resume_parser.py
tests/
  test_authentication.py
  test_recommendation_engine.py
  test_resume_parser.py
requirements.txt
```
