import json
from bs4 import BeautifulSoup
from models import Job

def _find_job_postings(node):
    found = []
    if isinstance(node, list):
        for item in node:
            found.extend(_find_job_postings(item))
    elif isinstance(node, dict):
        node_type = node.get("@type")
        if node_type == "JobPosting" or (isinstance(node_type, list) and "JobPosting" in node_type):
            found.append(node)
        found.extend(_find_job_postings(node.get("@graph", [])))
    return found

def extract_job_postings(html):
    soup = BeautifulSoup(html, "html.parser")
    postings = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.get_text())
        except json.JSONDecodeError:
            continue
        postings.extend(_find_job_postings(data))
    return postings

def _name(value):
    return value.get("name") if isinstance(value, dict) else value

def _location(posting):
    loc = posting.get("jobLocation")
    if isinstance(loc, list):
        loc = loc[0] if loc else None
    if not isinstance(loc, dict):
        return None
    address = loc.get("address")
    if isinstance(address, str):
        return address
    if not isinstance(address, dict):
        return None
    parts = [_name(address.get(k)) for k in ("addressLocality", "addressRegion", "addressCountry")]
    return ", ".join(p for p in parts if p) or None

def normalize_jsonld_job(posting, page_url, fallback_company=None):
    identifier = posting.get("identifier")
    external_id = _name(identifier.get("value")) if isinstance(identifier, dict) else identifier
    employment = posting.get("employmentType")
    if isinstance(employment, list):
        employment = ", ".join(employment)

    return Job(
        external_id=str(external_id or page_url),
        title=posting.get("title"),
        company=_name(posting.get("hiringOrganization")) or fallback_company,
        location=_location(posting),
        remote=True if posting.get("jobLocationType") == "TELECOMMUTE" else None,
        posted_date=posting.get("datePosted"),
        apply_url=posting.get("url") or page_url,
        source="JSON-LD",
        employment_type=employment,
        description=posting.get("description"),
    ).model_dump(mode="json")