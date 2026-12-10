import time
import requests
import logging
import json
from collections import Counter
from unittest.mock import patch, Mock
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from html import unescape

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

session = requests.Session()

retry = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(max_retries=retry)
session.mount("https://", adapter)
headers = {"User-Agent": "JobAggregator/1.0"}

def fetch_greenhouse_jobs(board_token):
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    try:
        response = session.get(url, headers=headers, timeout=10)
        time.sleep(1)
        response.raise_for_status()
        data = response.json()
        return data.get("jobs", [])
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 429:
            logging.warning(f"Rate limited: {board_token}")
        else:
            logging.error(f"HTTP error for {board_token}: {e}")
        return []

    except requests.exceptions.RequestException as e:
        logging.error(f"Request failed for {board_token}: {e}")
        return []

def fetch_lever_jobs(site):
    url = f"https://api.lever.co/v0/postings/{site}?mode=json"
    try:
        response = session.get(url, headers=headers, timeout=10)
        time.sleep(1)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 429:
            logging.warning(f"Rate limited: {site}")
        else:
            logging.error(f"HTTP error for {site}: {e}")
        return []

    except requests.exceptions.RequestException as e:
        logging.error(f"Request failed for {site}: {e}")
        return []

def normalize_greenhouse_job(job, company):

    departments = job.get("departments", [])
    department = (
        departments[0].get("name")
        if departments else None
    )

    return {
        "id": job.get("id"),
        "title": job.get("title"),
        "company": company,
        "company_logo": None,
        "salary": None,
        "location": job.get("location", {}).get("name"),
        "employment_type": None,
        "duration": None,
        "workplace_type": None,
        "department": department,
        "description": unescape(job.get("content", "")),
        "requirements": None,
        "posted_at": None,
        "updated_at": job.get("updated_at"),
        "job_url": job.get("absolute_url"),
        "apply_url": job.get("absolute_url"),
        "source": "Greenhouse"
    }

def normalize_lever_job(job, company):

    categories = job.get("categories", {})

    return {
        "id": job.get("id"),
        "title": job.get("text"),
        "company": company,
        "company_logo": None,
        "salary": job.get("salaryRange"),
        "location": categories.get("location"),
        "employment_type": categories.get("commitment"),
        "duration": None,
        "workplace_type": job.get("workplaceType"),
        "department": categories.get("department"),
        "description": job.get("descriptionPlain"),
        "requirements": None,
        "posted_at": None,
        "updated_at": None,
        "job_url": job.get("hostedUrl"),
        "apply_url": job.get("applyUrl"),
        "source": "Lever"
    }

def fetch_all_jobs(companies):
    all_jobs = []
    for company in companies:
        name = company["name"]
        source = company["source"]
        board = company["board"]
        if source == "Greenhouse":
            jobs = fetch_greenhouse_jobs(board)

            for job in jobs:
                all_jobs.append(
                    normalize_greenhouse_job(job, name)
                )
        elif source == "Lever":
            jobs = fetch_lever_jobs(board)

            for job in jobs:
                all_jobs.append(
                    normalize_lever_job(job, name)
                )
        else:
            logging.warning(f"Unsupported ATS: {source}")
    return all_jobs

def remove_duplicates(jobs):
    unique_jobs = {}
    for job in jobs:
        key = (job["source"], job["company"], job["id"])
        unique_jobs[key] = job
    return list(unique_jobs.values())

def save_jobs(jobs):
    with open("Job-Aggregator/Backend/jobs.json", "w", encoding="utf-8") as file:
        json.dump(jobs, file, indent=4, ensure_ascii=False)

if __name__ == "__main__":
    companies = [
        {"name": "GitLab", "source": "Greenhouse", "board": "gitlab"},
        {"name": "Zoox", "source": "Lever", "board": "zoox"},
        {"name": "Stripe", "source": "Greenhouse", "board": "stripe"}
    ]
    jobs = fetch_all_jobs(companies)
    jobs = remove_duplicates(jobs)
    save_jobs(jobs)

    print("Total jobs:", len(jobs))
    print("Jobs by source:", Counter(job["source"] for job in jobs))
    print("Jobs by company:", Counter(job["company"] for job in jobs))

    greenhouse_job = next(
    (job for job in jobs if job["source"] == "Greenhouse"),
    None
    )

    if greenhouse_job:
        print(greenhouse_job["description"][:300])
    else:
        print("No Greenhouse jobs available.")  

mock_response = Mock()
mock_response.status_code = 429
mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
    "429 Too Many Requests",
    response=mock_response
)

with patch("requests.get", return_value=mock_response):
    fetch_greenhouse_jobs("gitlab")