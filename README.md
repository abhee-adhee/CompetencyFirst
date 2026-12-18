# CompetencyFirst
CompetencyFirst is a local, deterministic recruitment screening MVP for qualification-first review. It reduces exposure to irrelevant demographic information and provides a transparent mechanism for detecting potential demographic influence through counterfactual testing. It does not claim to eliminate bias and it never makes a final hiring decision.

## Problem
Resume screening can expose recruiters and ranking systems to names, gender indicators, locations, age, and other information unrelated to job performance. Hidden or opaque scoring also makes review difficult.

## Solution
CompetencyFirst accepts a structured job description and multiple PDF resumes, extracts text locally, masks common personal identifiers, extracts job-relevant evidence, calculates an explainable score, ranks candidates by anonymous code, runs counterfactual sensitivity checks, and records recruiter decisions in the SQLite.

## Features

- Offline PDF extraction with PyMuPDF
- Optional spaCy NER with deterministic regex fallback
- Expandable local skill dictionary in `data/skills.json`
- Regex-based experience and education normalization
- Exact skill matching plus TF-IDF/cosine project relevance
- Local `all-MiniLM-L6-v2` semantic evidence for potential skill and project matches, with cached embeddings and configurable thresholds
- Transparent weighted score: skills 40%, experience 25%, projects 20%, education 10%, certifications 5%
- Anonymous ranking, post-screening identity reveal, and evidence-based explanations
- Counterfactual name, gender, and location audit with Plotly visualization
- Human review with required rejection reason
- Persistent Applicant Portal submissions visible in the Manager application queue
- Multiple local Manager and Applicant accounts with role-aware sign-in and account creation
- Manager-controlled profile selection that unlocks Technical Assessment and Scenario-Based Questions
- Deterministic local AI-style assessment scoring with technical marks, scenario marks, combined marks, and evidence-based feedback
- SQLite audit log for scores, bias checks, and recruiter decisions
- Graceful handling of unreadable, empty, duplicate, and invalid resumes

## Architecture

`app.py` owns the Streamlit workflow and session state. `modules/` contains small deterministic processing units. `database/` owns the SQLite schema and persistence. `utils/` contains shared validation and text normalization. No network request or external inference service is used.

## Tech stack

Python 3.11+, Streamlit, PyMuPDF, spaCy, scikit-learn, pandas, NumPy, SQLite, and Plotly. The code also runs on Python 3.10 where the installed package versions permit it.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The first screening run loads the local `all-MiniLM-L6-v2` Sentence Transformer model. The model may need to be downloaded once during installation/setup; after it is available in the local model cache, matching runs locally without an inference API. If the model is unavailable, the matcher falls back to local TF-IDF similarity and keeps semantic evidence non-authoritative.

The spaCy English model is optional. The app works with regex and dictionary extraction if it is absent. For stronger local NER, install it separately after dependencies are installed:

```powershell
python -m spacy download en_core_web_sm
```

That command downloads a local model; the application itself does not call an API.

## Run

```powershell
streamlit run app.py
```

Use the sidebar's **Load demo workspace** button to load the included job description and five fictional resumes immediately. For a real run, parse a job description, upload multiple PDFs, inspect anonymous rankings, review the bias audit, and save human decisions.

The login page supports multiple local accounts. Existing demo credentials are `manager` / `manager123` for recruiter features and `applicant` / `applicant123` for the Applicant Portal. Use **Create Account** to register additional Manager or Applicant users; usernames must be unique and passwords must contain at least six characters. Applicant uploads are stored in SQLite, so they appear under **Applicant Applications** in the Manager workspace and can be added to the anonymous profile ranking. Selecting an application changes its status to `Selected` and unlocks both assessments for that applicant. Manager decisions are stored separately from profile scores as `Shortlist`, `Select`, `Do Not Select`, or `Needs Review`, with notes.

Assessment answers are evaluated locally and deterministically. Technical answers receive marks for evidence such as data cleaning, Pandas, SQL aggregation, query ordering, and model evaluation metrics. Scenario answers receive marks for investigation, prioritization, stakeholder communication, data-quality handling, mitigation, and documentation. The application stores technical, scenario, combined assessment scores, and concise feedback; this assessment score is separate from the resume profile score and never makes the manager's decision.

## Scoring methodology

Each component is normalized to 0-100 and combined as:

`final_score = skills * .40 + experience * .25 + projects * .20 + education * .10 + certifications * .05`

Scores are clamped to 0-100. Experience is based only on explicit durations. Skills are exact dictionary matches. Project relevance uses TF-IDF cosine similarity. Identity and demographic fields are not scoring inputs.

Semantic similarity is supporting evidence only. Exact skills are reported separately from strong semantic matches, while borderline values are shown as potential matches. The deterministic Python scorer remains responsible for the final profile score. When education, certifications, or another category is not required by the job, its unused weight is proportionally redistributed across applicable categories.

Recommendations are configurable in `modules/scorer.py`: 90+ Excellent, 75+ Strong, 60+ Moderate, below 60 Weak.

## Bias audit methodology

For each candidate, the system appends counterfactual name, gender, and location values, then reruns the exact same scoring pipeline. A zero difference means no score change was detected under that test; a nonzero difference is reported as a potential bias signal. This is a diagnostic sensitivity test, not proof of fairness or discrimination.

## Testing

```powershell
python -m pytest -q
```

Tests cover PDF extraction, anonymization, skill matching, score calculation, and the requirement that irrelevant counterfactual attributes do not alter scores.

## Limitations and future improvements

Resume layouts, scanned image PDFs, nuanced certification equivalence, and multilingual NER need more robust local models. Future versions could add OCR as an optional local dependency, configurable extraction rules, recruiter authentication, immutable hash-chained audit events, calibration reports, and broader fairness evaluation across curated synthetic test sets.
