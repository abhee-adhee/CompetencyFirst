"""FairHire AI: local, explainable, human-reviewed resume screening."""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from database.database import authenticate_user, create_user, fetch_application_analytics, fetch_applications, fetch_audit_rows, save_application, save_assessments, save_candidate, save_job, save_manager_decision, save_single_assessment, update_application_status
from modules.anonymizer import ResumeAnonymizer
from modules.assessment_evaluator import evaluate_assessment
from modules.audit_logger import log_screening, save_decision
from modules.bias_auditor import audit_candidate
from modules.education_extractor import extract_education
from modules.experience_extractor import extract_experience
from modules.explainer import explain_candidate
from modules.job_parser import parse_job_description
from modules.matcher import match_candidate
from modules.pdf_parser import extract_text_from_pdf
from modules.project_extractor import extract_projects
from modules.scorer import score_candidate
from modules.skill_extractor import extract_skills
from utils.validators import validate_job_description

ROOT = Path(__file__).parent
st.set_page_config(page_title="FairHire AI", page_icon="FH", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
:root { --ink:#172333; --muted:#6b7888; --line:#e4e9ef; --navy:#16324f; --blue:#2e6fbb; --green:#27805c; --amber:#b97916; --red:#c84d4d; --paper:#f7f9fb; --surface:#ffffff; }
html, body, [class*="css"] { font-family:'Segoe UI', sans-serif; color:var(--ink); }
[data-testid="stAppViewContainer"] { background:var(--paper); }
[data-testid="stHeader"] { background:transparent; }
[data-testid="stSidebar"] { background:var(--surface); border-right:1px solid var(--line); }
[data-testid="stSidebar"] * { color:var(--ink) !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 { color:var(--navy) !important; font-size:1rem; letter-spacing:.1em; }
h1, h2, h3 { font-family:'Segoe UI', sans-serif; font-weight:650; letter-spacing:-.02em; }
h1 { font-size:2rem; line-height:1.1; }
h2 { font-size:1.45rem; }
h3 { font-size:1.1rem; }
.hero { background:var(--surface); border:1px solid var(--line); border-left:4px solid var(--navy); padding:22px 26px; border-radius:8px; margin-bottom:24px; box-shadow:0 3px 12px rgba(22,50,79,.04); }
.hero h1 { margin:6px 0 8px; }
.hero p { color:var(--muted); margin:0; max-width:680px; }
.hero-kicker { color:var(--blue); font-size:.72rem; font-weight:700; text-transform:uppercase; letter-spacing:.1em; }
.metric { background:var(--surface); border:1px solid var(--line); padding:16px; border-radius:8px; box-shadow:0 3px 12px rgba(22,50,79,.04); min-height:92px; }
.metric-label { color:var(--muted); font-size:.72rem; text-transform:uppercase; letter-spacing:.07em; }
.metric-value { font:650 1.65rem 'Segoe UI'; margin-top:6px; color:var(--navy); }
.metric-help { color:var(--muted); font-size:.75rem; margin-top:3px; }
.score { color:var(--blue); font:650 2rem 'Segoe UI'; }
.badge { display:inline-block; background:#edf3fa; color:var(--blue); border-radius:4px; padding:4px 8px; margin:2px; font-size:.8rem; }
.status-badge { display:inline-block; border-radius:999px; padding:4px 9px; font-size:.74rem; font-weight:650; background:#eef2f6; color:var(--muted); }
.status-active { background:#e8f5ee; color:var(--green); }
.status-warning { background:#fff4df; color:var(--amber); }
.status-danger { background:#fdecec; color:var(--red); }
.section-label { color:var(--navy); font-size:1.05rem; font-weight:650; margin:20px 0 10px; }
.page-description { color:var(--muted); margin-top:-12px; margin-bottom:20px; }
.score-row { margin:8px 0 12px; }
.score-row-head { display:flex; justify-content:space-between; color:var(--muted); font-size:.82rem; margin-bottom:5px; }
.score-track { background:#edf1f5; border-radius:99px; height:7px; overflow:hidden; }
.score-fill { background:var(--blue); height:100%; border-radius:99px; }
.pipeline { display:flex; gap:6px; align-items:center; flex-wrap:wrap; }
.pipeline-step { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:12px 14px; min-width:112px; text-align:center; }
.pipeline-step strong { display:block; color:var(--navy); font-size:1.2rem; }
.pipeline-step span { color:var(--muted); font-size:.72rem; }
.pipeline-arrow { color:#aab5c2; }
.small-note { color:var(--muted); font-size:.88rem; }
button[kind="primary"] { background:var(--navy); border-color:var(--navy); }
[data-testid="stDataFrame"] { border:1px solid var(--line); }
[data-testid="stExpander"] { background:var(--surface); border:1px solid var(--line); border-radius:8px; }
[data-testid="stFileUploader"] { border:1px dashed #b9c7d6; border-radius:8px; background:#fbfcfe; }
</style>
""", unsafe_allow_html=True)


def init_state() -> None:
    defaults = {
        "job": None, "job_text": "", "candidates": [], "results": [], "bias": [],
        "processed": False, "authenticated": False, "user_role": None, "username": None,
        "applicant_submission": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def login_page() -> None:
    """Render the minimal sign-in presentation without changing authentication behavior."""
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] { background:#f7f8fa; }
        [data-testid="stMainBlockContainer"] { max-width:100%; padding-top:8vh; }
        .login-wrap { width:min(100%, 390px); margin:0 auto; }
        .login-brand { text-align:center; margin-bottom:28px; }
        .login-brand h1 { color:#16324f; font-size:1.7rem; font-weight:700; letter-spacing:.08em; margin:0 0 8px; }
        .login-brand p { color:#718096; font-size:.9rem; margin:0; }
        .login-panel { background:#fff; border:1px solid #e5e9ef; border-radius:10px; box-shadow:0 8px 24px rgba(22,50,79,.06); padding:28px; }
        .login-panel [data-testid="stForm"] { border:0; padding:0; }
        .login-footer { color:#9aa5b1; font-size:.76rem; text-align:center; margin-top:22px; }
        div[data-testid="stFormSubmitButton"] button { width:100%; min-height:42px; border-radius:6px; background:#16324f; border:1px solid #16324f; color:#fff; font-weight:600; }
        div[data-testid="stFormSubmitButton"] button:hover { background:#244c70; border-color:#244c70; }
        div[data-testid="stTextInput"] input { min-height:42px; border-radius:6px; border:1px solid #d5dce5; }
        div[data-testid="stTextInput"] input:focus { border-color:#4d82b8; box-shadow:0 0 0 1px #4d82b8; }
        div[role="radiogroup"] { gap:16px; }
        </style>
        <div class="login-wrap">
            <div class="login-brand">
                <h1>FAIRHIRE AI</h1>
                <p>Fair &amp; Transparent Recruitment</p>
            </div>
            <div class="login-panel">
        """,
        unsafe_allow_html=True,
    )
    sign_in_tab, create_tab = st.tabs(["Sign In", "Create Account"])
    with sign_in_tab:
        with st.form("login_form"):
            role = st.radio("Sign in as", ["Manager", "Applicant"], horizontal=True)
            username = st.text_input("Username / Email", placeholder="Enter your username or email")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In", type="primary")
    with create_tab:
        with st.form("create_account_form"):
            new_role = st.radio("Account type", ["Applicant", "Manager"], horizontal=True)
            new_username = st.text_input("Username / Email", key="new_username", placeholder="Choose a unique username")
            new_password = st.text_input("Password", key="new_password", type="password", placeholder="At least 6 characters")
            confirm_password = st.text_input("Confirm password", type="password", placeholder="Re-enter your password")
            create_submitted = st.form_submit_button("Create Account", type="primary")
    st.markdown(
        """
            </div>
            <div class="login-footer">AI-assisted recruitment &nbsp;•&nbsp; Transparent &nbsp;•&nbsp; Fair</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if submitted:
        if authenticate_user(username, password, role):
            st.session_state.authenticated = True
            st.session_state.user_role = role
            st.session_state.username = username.strip()
            st.rerun()
        else:
            st.error("Invalid local demo credentials.")
    if create_submitted:
        normalized_username = new_username.strip().lower()
        if len(normalized_username) < 3:
            st.error("Username must contain at least 3 characters.")
        elif len(new_password) < 6:
            st.error("Password must contain at least 6 characters.")
        elif new_password != confirm_password:
            st.error("Passwords do not match.")
        elif create_user(normalized_username, new_password, new_role):
            st.success("Account created. Use the Sign In tab to continue.")
        else:
            st.error("That username is already registered.")


def applicant_page() -> None:
    st.title("Applicant Portal")
    st.caption("Submit your application locally and complete assessments after manager selection.")
    applications = fetch_applications(st.session_state.username)
    with st.form("applicant_form"):
        full_name = st.text_input("Full name")
        email = st.text_input("Email address")
        resume = st.file_uploader("Resume PDF", type=["pdf"])
        submitted = st.form_submit_button("Submit application", type="primary")
    if submitted:
        if not full_name.strip() or not email.strip() or resume is None:
            st.error("Full name, email address, and a PDF resume are required.")
            return
        try:
            resume_text = extract_text_from_pdf(resume.getvalue())
        except ValueError as exc:
            st.error(str(exc))
            return
        application_id = save_application(st.session_state.username, full_name.strip(), email.strip(), resume.name, resume_text)
        st.session_state.applicant_submission = {"id": application_id, "name": full_name.strip(), "email": email.strip(), "filename": resume.name, "text": resume_text}
        st.success("Application submitted successfully. Your resume was processed locally.")
        applications = fetch_applications(st.session_state.username)
    if not applications:
        st.info("No application submitted yet.")
        return
    submission = applications[0]
    st.markdown("### Application status")
    st.write(f"Applicant: {submission['applicant_name']}")
    st.write(f"Resume: {submission['resume_filename']}")
    status = submission["status"]
    if status != "Selected":
        st.info(f"Status: {status}. The technical and scenario assessments will unlock if your profile is selected.")
    elif submission["assessment_score"] is not None:
        st.success(f"Assessment evaluation complete: {submission['assessment_score']:.1f} / 100")
        st.caption(f"Technical: {submission['technical_score'] or 0:.1f} · Scenario: {submission['scenario_score'] or 0:.1f}")


def selected_application() -> object | None:
    applications = fetch_applications(st.session_state.username)
    return applications[0] if applications else None


def technical_assessment_page() -> None:
    st.title("Technical Assessment")
    st.caption("Answer the technical questions using your own reasoning and experience.")
    submission = selected_application()
    if submission is None:
        st.info("Submit an application first.")
        return
    if submission["status"] != "Selected":
        st.warning("This assessment is locked until your profile is selected by the manager.")
        return
    with st.form(f"technical_assessment_{submission['id']}"):
        st.markdown("#### Question 1")
        q1 = st.text_area("How would you use Python and Pandas to clean a dataset containing missing values and duplicate rows?", height=130)
        st.markdown("#### Question 2")
        q2 = st.text_area("Write or describe a SQL query that returns the top five customers by total purchase amount.", height=130)
        st.markdown("#### Question 3")
        q3 = st.text_area("How would you evaluate whether a machine-learning model is performing well? Name useful metrics and explain when you would use them.", height=130)
        if st.form_submit_button("Submit technical assessment", type="primary"):
            response = f"Question 1:\n{q1}\n\nQuestion 2:\n{q2}\n\nQuestion 3:\n{q3}"
            evaluation = evaluate_assessment(response, submission["scenario_assessment"])
            save_single_assessment(submission["id"], "technical", response, evaluation)
            st.success(f"Technical assessment evaluated: {evaluation['technical_score']:.1f} / 100")


def scenario_assessment_page() -> None:
    st.title("Scenario-Based Questions")
    st.caption("Explain how you would respond in realistic workplace situations.")
    submission = selected_application()
    if submission is None:
        st.info("Submit an application first.")
        return
    if submission["status"] != "Selected":
        st.warning("This assessment is locked until your profile is selected by the manager.")
        return
    with st.form(f"scenario_assessment_{submission['id']}"):
        st.markdown("#### Scenario 1")
        q1 = st.text_area("A stakeholder says the dashboard numbers are wrong. What steps would you take before changing the report?", height=130)
        st.markdown("#### Scenario 2")
        q2 = st.text_area("You have two urgent requests from different teams and cannot finish both today. How would you prioritize and communicate?", height=130)
        st.markdown("#### Scenario 3")
        q3 = st.text_area("You discover a data-quality issue shortly before a report deadline. What would you do?", height=130)
        if st.form_submit_button("Submit scenario assessment", type="primary"):
            response = f"Scenario 1:\n{q1}\n\nScenario 2:\n{q2}\n\nScenario 3:\n{q3}"
            evaluation = evaluate_assessment(submission["technical_assessment"], response)
            save_single_assessment(submission["id"], "scenario", response, evaluation)
            st.success(f"Scenario assessment evaluated: {evaluation['scenario_score']:.1f} / 100")


def applications_page() -> None:
    page_header("Applications", "Review submitted applications, unlock assessments, and record manager outcomes.", "APPLICATIONS")
    applications = fetch_applications()
    if not applications:
        st.info("No applicant submissions yet. Applicant uploads will appear here automatically.")
        return
    st.dataframe(pd.DataFrame([{"ID": row["id"], "Applicant": row["applicant_name"], "Email": row["email"], "Resume": row["resume_filename"], "Status": row["status"], "Assessment score": f"{row['assessment_score']:.1f} / 100" if row["assessment_score"] is not None else "Pending", "Submitted": row["created_at"]} for row in applications]), use_container_width=True, hide_index=True)
    selected_id = st.selectbox("Application to update", [row["id"] for row in applications])
    selected = next(row for row in applications if row["id"] == selected_id)
    st.text_area("Resume text", value=selected["resume_text"], height=180, disabled=True)
    if st.session_state.job:
        if st.button("Evaluate in blind screening", help="Add this applicant's resume to the current profile ranking"):
            existing = {candidate["resume_filename"] for candidate in st.session_state.candidates}
            if selected["resume_filename"] in existing:
                st.info("This resume is already in the current screening results.")
            else:
                current_items = [(candidate["resume_filename"], candidate["text"]) for candidate in st.session_state.candidates]
                process_candidates(current_items + [(selected["resume_filename"], selected["resume_text"])])
                st.success("Applicant added to the anonymous profile ranking.")
    else:
        st.info("Parse a job description before evaluating applicant profiles.")
    if selected["status"] != "Selected" and st.button("Select profile", type="primary"):
        update_application_status(selected_id, "Selected")
        st.success("Profile selected. The technical and scenario assessments are now unlocked for the applicant.")
        st.rerun()
    elif selected["status"] == "Selected":
        st.success("Selected. Assessments are unlocked.")
        if selected["technical_assessment"] or selected["scenario_assessment"]:
            st.markdown("#### Submitted assessments")
            st.write("Technical assessment")
            st.write(selected["technical_assessment"] or "Not submitted")
            st.write("Scenario-based questions")
            st.write(selected["scenario_assessment"] or "Not submitted")
            if selected["assessment_score"] is not None:
                st.markdown(f"**AI assessment score: {selected['assessment_score']:.1f} / 100**")
                st.caption(f"Technical: {selected['technical_score'] or 0:.1f} · Scenario: {selected['scenario_score'] or 0:.1f}")
                st.write("Evaluation feedback")
                feedback = json.loads(selected["assessment_feedback"]) if selected["assessment_feedback"] else {}
                for section, messages in feedback.items():
                    st.markdown(f"**{section.title()}**")
                    for message in messages:
                        st.caption(message)
    st.markdown("### Manager outcome")
    st.caption("These outcomes are manager-entered application statuses, separate from the AI profile score.")
    outcome_left, outcome_right = st.columns(2)
    with outcome_left:
        if st.button("Mark as Hired", use_container_width=True):
            update_application_status(selected_id, "Hired")
            st.success("Applicant marked as hired.")
            st.rerun()
    with outcome_right:
        if st.button("Mark as Rejected", use_container_width=True):
            update_application_status(selected_id, "Rejected")
            st.success("Applicant marked as rejected.")
            st.rerun()


def analytics_page() -> None:
    page_header("Manager Analytics", "A clear view of manager-entered applicant outcomes and current pipeline health.", "ANALYTICS")
    rows = fetch_application_analytics()
    if not rows:
        st.info("Applicant outcomes will appear here after applications are reviewed.")
        return
    frame = pd.DataFrame([dict(row) for row in rows])
    hired = int((frame["status"] == "Hired").sum())
    rejected = int((frame["status"] == "Rejected").sum())
    decided = hired + rejected
    hire_rate = f"{hired / decided * 100:.0f}%" if decided else "--"
    columns = st.columns(4)
    for column, label, value in zip(columns, ["Total applicants", "Hired", "Rejected", "Hire rate"], [len(frame), hired, rejected, hire_rate]):
        with column:
            metric(label, value)
    st.markdown("### Outcome distribution")
    outcome_counts = frame["status"].replace({"Selected": "Selected for assessment", "Under Review": "Under review"}).value_counts().rename_axis("Outcome").reset_index(name="Applicants")
    chart = px.bar(outcome_counts, x="Outcome", y="Applicants", color="Outcome", text="Applicants")
    chart.update_layout(showlegend=False, height=320, margin={"t": 20, "r": 20, "b": 20, "l": 20}, yaxis_title="Applicants", xaxis_title="")
    st.plotly_chart(chart, use_container_width=True)
    st.markdown("### Applicant outcomes")
    display = frame[["applicant_name", "email", "resume_filename", "status", "updated_at"]].rename(columns={"applicant_name": "Applicant", "email": "Email", "resume_filename": "Resume", "status": "Outcome", "updated_at": "Last updated"})
    st.dataframe(display, use_container_width=True, hide_index=True)


def candidate_from_text(text: str, filename: str, code: str) -> dict:
    anonymized = ResumeAnonymizer().anonymize(text, code)
    return {
        "candidate_code": code, "resume_filename": filename, "text": text,
        "anonymized_text": anonymized.text, "skills": extract_skills(anonymized.text),
        "experience": extract_experience(anonymized.text), "education": extract_education(anonymized.text),
        "projects": extract_projects(anonymized.text), "certifications": [], "personal_fields": anonymized.detected,
    }


def process_candidates(text_items: list[tuple[str, str]]) -> None:
    job = st.session_state.job
    candidates, results, bias = [], [], []
    seen = set()
    for index, (filename, text) in enumerate(text_items, 1):
        if not text.strip() or text in seen:
            continue
        seen.add(text)
        code = f"Candidate #{index:03d}"
        candidate = candidate_from_text(text, filename, code)
        match = match_candidate(job, candidate)
        score = score_candidate(job, candidate, match)
        explanation = explain_candidate(job, candidate, match, score)
        candidate.update({"match": match, "score": score, "explanation": explanation})
        candidate_id = save_candidate(candidate)
        audit = audit_candidate(job, candidate)
        log_screening(candidate_id, score, audit)
        candidate["database_id"] = candidate_id
        candidates.append(candidate)
        results.append({"Candidate": code, "Score": score["final_score"], "Recommendation": score["recommendation"], "Skills": f"{len(match['matched_skills'])}/{len(job.get('required_skills', []))}"})
        bias.extend({"candidate": code, "attribute": item.attribute, "difference": item.difference, "status": item.status} for item in audit)
    st.session_state.candidates, st.session_state.results, st.session_state.bias = candidates, sorted(results, key=lambda row: row["Score"], reverse=True), bias
    st.session_state.processed = True


def metric(label: str, value: str | int) -> None:
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)


def page_header(title: str, description: str, eyebrow: str = "FAIRHIRE AI") -> None:
    st.markdown(f'<div class="hero"><div class="hero-kicker">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>', unsafe_allow_html=True)


def status_badge(status: str) -> str:
    normalized = status.lower().replace(" ", "-")
    tone = "status-active" if status in {"Active", "Hired", "Selected"} else "status-danger" if status in {"Rejected", "Closed"} else "status-warning" if status in {"Under Review", "Needs Review"} else ""
    return f'<span class="status-badge {tone}">{status.upper()}</span>'


def score_bar(label: str, value: float) -> None:
    safe_value = max(0, min(100, float(value)))
    st.markdown(f'<div class="score-row"><div class="score-row-head"><span>{label}</span><strong>{safe_value:.0f}</strong></div><div class="score-track"><div class="score-fill" style="width:{safe_value:.0f}%"></div></div></div>', unsafe_allow_html=True)


def dashboard() -> None:
    page_header("Recruitment dashboard", "AI-assisted recruitment with transparent and fair candidate evaluation.", "AI-ASSISTED RECRUITMENT")
    candidates = st.session_state.candidates
    applications = fetch_applications()
    scores = [item["score"]["final_score"] for item in candidates]
    shortlisted = sum(1 for row in applications if row["status"] in {"Selected", "Hired"})
    pending = sum(1 for row in applications if row["status"] in {"Under Review", "Selected"})
    metrics = [
        ("Total candidates", len(applications) or len(candidates), "All submitted profiles"),
        ("AI screened", len(candidates), "Profiles assessed"),
        ("Shortlisted", shortlisted, "Selected or hired"),
        ("Pending review", pending, "Awaiting manager action"),
    ]
    columns = st.columns(4)
    for column, (label, value, help_text) in zip(columns, metrics):
        with column:
            st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-help">{help_text}</div></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Candidate pipeline</div>', unsafe_allow_html=True)
    stages = [("Applied", len(applications)), ("AI screened", len(candidates)), ("Shortlisted", shortlisted), ("Manager review", pending), ("Selected", sum(1 for row in applications if row["status"] == "Hired"))]
    pipeline = '<div class="pipeline">' + "<span class=\"pipeline-arrow\">→</span>".join(f'<div class="pipeline-step"><strong>{count}</strong><span>{label}</span></div>' for label, count in stages) + '</div>'
    st.markdown(pipeline, unsafe_allow_html=True)
    left, right = st.columns([1.25, 1])
    with left:
        st.markdown('<div class="section-label">Current role</div>', unsafe_allow_html=True)
        if st.session_state.job:
            st.markdown(f"**{st.session_state.job['job_title']}**")
            st.caption(f"{len(st.session_state.job.get('required_skills', []))} required skills · {st.session_state.job.get('minimum_experience', 0):.1f} years minimum experience")
        else:
            st.info("Create or load a job to begin screening.")
    with right:
        st.markdown('<div class="section-label">Fairness overview</div>', unsafe_allow_html=True)
        alerts = sum(1 for item in st.session_state.bias if item["difference"] != 0)
        st.markdown(f"**Bias risk**  {status_badge('Needs Review' if alerts else 'Low Risk')}<br><small class=\"small-note\">{alerts} potential signal(s) in current tests</small>", unsafe_allow_html=True)
        st.markdown(f"**Explainability coverage**  {len(candidates)}/{len(candidates)} profiles", unsafe_allow_html=True)


def job_page() -> None:
    page_header("Jobs", "Create and manage recruitment requirements for transparent profile evaluation.", "JOB MANAGEMENT")
    st.markdown('<div class="section-label">Create or update a job</div>', unsafe_allow_html=True)
    upload = st.file_uploader("Upload a text job description", type=["txt"])
    default = st.session_state.job_text or (ROOT / "data/sample_job_description.txt").read_text(encoding="utf-8")
    text = st.text_area("Job description", value=upload.getvalue().decode("utf-8") if upload else default, height=300)
    if st.button("Parse requirements", type="primary"):
        valid, message = validate_job_description(text)
        if not valid:
            st.error(message)
        else:
            st.session_state.job_text = text
            st.session_state.job = parse_job_description(text)
            save_job(st.session_state.job, text)
            st.success("Requirements extracted. Continue to Resume Screening.")
    if st.session_state.job:
        job = st.session_state.job
        st.markdown('<div class="section-label">Extracted requirements</div>', unsafe_allow_html=True)
        st.markdown(f"### {job['job_title']}  {status_badge('Active')}", unsafe_allow_html=True)
        required = " ".join(f'<span class="badge">{skill}</span>' for skill in job["required_skills"]) or "None detected"
        preferred = " ".join(f'<span class="badge">{skill}</span>' for skill in job["preferred_skills"]) or "None detected"
        first, second, third = st.columns(3)
        with first:
            st.caption("Required skills")
            st.markdown(required, unsafe_allow_html=True)
        with second:
            st.caption("Preferred skills")
            st.markdown(preferred, unsafe_allow_html=True)
        with third:
            st.caption("Experience / education")
            st.write(f"{job['minimum_experience']:.1f} years · {job['education'] or 'Not specified'}")


def screening_page() -> None:
    page_header("AI Screening", "Evaluate candidate profiles using transparent, job-relevant criteria.", "PROFILE ASSESSMENT")
    if not st.session_state.job:
        st.info("Create a job before starting AI screening.")
        return
    st.markdown(f"**Screening for:** {st.session_state.job['job_title']}")
    st.caption("Required skills: " + ", ".join(st.session_state.job.get("required_skills", [])))
    files = st.file_uploader("Upload candidate resumes", type=["pdf"], accept_multiple_files=True)
    use_demo = st.checkbox("Load fictional demo candidates")
    if st.button("Run screening", type="primary"):
        items: list[tuple[str, str]] = []
        errors = []
        if use_demo:
            samples = json.loads((ROOT / "data/sample_resumes.json").read_text(encoding="utf-8"))
            items = [(item["filename"], item["text"]) for item in samples]
        for file in files or []:
            try:
                items.append((file.name, extract_text_from_pdf(file.getvalue())))
            except ValueError as exc:
                errors.append(f"{file.name}: {exc}")
        if not items:
            st.error("Upload at least one readable PDF or select the fictional sample resumes.")
        else:
            process_candidates(items)
            for error in errors:
                st.warning(error)
            st.success(f"Assessment completed for {len(st.session_state.candidates)} candidate(s).")
    if st.session_state.results:
        st.markdown('<div class="section-label">Ranked profile assessments</div>', unsafe_allow_html=True)
        for candidate in sorted(st.session_state.candidates, key=lambda item: item["score"]["final_score"], reverse=True):
            score = candidate["score"]
            with st.container(border=True):
                top_left, top_right = st.columns([3, 1])
                with top_left:
                    st.markdown(f"**{candidate['candidate_code']}**")
                    st.caption(f"{len(candidate['match']['matched_skills'])} required skills matched · {candidate.get('experience') or 0:.1f} years detected")
                with top_right:
                    st.markdown(f'<div class="score">{score["final_score"]:.0f} / 100</div>', unsafe_allow_html=True)
                if st.button("Explain score", key=f"screen_explain_{candidate['database_id']}"):
                    st.write(f"Skills match: {score['skills_score']:.0f}% · Experience: {score['experience_score']:.0f}% · Projects: {score['project_score']:.0f}% · Education: {score['education_score']:.0f}%")
                    st.caption("This assessment uses only extracted skills, experience, projects, education, and certifications.")


def rankings_page() -> None:
    page_header("Candidates", "Review anonymous candidate profiles ranked by job-relevant evidence.", "CANDIDATE WORKSPACE")
    if not st.session_state.results:
        st.info("No candidates have been added yet. Start AI Screening to upload resumes.")
        return
    rows = []
    for candidate in sorted(st.session_state.candidates, key=lambda item: item["score"]["final_score"], reverse=True):
        score = candidate["score"]
        rows.append({"Candidate": candidate["candidate_code"], "AI score": f"{score['final_score']:.0f} / 100", "Skills match": f"{score['skills_score']:.0f}", "Experience": f"{score['experience_score']:.0f}", "Role relevance": f"{score['project_score']:.0f}", "Profile status": score["profile_label"]})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption("AI scores describe profile alignment only. They do not represent a hiring decision and do not use identity attributes.")


def details_page() -> None:
    page_header("Candidate Profile", "Inspect job-relevant evidence and understand how the profile assessment was calculated.", "CANDIDATE PROFILE")
    if not st.session_state.candidates:
        st.info("No candidates have been added yet. Start AI Screening to upload resumes.")
        return
    selected = st.selectbox("Candidate", [item["candidate_code"] for item in st.session_state.candidates])
    candidate = next(item for item in st.session_state.candidates if item["candidate_code"] == selected)
    score = candidate["score"]
    header_left, header_right = st.columns([3, 1])
    with header_left:
        st.markdown(f"### {candidate['candidate_code']}")
        st.caption("Anonymous profile · identity excluded from assessment")
        st.markdown(f"AI Recommendation: **{score['profile_label']}**")
    with header_right:
        st.markdown(f'<div class="score">{score["final_score"]:.0f} / 100</div>', unsafe_allow_html=True)
        st.caption("AI profile score")
    st.markdown('<div class="section-label">Candidate overview</div>', unsafe_allow_html=True)
    overview = st.columns(4)
    overview_data = [("Skills", len(candidate["skills"])), ("Experience", f"{candidate['experience']:.1f} yrs" if candidate["experience"] is not None else "Not detected"), ("Education", candidate["education"] or "Not detected"), ("Projects", "Detected" if candidate["projects"] else "Not detected")]
    for column, (label, value) in zip(overview, overview_data):
        with column:
            st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)
    with st.expander("AI assessment", expanded=True):
        for label, key in [("Skills match", "skills_score"), ("Experience match", "experience_score"), ("Project relevance", "project_score"), ("Education", "education_score"), ("Certifications", "certification_score")]:
            score_bar(label, score[key])
    with st.expander("Matched and missing requirements", expanded=True):
        st.write("Matched:", " ".join(f'<span class="badge">{skill}</span>' for skill in candidate["match"]["matched_skills"]), unsafe_allow_html=True)
        if candidate["match"].get("semantic_matches"):
            st.write("Potentially matched semantically:", " ".join(f'<span class="badge">{skill}</span>' for skill in candidate["match"]["semantic_matches"]), unsafe_allow_html=True)
        st.write("Missing:", ", ".join(candidate["match"]["missing_skills"]) or "None")
        for evidence in candidate["match"].get("semantic_evidence", []):
            st.caption(f"{evidence['requirement']}: {evidence['similarity']:.2f} · {evidence['status']} · Evidence: {evidence['evidence']}")
    with st.expander("Projects and evidence"):
        st.text(candidate["projects"] or "No project section detected.")
    with st.expander("Why this score?", expanded=True):
        st.write("Strengths")
        for item in candidate["explanation"]["strengths"]: st.write(f"✓ {item}")
        st.write("Gaps")
        for item in candidate["explanation"]["gaps"]: st.write(f"⚠ {item}")
    st.info("Manager decision is separate from this AI assessment and must be recorded independently.")


def bias_page() -> None:
    st.title("Bias Audit")
    st.caption("A counterfactual audit is a sensitivity test, not proof that a system is unbiased or discriminatory.")
    if not st.session_state.bias:
        st.info("Run screening to generate counterfactual tests.")
        return
    frame = pd.DataFrame(st.session_state.bias)
    chart = px.bar(frame, x="attribute", y="difference", color="candidate", title="Score sensitivity to irrelevant attributes")
    chart.update_layout(yaxis_title="Modified score - original score", xaxis_title="Attribute")
    st.plotly_chart(chart, use_container_width=True)
    st.dataframe(frame, use_container_width=True, hide_index=True)
    if (frame["difference"] != 0).any(): st.warning("Potential bias signal detected. Investigate the input and scoring path before relying on this result.")
    else: st.success("No score change detected under this test.")


def review_page() -> None:
    page_header("Manager Review", "Review AI assessments and make the final hiring decision independently.", "HUMAN DECISION")
    if not st.session_state.candidates:
        st.info("Run screening to review candidates.")
        return
    for candidate in st.session_state.candidates:
        score = candidate["score"]
        with st.expander(f"{candidate['candidate_code']} · AI profile score: {score['final_score']:.1f}/100"):
            st.markdown(f"**AI assessment** · {score['profile_label']}")
            review_columns = st.columns(3)
            for column, label, key in zip(review_columns, ["Skills", "Experience", "Role relevance"], ["skills_score", "experience_score", "project_score"]):
                with column:
                    score_bar(label, score[key])
            st.caption("The AI score describes profile alignment only. It is not a hiring recommendation.")
            st.markdown("**Manager decision**")
            decision = st.radio("Manager decision", ["Shortlist", "Select", "Do Not Select", "Needs Review"], key=f"decision_{candidate['database_id']}")
            reason = st.text_area("Manager notes", key=f"reason_{candidate['database_id']}")
            if st.button("Save decision", key=f"save_{candidate['database_id']}"):
                save_manager_decision(candidate["database_id"], score["final_score"], decision, reason)
                save_decision(candidate["database_id"], score["recommendation"], decision, reason)
                st.success("Manager decision saved separately from the AI profile score.")


def audit_logs_page() -> None:
    st.title("Audit Logs")
    rows = fetch_audit_rows()
    if rows: st.dataframe(pd.DataFrame([dict(row) for row in rows]), use_container_width=True, hide_index=True)
    else: st.info("No audit events yet.")


def audit_fairness_page() -> None:
    page_header("Audit & Fairness", "Review assessment transparency and potential score sensitivity across the screening process.", "TRANSPARENCY")
    rows = fetch_audit_rows()
    bias_rows = st.session_state.bias
    alerts = sum(1 for row in bias_rows if row["difference"] != 0)
    candidate_count = len(st.session_state.candidates)
    columns = st.columns(3)
    for column, label, value, help_text in zip(columns, ["Fairness score", "Bias indicators", "Assessment transparency"], ["100%" if not alerts else "Review", alerts, f"{candidate_count}/{candidate_count}" if candidate_count else "0/0"], ["No score sensitivity detected" if not alerts else "Potential signals require review", "Non-zero counterfactual changes", "Profiles with explainable score breakdowns"]):
        with column:
            st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-help">{help_text}</div></div>', unsafe_allow_html=True)
    if bias_rows:
        st.markdown('<div class="section-label">Counterfactual score sensitivity</div>', unsafe_allow_html=True)
        frame = pd.DataFrame(bias_rows)
        chart = px.bar(frame, x="attribute", y="difference", color="attribute", title="Score difference under tested attribute changes")
        chart.update_layout(showlegend=False, height=300, margin={"t": 30, "r": 20, "b": 20, "l": 20}, yaxis_title="Score difference", xaxis_title="")
        st.plotly_chart(chart, use_container_width=True)
    st.markdown('<div class="section-label">Decision distribution</div>', unsafe_allow_html=True)
    applications = fetch_applications()
    if applications:
        decision_frame = pd.DataFrame([{"Outcome": row["status"]} for row in applications])
        st.dataframe(decision_frame["Outcome"].value_counts().rename_axis("Outcome").reset_index(name="Applicants"), use_container_width=True, hide_index=True)
    else:
        st.info("No application decisions have been recorded yet.")
    if rows:
        st.markdown('<div class="section-label">Audit trail</div>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([dict(row) for row in rows]), use_container_width=True, hide_index=True)


init_state()
if not st.session_state.authenticated:
    login_page()
    st.stop()

with st.sidebar:
    st.markdown("## FAIRHIRE AI")
    st.caption("Fair & Transparent Recruitment")
    if st.session_state.user_role == "Manager":
        page_options = ["Dashboard", "Jobs", "Candidates", "AI Screening", "Manager Review", "Audit & Fairness", "Applications", "Manager Analytics"]
    else:
        page_options = ["Applicant Portal", "Technical Assessment", "Scenario-Based Questions"]
    page = st.radio("Navigate", page_options)
    st.divider()
    if st.session_state.user_role == "Manager" and st.button("Load demo workspace"):
        st.session_state.job_text = (ROOT / "data/sample_job_description.txt").read_text(encoding="utf-8")
        st.session_state.job = parse_job_description(st.session_state.job_text)
        samples = json.loads((ROOT / "data/sample_resumes.json").read_text(encoding="utf-8"))
        process_candidates([(item["filename"], item["text"]) for item in samples])
        st.rerun()
    if st.button("Sign out"):
        st.session_state.authenticated = False
        st.session_state.user_role = None
        st.session_state.username = None
        st.rerun()

{"Dashboard": dashboard, "Jobs": job_page, "Candidates": rankings_page, "AI Screening": screening_page, "Manager Review": review_page, "Audit & Fairness": audit_fairness_page, "Applications": applications_page, "Manager Analytics": analytics_page, "Applicant Portal": applicant_page, "Technical Assessment": technical_assessment_page, "Scenario-Based Questions": scenario_assessment_page}[page]()
