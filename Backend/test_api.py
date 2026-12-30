import re
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def search(**params):
    response = client.get("/jobs", params=params)
    assert response.status_code == 200
    return response.json()

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_pagination():
    first = search(page=1, page_size=5)
    second = search(page=2, page_size=5)
    assert len(first["results"]) == 5
    first_ids = {job["id"] for job in first["results"]}
    assert first_ids.isdisjoint(job["id"] for job in second["results"])

def test_location_matches_whole_word():
    results = search(location="india", page_size=100)["results"]
    assert results
    for job in results:
        assert re.search(r"\bindia\b", job["location"], re.IGNORECASE)

def test_combined_filters():
    results = search(remote=True, posted_after="2026-12-01")["results"]
    assert results
    for job in results:
        assert job["remote"] is True
        assert job["posted_date"][:10] >= "2026-12-01"

def test_job_detail():
    job_id = search(page_size=1)["results"][0]["id"]
    response = client.get(f"/jobs/{job_id}")
    assert response.status_code == 200
    assert response.json()["id"] == job_id

def test_companies():
    companies = client.get("/companies").json()
    assert companies
    company_id = companies[0]["id"]
    assert client.get(f"/companies/{company_id}").status_code == 200

def test_not_found():
    assert client.get("/jobs/999999").status_code == 404
    assert client.get("/companies/999999").status_code == 404

def test_invalid_input():
    for query in ("page=0", "page_size=101", "posted_after=abc"):
        assert client.get(f"/jobs?{query}").status_code == 422