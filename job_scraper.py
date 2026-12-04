import re
import pandas as pd

# --- CONFIGURATION ---
SEARCH_TERMS = [
    "Junior Data Analyst",
    "Entry Level Database Administrator",
    "Junior QA Tester",
    "Junior IT Support",
]

# Local areas around Cabuyao, Sta. Rosa, and Calamba (face-to-face interview OK)
LOCAL_AREAS = ["sta. rosa", "santa rosa", "cabuyao", "calamba"]

# Virtual interview & remote work indicators
VIRTUAL_INTERVIEW_KEYWORDS = [
    "virtual interview",
    "online interview",
    "remote interview",
    "video interview",
    "zoom",
    "google meet",
    "microsoft teams",
]
ONSITE_ONLY_KEYWORDS = [
    "face-to-face interview only",
    "in-person interview only",
    "onsite interview only",
    "walk-in interview",
    "walk in interview",
]
REMOTE_WORK_KEYWORDS = [
    "remote",
    "work from home",
    "wfh",
    "100% remote",
    "fully remote",
]

# Reject senior/lead/manager roles and listings asking for 2+ years experience
EXPERIENCE_BARRIER_PATTERNS = [
    r"\bsenior\b",
    r"\bsr\.?\b",
    r"\blead\b",
    r"\bmanager\b",
    r"\bdirector\b",
    r"\bprincipal\b",
    r"\barchitect\b",
    r"\bhead of\b",
    r"\bsales\b",
    r"\b[2-9]\s*\+?\s*years?\s+(of\s+)?(experience|exp)\b",
    r"\bminimum\s+(of\s+)?[2-9]\s+years?\b",
    r"\bat least\s+[2-9]\s+years?\b",
]

CLOSED_LISTING_PHRASES = [
    "no longer accepting applications",
    "position has been filled",
    "role has been filled",
    "job is closed",
    "listing expired",
    "application closed",
    "closed to new applicants",
]


def normalize_title(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        return ""
    cleaned = title.strip()
    cleaned = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", cleaned)
    cleaned = re.sub(
        r"\s*[-–—|]+\s*(remote|hybrid|wfh|urgent|hiring now|immediate).*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\bJr\.?\b", "Junior", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bJunior\.\s+", "Junior ", cleaned)
    cleaned = re.sub(r"\bDBA\b", "Database Administrator", cleaned)
    cleaned = re.sub(r"\bQA\b", "Quality Assurance", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.title()


def has_experience_barrier(title: str, description: str) -> bool:
    combined = f"{title or ''} {description or ''}".lower()
    return any(re.search(pat, combined, flags=re.IGNORECASE) for pat in EXPERIENCE_BARRIER_PATTERNS)


def evaluate_location_and_work_setup(location: str, description: str) -> tuple[bool, str]:
    loc_lower = (location or "").lower()
    desc_lower = (description or "").lower()
    combined = f"{loc_lower} {desc_lower}"

    if any(area in loc_lower for area in LOCAL_AREAS):
        return True, "Local Laguna (Sta. Rosa/Cabuyao/Calamba - Face-to-Face OK)"

    is_remote = any(kw in combined for kw in REMOTE_WORK_KEYWORDS)
    has_virtual_interview = any(kw in desc_lower for kw in VIRTUAL_INTERVIEW_KEYWORDS)
    is_onsite_only = any(kw in desc_lower for kw in ONSITE_ONLY_KEYWORDS)

    mentions_ph = any(
        token in loc_lower
        for token in [
            "philippines", "manila", "makati", "bgc", "taguig", "ortigas",
            "pasig", "mandaluyong", "quezon city", "cebu", "davao", "laguna",
            "cavite", "batangas", "alabang", "muntinlupa",
        ]
    )

    if mentions_ph:
        if is_onsite_only and not has_virtual_interview and not is_remote:
            return False, "Rejected: Non-local PH role requiring onsite-only interview"
        if has_virtual_interview or is_remote:
            return True, "PH Role with Virtual Interview / Remote Setup"
        return True, "PH Role (Verify Virtual Interview Option)"

    if is_remote:
        return True, "Overseas / International Remote Role"

    return False, "Rejected: Outside Philippines and not clearly remote"

import json
import os
import smtplib
import time
from email.message import EmailMessage
from jobspy import scrape_jobs

SKILL_WEIGHTS = {
    "sql": 4,
    "mysql": 4,
    "database": 3,
    "rdbms": 3,
    "schema": 3,
    "data migration": 3,
    "query optimization": 3,
    "qa": 3,
    "quality assurance": 3,
    "test cases": 3,
    "testing": 2,
    "entry level": 3,
    "junior": 3,
    "fresh graduate": 3,
    "no experience": 3,
    "excel": 2,
    "google sheets": 2,
    "git": 2,
    "github": 2,
    "java": 2,
    "javascript": 2,
    "html": 1,
    "css": 1,
    "data": 2,
    "troubleshooting": 2,
    "documentation": 1,
}

INCLUDE_KEYWORDS = list(SKILL_WEIGHTS.keys())
MIN_MATCH_SCORE = 5
HOURS_OLD = 48
RESULTS_PER_TERM = 10

OUTPUT_CSV = "filtered_jobs.csv"
METRICS_JSON = "run_metrics.json"
APPLICATIONS_DIR = "tailored_applications"

CANDIDATE_PROFILE = {
    "name": "KING XYRO BRILLO CASA",
    "email": "kingxyrocasa@gmail.com",
    "phone": "(+63) 936-924-1261",
    "address": "Brgy. Baclaran, City of Cabuyao, Laguna, Philippines 4025",
    "education": (
        "Bachelor of Science in Computer Science | Pamantasan ng Cabuyao, "
        "City of Cabuyao, Laguna | June 2026"
    ),
    "coursework": (
        "Database Management Systems (DBMS) & RDBMS Architecture, Software Engineering "
        "& System Analysis Design, Web Development (Backend & Database Integration), "
        "Data Structures & Algorithms, Network Administration & Fundamentals, "
        "Object-Oriented Programming (OOP)"
    ),
    "internship": {
        "role": "Database Designer (Database Lead) & Quality Assurance | Intern",
        "company": "Ollopa Corporation, Quezon City, Philippines",
        "period": "February 2026 - April 2026",
        "db_bullets": [
            "Designed and structured relational database schemas (RDBMS) for core enterprise system modules with proper normalization and data integrity.",
            "Executed bulk data migration procedures and wrote and optimized SQL and MySQL queries to improve retrieval speed and backend performance.",
            "Troubleshot database mismatches, validated data integrity, and collaborated with developers to support system integration.",
        ],
        "qa_bullets": [
            "Designed and executed QA test cases, workflow validation, and system verification procedures prior to deployment.",
            "Identified backend bugs, isolated structural errors, and documented test outcomes to support rapid defect resolution.",
        ],
    },
    "skills": {
        "Database & Data Management": (
            "SQL, MySQL, Relational Database Architecture (RDBMS), Schema Design, "
            "Data Migration, Query Optimization, Data Integrity & Validation, Data Normalization"
        ),
        "Software Development & Web": "Java, JavaScript, HTML, CSS, Backend Web Development",
        "Quality Assurance & Testing": (
            "QA Test Case Design & Execution, System Verification, Bug Isolation, Workflow Validation"
        ),
        "Developer Tools": "Git, GitHub, Visual Studio Code, Eclipse",
        "Productivity Tools": (
            "Microsoft Word, Microsoft Excel, Microsoft PowerPoint, "
            "Google Docs, Google Sheets, Google Slides"
        ),
    },
}


def make_dedup_key(df: pd.DataFrame) -> pd.Series:
    norm_title = (
        df["normalized_title"]
        .fillna("")
        .str.lower()
        .str.replace(r"[^a-z0-9]+", " ", regex=True)
        .str.strip()
    )
    norm_company = (
        df["company"]
        .fillna("")
        .str.lower()
        .str.replace(r"[^a-z0-9]+", " ", regex=True)
        .str.strip()
    )
    return norm_title + " | " + norm_company


def extract_company_email(description: str, job_url: str) -> str:
    text = f"{description or ''} {job_url or ''}"
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    for addr in emails:
        lower_addr = addr.lower()
        if not any(bad in lower_addr for bad in ["noreply", "no-reply", "example.com", "indeed.com", "linkedin.com"]):
            return addr
    return ""


def score_listing(title: str, description: str) -> tuple[int, str]:
    title_lower = (title or "").lower()
    desc_lower = (description or "").lower()

    total_score = 0
    matched_skills = []

    for skill, weight in SKILL_WEIGHTS.items():
        pattern = r"\b" + re.escape(skill) + r"\b"
        in_title = bool(re.search(pattern, title_lower))
        in_desc = bool(re.search(pattern, desc_lower))
        if in_title or in_desc:
            pts = weight + (1 if in_title else 0)
            total_score += pts
            matched_skills.append(f"{skill} (+{pts})")

    return total_score, ", ".join(matched_skills)


def extract_matched_skill_keys(title: str, description: str) -> list[str]:
    combined = f"{title or ''} {description or ''}".lower()
    return [skill for skill in SKILL_WEIGHTS if re.search(r"\b" + re.escape(skill) + r"\b", combined)]


def build_tailored_resume_text(row: dict) -> str:
    role_title = row.get("title", "Entry-Level Role")
    company = row.get("company", "Target Company")
    matched = extract_matched_skill_keys(role_title, row.get("description", ""))

    qa_focus = any(k in matched for k in ["qa", "quality assurance", "test cases", "testing"])
    db_focus = any(
        k in matched
        for k in [
            "sql", "mysql", "database", "rdbms", "schema",
            "data migration", "query optimization", "data",
        ]
    )

    exp = CANDIDATE_PROFILE["internship"]
    if qa_focus and not db_focus:
        exp_sections = [
            "Quality Assurance & Testing\n" + "\n".join(f"- {b}" for b in exp["qa_bullets"]),
            "Database Design and Management\n" + "\n".join(f"- {b}" for b in exp["db_bullets"]),
        ]
    else:
        exp_sections = [
            "Database Design and Management\n" + "\n".join(f"- {b}" for b in exp["db_bullets"]),
            "Quality Assurance & Testing\n" + "\n".join(f"- {b}" for b in exp["qa_bullets"]),
        ]

    summary = (
        f"Entry-level Computer Science graduate (Pamantasan ng Cabuyao, June 2026) seeking a "
        f"{role_title} opportunity at {company}. Brings hands-on internship experience as "
        f"Database Designer (Lead) and Quality Assurance Intern at Ollopa Corporation, with "
        f"practical strengths in SQL/MySQL, relational database design, data migration, "
        f"test case execution, and system verification."
    )

    skills_lines = [f"- {cat}: {vals}" for cat, vals in CANDIDATE_PROFILE["skills"].items()]

    return (
        f"{CANDIDATE_PROFILE['name']}\n"
        f"{CANDIDATE_PROFILE['email']} | {CANDIDATE_PROFILE['phone']} | {CANDIDATE_PROFILE['address']}\n"
        f"TARGET ROLE: {role_title} ({company})\n\n"
        f"PROFESSIONAL SUMMARY\n{summary}\n\n"
        f"TECHNICAL SKILLS\n" + "\n".join(skills_lines) + "\n\n"
        f"INTERNSHIP & PROJECT EXPERIENCE\n"
        f"{exp['role']}\n{exp['company']} | {exp['period']}\n\n"
        + "\n\n".join(exp_sections)
        + f"\n\nEDUCATION\n{CANDIDATE_PROFILE['education']}\n"
        f"Relevant Coursework: {CANDIDATE_PROFILE['coursework']}\n"
    )


def build_cover_letter_text(row: dict) -> str:
    role_title = row.get("title", "Entry-Level Role")
    company = row.get("company", "Hiring Team")
    skills_str = row.get("matched_skills") or "SQL, database fundamentals, and quality assurance"

    return (
        f"Dear Hiring Team at {company},\n\n"
        f"I am writing to express my strong interest in the entry-level {role_title} position at {company}. "
        f"As a June 2026 Bachelor of Science in Computer Science graduate from Pamantasan ng Cabuyao "
        f"and a former Database Designer (Lead) and Quality Assurance Intern at Ollopa Corporation, "
        f"I am eager to contribute my foundational skills in {skills_str}.\n\n"
        f"During my internship at Ollopa Corporation, I designed and structured relational database schemas, "
        f"executed bulk data migrations, wrote and optimized SQL/MySQL queries, and designed/executed QA test "
        f"cases to verify system workflows and isolate bugs prior to deployment. I am a fast learner, "
        f"detail-oriented, and ready to support your team from day one.\n\n"
        f"I have attached my tailored resume for your review and would welcome the opportunity to discuss "
        f"how I can support {company}.\n\n"
        f"Sincerely,\n"
        f"{CANDIDATE_PROFILE['name']}\n"
        f"{CANDIDATE_PROFILE['phone']} | {CANDIDATE_PROFILE['email']}"
    )


def send_direct_gmail_application(
    to_email: str,
    subject: str,
    cover_letter_body: str,
    tailored_resume_filename: str,
    tailored_resume_content: str,
) -> bool:
    sender = os.environ.get("GMAIL_SENDER", "").strip()
    app_password = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    if not sender or not app_password or not to_email:
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(cover_letter_body)
    msg.add_attachment(
        tailored_resume_content.encode("utf-8"),
        maintype="text",
        subtype="plain",
        filename=tailored_resume_filename,
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, app_password)
        smtp.send_message(msg)
    return True


def generate_and_dispatch_applications(df: pd.DataFrame) -> int:
    os.makedirs(APPLICATIONS_DIR, exist_ok=True)
    emails_sent = 0

    for idx, row in df.iterrows():
        row_dict = row.to_dict()
        company_slug = re.sub(r"[^a-z0-9]+", "_", str(row_dict.get("company", "company")).lower()).strip("_") or "company"
        title_slug = re.sub(r"[^a-z0-9]+", "_", str(row_dict.get("title", "role")).lower()).strip("_") or "role"
        base_name = f"{idx+1:02d}_{company_slug}_{title_slug}"

        resume_filename = f"{base_name}_tailored_resume.txt"
        cover_filename = f"{base_name}_cover_letter.txt"
        resume_path = os.path.join(APPLICATIONS_DIR, resume_filename)
        cover_path = os.path.join(APPLICATIONS_DIR, cover_filename)

        resume_text = build_tailored_resume_text(row_dict)
        cover_text = build_cover_letter_text(row_dict)

        with open(resume_path, "w", encoding="utf-8") as rf:
            rf.write(resume_text)
        with open(cover_path, "w", encoding="utf-8") as cf:
            cf.write(cover_text)

        contact_email = str(row_dict.get("contact_email", "") or "").strip()
        if contact_email:
            subject = f"Application for {row_dict.get('title', 'Entry-Level Role')} - {CANDIDATE_PROFILE['name']}"
            if send_direct_gmail_application(
                to_email=contact_email,
                subject=subject,
                cover_letter_body=cover_text,
                tailored_resume_filename=resume_filename,
                tailored_resume_content=resume_text,
            ):
                emails_sent += 1

    return emails_sent


def sort_csv_globally(csv_path: str, min_score: float = 0) -> int:
    if not os.path.exists(csv_path):
        return 0
    full_df = pd.read_csv(csv_path)
    if full_df.empty or "match_score" not in full_df.columns:
        return 0

    initial_count = len(full_df)
    full_df["match_score"] = pd.to_numeric(full_df["match_score"], errors="coerce").fillna(0)
    full_df = full_df[full_df["match_score"] >= min_score]
    pruned_count = initial_count - len(full_df)

    sort_cols = ["match_score"]
    ascending = [False]
    if "date_posted" in full_df.columns:
        sort_cols.append("date_posted")
        ascending.append(False)

    full_df.sort_values(by=sort_cols, ascending=ascending, inplace=True, na_position="last")
    full_df.to_csv(csv_path, index=False)
    return pruned_count


def write_metrics(new_added: int, pruned_count: int, emails_sent: int) -> None:
    payload = {
        "new_added": int(new_added),
        "pruned_count": int(pruned_count),
        "emails_sent": int(emails_sent),
        "min_match_score": MIN_MATCH_SCORE,
    }
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def fetch_and_filter_jobs():
    all_jobs = []
    locations_to_query = [
        ("Cabuyao, Laguna, Philippines", "indeed"),
        ("Santa Rosa, Laguna, Philippines", "indeed"),
        ("Calamba, Laguna, Philippines", "indeed"),
        ("Philippines", "linkedin"),
    ]

    for term in SEARCH_TERMS:
        for loc, site in locations_to_query:
            print(f"Scraping '{term}' on {site} ({loc})...")
            try:
                jobs = scrape_jobs(
                    site_name=[site],
                    search_term=term,
                    location=loc,
                    results_wanted=RESULTS_PER_TERM,
                    hours_old=HOURS_OLD,
                    country_indeed="Philippines",
                )
                if jobs is not None and not jobs.empty:
                    jobs["search_query"] = term
                    all_jobs.append(jobs)
                time.sleep(9 if site == "linkedin" else 5)
            except Exception as e:
                print(f"Error scraping {term} ({site}, {loc}): {e}")

    if not all_jobs:
        print("No jobs found.")
        pruned_count = sort_csv_globally(OUTPUT_CSV, min_score=MIN_MATCH_SCORE)
        write_metrics(new_added=0, pruned_count=pruned_count, emails_sent=0)
        return

    df = pd.concat(all_jobs, ignore_index=True)
    df["normalized_title"] = df["title"].apply(normalize_title)
    df["dedup_key"] = make_dedup_key(df)

    closed_pattern = "|".join(re.escape(p) for p in CLOSED_LISTING_PHRASES)
    text_check = df["title"].fillna("") + " " + df["description"].fillna("")
    df = df[~text_check.str.contains(closed_pattern, case=False, na=False)]

    df = df[
        ~df.apply(
            lambda r: has_experience_barrier(r.get("normalized_title", ""), r.get("description", "")),
            axis=1,
        )
    ]

    loc_eval = df.apply(
        lambda r: evaluate_location_and_work_setup(r.get("location", ""), r.get("description", "")),
        axis=1,
    )
    df["work_mode_status"] = [x[1] for x in loc_eval]
    df = df[[x[0] for x in loc_eval]]

    include_pattern = "|".join(re.escape(k) for k in INCLUDE_KEYWORDS)
    combined_text = df["normalized_title"].fillna("") + " " + df["description"].fillna("")
    df = df[combined_text.str.contains(include_pattern, case=False, na=False)]

    df.drop_duplicates(subset=["job_url"], inplace=True)
    df.drop_duplicates(subset=["dedup_key"], inplace=True)

    scored = df.apply(
        lambda r: score_listing(r.get("normalized_title", ""), r.get("description", "")),
        axis=1,
    )
    df["match_score"] = [s[0] for s in scored]
    df["matched_skills"] = [s[1] for s in scored]
    df["contact_email"] = df.apply(
        lambda r: extract_company_email(r.get("description", ""), r.get("job_url", "")),
        axis=1,
    )
    df["title"] = df["normalized_title"]
    df = df[df["match_score"] >= MIN_MATCH_SCORE]
    df.sort_values(by=["match_score", "date_posted"], ascending=[False, False], inplace=True, na_position="last")

    cols = [
        "match_score",
        "date_posted",
        "search_query",
        "title",
        "company",
        "location",
        "work_mode_status",
        "contact_email",
        "matched_skills",
        "job_url",
        "dedup_key",
    ]
    df = df[[c for c in cols if c in df.columns]]

    new_added = 0
    if os.path.exists(OUTPUT_CSV):
        existing = pd.read_csv(OUTPUT_CSV)
        seen_urls = set(existing["job_url"].dropna().astype(str))
        seen_keys = set(existing["dedup_key"].dropna().astype(str)) if "dedup_key" in existing.columns else set()
        df = df[(~df["job_url"].isin(seen_urls)) & (~df["dedup_key"].isin(seen_keys))]

        for col in existing.columns:
            if col not in df.columns:
                df[col] = ""
        df = df[list(existing.columns)]

        new_added = len(df)
        if new_added > 0:
            df.to_csv(OUTPUT_CSV, mode="a", header=False, index=False)
    else:
        new_added = len(df)
        df.to_csv(OUTPUT_CSV, index=False)

    emails_sent = 0
    if not df.empty:
        emails_sent = generate_and_dispatch_applications(df)

    pruned_count = sort_csv_globally(OUTPUT_CSV, min_score=MIN_MATCH_SCORE)
    write_metrics(new_added=new_added, pruned_count=pruned_count, emails_sent=emails_sent)
    print(f"Done. New added: {new_added}, Pruned: {pruned_count}, Direct emails sent: {emails_sent}")


if __name__ == "__main__":
    fetch_and_filter_jobs()

