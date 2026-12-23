import time
import requests
import logging
import json
from pathlib import Path
from collections import Counter
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from html import unescape
from datetime import datetime, timezone
from pydantic import ValidationError
from models import Job
from store import save_jobs_to_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent.parent / "refresh.log", encoding="utf-8"),
    ],
)

session = requests.Session()

retry = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    raise_on_status=False
)

adapter = HTTPAdapter(max_retries=retry)
session.mount("https://", adapter)
headers = {"User-Agent": "JobAggregator/1.0"}
JOBS_FILE = Path(__file__).parent / "jobs.json"
COMPANIES_FILE = Path(__file__).parent / "companies.json"
REQUEST_DELAY = 2

def get_json(url, label):
    try:
        response = session.get(url, headers=headers, timeout=10)
        time.sleep(REQUEST_DELAY)
        if response.status_code == 429:
            logging.warning(f"Rate limited: {label}")
            return None
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Request failed for {label}: {e}")
        return None

def fetch_greenhouse_jobs(board_token):
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    data = get_json(url, board_token)
    if data is None:
        return [], False
    return data.get("jobs", []), True

def fetch_lever_jobs(site):
    url = f"https://api.lever.co/v0/postings/{site}?mode=json"
    data = get_json(url, site)
    if data is None:
        return [], False
    return data, True

def normalize_greenhouse_job(job, company):
    departments = job.get("departments", [])
    location = job.get("location", {}).get("name")

    return Job(
        external_id=str(job.get("id")),
        title=job.get("title"),
        company=company,
        location=location,
        remote=True if location and "remote" in location.lower() else None,
        posted_date=job.get("first_published"),
        apply_url=job.get("absolute_url"),
        source="Greenhouse",
        department=departments[0].get("name") if departments else None,
        description=unescape(job.get("content", "")),
    ).model_dump(mode="json")

def normalize_lever_job(job, company):
    categories = job.get("categories", {})
    created = job.get("createdAt")
    workplace = job.get("workplaceType")

    return Job(
        external_id=str(job.get("id")),
        title=job.get("text"),
        company=company,
        location=categories.get("location"),
        remote=(workplace == "remote") if workplace else None,
        posted_date=datetime.fromtimestamp(created / 1000, tz=timezone.utc) if created else None,
        apply_url=job.get("applyUrl") or job.get("hostedUrl"),
        source="Lever",
        department=categories.get("department"),
        employment_type=categories.get("commitment"),
        description=job.get("descriptionPlain"),
    ).model_dump(mode="json")

def fetch_ashby_jobs(board_name):
    url = f"https://api.ashbyhq.com/posting-api/job-board/{board_name}"
    data = get_json(url, board_name)
    if data is None:
        return [], False
    return [j for j in data.get("jobs", []) if j.get("isListed", True)], True

def normalize_ashby_job(job, company):

    workplace = job.get("workplaceType")
    
    return Job(
        external_id=str(job.get("id")),
        title=job.get("title"),
        company=company,
        location=job.get("location"),
        remote=(workplace == "Remote") if workplace else None,
        posted_date=job.get("publishedAt"),
        apply_url=job.get("applyUrl") or job.get("jobUrl"),
        source="Ashby",
        department=job.get("department"),
        employment_type=job.get("employmentType"),
        description=job.get("descriptionPlain"),
    ).model_dump(mode="json")

SR_PAGE_SIZE = 100
SR_MAX_JOBS = 300

def fetch_smartrecruiters_jobs(company_id):
    summaries = []
    offset = 0
    total = None
    while len(summaries) < SR_MAX_JOBS:
        url = (
            f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings"
            f"?limit={SR_PAGE_SIZE}&offset={offset}"
        )
        data = get_json(url, company_id)
        if data is None:
            break
        total = data.get("totalFound", 0)
        summaries.extend(data.get("content", []))
        offset += SR_PAGE_SIZE
        if not data.get("content") or offset >= total:
            break

    jobs = []
    for summary in summaries[:SR_MAX_JOBS]:
        detail = get_json(summary["ref"], f"{company_id}/{summary['id']}")
        if detail:
            jobs.append(detail)

    complete = total is not None and len(jobs) >= total
    return jobs, complete

def normalize_smartrecruiters_job(job, company):
    location = job.get("location") or {}
    sections = (job.get("jobAd") or {}).get("sections") or {}
    description = "\n\n".join(
        sections[key]["text"]
        for key in ("jobDescription", "qualifications", "additionalInformation")
        if sections.get(key, {}).get("text")
    )

    return Job(
        external_id=str(job.get("id")),
        title=job.get("name"),
        company=company,
        location=location.get("fullLocation"),
        remote=location.get("remote"),
        posted_date=job.get("releasedDate"),
        apply_url=job.get("applyUrl") or job.get("postingUrl"),
        source="SmartRecruiters",
        department=(job.get("department") or {}).get("label"),
        employment_type=(job.get("typeOfEmployment") or {}).get("label"),
        description=description or None,
    ).model_dump(mode="json")

SOURCES = {
    "Greenhouse": (fetch_greenhouse_jobs, normalize_greenhouse_job),
    "Lever": (fetch_lever_jobs, normalize_lever_job),
    "Ashby": (fetch_ashby_jobs, normalize_ashby_job),
    "SmartRecruiters": (fetch_smartrecruiters_jobs, normalize_smartrecruiters_job),
}

def fetch_all_jobs(companies):
    all_jobs = []
    complete_companies = set()
    for company in companies:
        name, source, board = company["name"], company["source"], company["board"]
        if source not in SOURCES:
            logging.warning(f"Unsupported ATS: {source}")
            continue
        fetch, normalize = SOURCES[source]
        raw_jobs, complete = fetch(board)
        for job in raw_jobs:
            try:
                all_jobs.append(normalize(job, name))
            except ValidationError as e:
                complete = False
                logging.warning(f"Skipped invalid job at {name}: {e.error_count()} errors")
        if complete:
            complete_companies.add(name)
    return all_jobs, complete_companies

def remove_duplicates(jobs):
    unique_jobs = {}
    for job in jobs:
        key = (job["source"], job["company"], job["external_id"])
        unique_jobs[key] = job
    return list(unique_jobs.values())

def save_jobs(jobs):
    with open(JOBS_FILE, "w", encoding="utf-8") as file:
        json.dump(jobs, file, indent=4, ensure_ascii=False)

def load_companies():
    with open(COMPANIES_FILE, encoding="utf-8") as file:
        return json.load(file)

if __name__ == "__main__":
    try:
        companies = load_companies()
        jobs, complete_companies = fetch_all_jobs(companies)
        jobs = remove_duplicates(jobs)
        save_jobs(jobs)
        save_jobs_to_db(companies, jobs, complete_companies)
        logging.info("Total jobs: %s", len(jobs))
        logging.info("Complete companies: %s/%s", len(complete_companies), len(companies))
        logging.info("Jobs by source: %s", dict(Counter(job["source"] for job in jobs)))
    except Exception:
        logging.exception("Refresh failed")
        raise